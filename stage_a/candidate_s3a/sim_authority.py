"""R87 candidate SIM DURABLE AUTHORITY SOURCE (isolated, NON-AUTHORITATIVE, opt-in, SYNTHETIC; no test import, no default import, no governed source is adopted).

PROBLEM (Manager R86 reproduction): the program/ceiling/rights authority of the feed lived only in process memory; a revocation made at an interruption point left all seven image roles byte-identical, and `Feed.compose` silently RE-MINTED the allowed authority, so a resumed run produced new effects (ML FRESH, outcomes 5 -> 10, recording, issuance) for a program that was revoked.

MODEL. ONE separately pinned, versioned synthetic source in its OWN store role (`authority`): an append-only, hash-linked log `sim-auth/log/<epoch>`; every change (program, ceiling, rights) appends a NEW epoch - the revision is NON-REPEATING, so revoke -> restore (ABA) or a reused rights `version` can never look like "no change". `DurableAuthority` is a `SimJointAuthority` whose state is rebuilt ONLY from that log (`load`); `put_program`/`put_ceiling` are refused (no re-minting); every mutation takes the coordinator, writes the log FIRST (a lost acknowledgement is reconciled by re-reading the exact key), then updates memory; a mutation by the thread that is inside the coordinator's critical section is rejected (sim_chain `_guard_mutation`).
`AuthorityEvidence(epoch, digest)` is what a NEW effect must be given from OUTSIDE the image (the live source's head); an image can never authenticate its own authority: `require_current(image_evidence, supplied)` holds unless the two are EXACTLY equal.
LIMITS (stated): synthetic descriptor kinds only (program revoked/current, ceiling current/revoked/values, rights state); real authority sources, custody and independent rights providers are NOT modelled; a log lost with every store cannot be reconstructed."""
import copy, dataclasses, hashlib, json, threading
from ..errors import Refusal, UnknownCommit
from . import sim_chain as SC
from ..tracker import sim_value_chain as V

LOG = "sim-auth/log/"
GENESIS = "0" * 64
PROGRAM_KEYS, CEILING_KEYS = {"revoked": bool, "current": bool}, {"revoked": bool, "current": bool, "values": dict}
RIGHTS_STATES = ("ALLOWED", "DENIED")
def _canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
def _dig(b): return hashlib.sha256(b).hexdigest()
def _refuse(code, detail=""): raise Refusal(detail or code, code=code)
_COORD, _COORD_LOCK = {}, threading.Lock()
def _coord(store):
    """R89: ONE process-wide coordinator PER SOURCE STORE (keyed by the store object; strong reference so an id is never reused). Every handle loaded over the same store object takes this same lock for a write, a refresh and an effect section. LIMIT (stated): it serializes handles in THIS process over the SAME store object; independent stores, processes or hosts are not coordinated here (only the put-if-absent epoch race protects those)."""
    with _COORD_LOCK:
        e = _COORD.get(id(store))
        if e is None: e = _COORD[id(store)] = (store, threading.RLock())
        return e[1]
class _SharedSection:
    def __init__(self, shared, inner): self._s, self._i = shared, inner
    def __enter__(self): self._s.acquire(); self._i.__enter__(); return self
    def __exit__(self, *a): self._i.__exit__(*a); self._s.release(); return False
    def acquire(self, *a, **k): self._s.acquire(); return self._i.acquire(*a, **k)
    def release(self): self._i.release(); self._s.release()

@dataclasses.dataclass(frozen=True)
class AuthorityEvidence:
    epoch: int
    digest: str
    def __post_init__(self):
        if type(self.epoch) is not int or type(self.epoch) is bool or self.epoch < 1 or type(self.digest) is not str or len(self.digest) != 64: _refuse("SIM_AUTHORITY_EVIDENCE_MALFORMED_HELD")

def require_current(image_evidence, supplied):
    """FRESH EVIDENCE rule: a new effect needs the live source's head supplied from OUTSIDE the image; absent, older, newer or different evidence holds (a restored historical approval is never current permission)"""
    if supplied is None: _refuse("SIM_AUTHORITY_EVIDENCE_NOT_SUPPLIED_HELD")
    if not isinstance(supplied, AuthorityEvidence) or not isinstance(image_evidence, AuthorityEvidence): _refuse("SIM_AUTHORITY_EVIDENCE_MALFORMED_HELD")
    if supplied.epoch < image_evidence.epoch: _refuse("SIM_AUTHORITY_EVIDENCE_OLDER_THAN_THE_IMAGE_HELD")
    if supplied != image_evidence: _refuse("SIM_AUTHORITY_IMAGE_NOT_CURRENT_HELD", "image epoch %d, current epoch %d" % (image_evidence.epoch, supplied.epoch))
    return supplied

def _check_state(program, ceiling, rights):
    for name, kw, allowed in (("program", program, PROGRAM_KEYS), ("ceiling", ceiling, CEILING_KEYS)):
        if type(kw) is not dict or not set(kw) <= set(allowed) or any(type(v) is not allowed[k] or (k != "values" and type(v) is not bool) for k, v in kw.items()): _refuse("SIM_AUTHORITY_DESCRIPTOR_INVALID_HELD", name)
    if "values" in ceiling and not all(type(k) is str and type(v) in (int, float) and type(v) is not bool for k, v in ceiling["values"].items()): _refuse("SIM_AUTHORITY_DESCRIPTOR_INVALID_HELD", "ceiling values")
    if type(rights) is not dict or set(rights) != {"state", "id"} or rights["state"] not in RIGHTS_STATES or type(rights["id"]) is not str or not rights["id"]: _refuse("SIM_AUTHORITY_DESCRIPTOR_INVALID_HELD", "rights")

def state_problems(pr, ce, ri):
    """the joint current-use problems of ONE (program, ceiling, rights) state (shared by the live check and the historical eligibility check)"""
    out = []
    if pr.get("revoked") is True: out.append("SIM_EFFECT_PROGRAM_REVOKED_HELD")
    if pr.get("current") is False: out.append("SIM_EFFECT_PROGRAM_NOT_CURRENT_HELD")
    if ce.get("revoked") is True: out.append("SIM_EFFECT_CEILING_REVOKED_HELD")
    if ce.get("current") is False: out.append("SIM_EFFECT_CEILING_NOT_CURRENT_HELD")
    if ri.get("state") != "ALLOWED": out.append("SIM_EFFECT_RIGHTS_NOT_ALLOWED_HELD")
    return tuple(out)
class DurableAuthority(SC.SimJointAuthority):
    def __init__(self, store, base_program, base_ceiling, program, ceiling, rights, epoch, digest):
        super().__init__(); self._st, self._bp, self._bc = store, base_program, base_ceiling; self._d_program, self._d_ceiling, self._d_rights = dict(program), dict(ceiling), dict(rights)
        self._shared = _coord(store); self._epoch, self._digest = epoch, digest; self._rebuild(); self._seq = epoch
    # ---- construction: ONLY from the durable log ----
    @classmethod
    def bootstrap(cls, store, base_program, base_ceiling, *, rights_id="rights-syn-1"):
        """one-time SYNTHETIC genesis (epoch 1: program current and not revoked, ceiling current, rights ALLOWED). Refused if the source already has any record"""
        if store.list_prefix(LOG): _refuse("SIM_AUTHORITY_ALREADY_ESTABLISHED_HELD")
        rec = {"epoch": 1, "prev": GENESIS, "change": "GENESIS", "program": {}, "ceiling": {}, "rights": {"state": "ALLOWED", "id": rights_id}}; _check_state(rec["program"], rec["ceiling"], rec["rights"])
        b = _canon(rec)
        try: ok = store.put_if_absent(LOG + "%020d" % 1, b)
        except UnknownCommit: ok = True
        if not ok: _refuse("SIM_AUTHORITY_ALREADY_ESTABLISHED_HELD")
        return cls.load(store, base_program, base_ceiling)
    @staticmethod
    def read_log(store):
        """strict reader: consecutive epochs from 1, exact record shape, prev digest chain; -> list of (record, digest)"""
        keys = store.list_prefix(LOG); out, prev = [], GENESIS
        if not keys: _refuse("SIM_AUTHORITY_SOURCE_ABSENT_HELD")
        for n, k in enumerate(keys, 1):
            if k != LOG + "%020d" % n: _refuse("SIM_AUTHORITY_LOG_INVALID_HELD", "epoch gap or foreign key at %s" % k)
            got = store.get(k)
            try:
                r = json.loads(got[0].decode("ascii"))
                if type(r) is not dict or set(r) != {"epoch", "prev", "change", "program", "ceiling", "rights"} or r["epoch"] != n or r["prev"] != prev or type(r["change"]) is not str or got[0] != _canon(r): raise ValueError("record")
                _check_state(r["program"], r["ceiling"], r["rights"])
            except Refusal: raise
            except (ValueError, UnicodeDecodeError, KeyError, TypeError): _refuse("SIM_AUTHORITY_LOG_INVALID_HELD", "record %d" % n)
            prev = _dig(got[0]); out.append((r, prev))
        return out
    @classmethod
    def load(cls, store, base_program, base_ceiling):
        log = cls.read_log(store); r, dg = log[-1]; return cls(store, base_program, base_ceiling, r["program"], r["ceiling"], r["rights"], r["epoch"], dg)
    # ---- state ----
    def _rebuild(self):
        with self._lock:
            self._p, self._c = {}, {}
            p = dataclasses.replace(self._bp, **copy.deepcopy(self._d_program)); c = dataclasses.replace(self._bc, **copy.deepcopy(self._d_ceiling))
            self._p[(p.ref_type, p.target_id)] = p; self._c[(c.ref_type, c.target_id)] = c
    def hold(self): return _SharedSection(self._shared, super().hold())
    def _refresh(self):
        """R89: adopt the DURABLE log head at this instant (any handle over the same source). The state this handle held must be a PREFIX of the log (same digest at its epoch), else the source forked and every use holds."""
        with self._shared:
            log = self.read_log(self._st)
            if len(log) < self._epoch or log[self._epoch - 1][1] != self._digest: _refuse("SIM_AUTHORITY_SOURCE_FORKED_HELD", "held epoch %d is not a prefix of the durable log" % self._epoch)
            r, dg = log[-1]
            with self._lock:
                if r["epoch"] != self._epoch:
                    self._d_program, self._d_ceiling, self._d_rights = copy.deepcopy(r["program"]), copy.deepcopy(r["ceiling"]), copy.deepcopy(r["rights"]); self._epoch, self._digest = r["epoch"], dg; self._rebuild(); self._seq = self._epoch
    def evidence(self): self._refresh(); return AuthorityEvidence(self._epoch, self._digest)
    def resolve(self, program_ref, ceiling_pin): self._refresh(); return super().resolve(program_ref, ceiling_pin)
    def effect_state(self):
        """R88: the JOINT current-use state at ONE instant (one lock hold): program, ceiling and rights are read together with the epoch they belong to. -> (AuthorityEvidence, problems tuple). Equal fresh evidence alone never authorises an effect; this joint state must be empty of problems."""
        self._refresh()
        with self._lock:
            pr, ce, ri = copy.deepcopy(self._d_program), copy.deepcopy(self._d_ceiling), copy.deepcopy(self._d_rights); ev = AuthorityEvidence(self._epoch, self._digest)
        return ev, state_problems(pr, ce, ri)
    @classmethod
    def eligibility_at(cls, store, epoch, digest):
        """R94: the HISTORICAL joint eligibility of one recorded (epoch, digest): the epoch must be an exact member of the durable log and the state RECORDED at that epoch must itself have allowed a fresh effect. -> tuple of problem names (empty = eligible). Pure read; membership alone is never enough."""
        log = cls.read_log(store)
        if type(epoch) is not int or type(digest) is not str or not (1 <= epoch <= len(log)) or log[epoch - 1][1] != digest: return ("EPOCH_NOT_A_MEMBER_OF_THE_DURABLE_LOG",)
        r = log[epoch - 1][0]; return state_problems(r["program"], r["ceiling"], r["rights"])
    @property
    def epoch(self): return self._epoch
    def put_program(self, art): _refuse("SIM_AUTHORITY_PUT_REFUSED_HELD", "state is rebuilt only from the durable log")
    def put_ceiling(self, art): _refuse("SIM_AUTHORITY_PUT_REFUSED_HELD", "state is rebuilt only from the durable log")
    def _append(self, change, patch):
        """R89: the change is a PATCH (`patch(program, ceiling, rights) -> (program, ceiling, rights)`) applied to the LATEST durable state inside the shared coordinator, never to descriptors captured earlier: a stale caller can no longer clear another writer's revocation (epoch 2 revoked, epoch 3 must keep it). Ingress and egress are detached copies."""
        self._guard_mutation()
        with self._shared:
            self._refresh()
            with self._lock:
                program, ceiling, rights = patch(copy.deepcopy(self._d_program), copy.deepcopy(self._d_ceiling), copy.deepcopy(self._d_rights)); _check_state(program, ceiling, rights)
                cur = self.read_log(self._st)
                if cur[-1][0]["epoch"] != self._epoch or cur[-1][1] != self._digest: _refuse("SIM_AUTHORITY_SOURCE_MOVED_HELD", "another writer advanced the source")
                n = self._epoch + 1; rec = {"epoch": n, "prev": self._digest, "change": change, "program": program, "ceiling": ceiling, "rights": rights}; b = _canon(rec); key = LOG + "%020d" % n
                try: ok = self._st.put_if_absent(key, b)
                except UnknownCommit:
                    got = self._st.get(key); ok = got is not None and got[0] == b            # lost acknowledgement: reconcile by the EXACT key and bytes, never assume
                    if not ok: _refuse("SIM_AUTHORITY_WRITE_UNKNOWN_HELD")
                if not ok: _refuse("SIM_AUTHORITY_SOURCE_MOVED_HELD", "epoch %d already written" % n)
                self._d_program, self._d_ceiling, self._d_rights, self._epoch, self._digest = copy.deepcopy(program), copy.deepcopy(ceiling), copy.deepcopy(rights), n, _dig(b); self._rebuild(); self._seq = n
    def mutate_program(self, ref, **kw):
        if (ref.ref_type, ref.target_id) != (self._bp.ref_type, self._bp.target_id): _refuse("SIM_AUTHORITY_UNKNOWN_PROGRAM_HELD")
        kw = copy.deepcopy(kw); self._append("PROGRAM", lambda p, c, r: (dict(p, **kw), c, r))
    def mutate_ceiling(self, pin, **kw):
        if (pin.ref_type, pin.target_id) != (self._bc.ref_type, self._bc.target_id): _refuse("SIM_AUTHORITY_UNKNOWN_CEILING_HELD")
        kw = copy.deepcopy(kw); self._append("CEILING", lambda p, c, r: (p, dict(c, **kw), r))
    def set_rights(self, state, evidence_id=None):
        self._append("RIGHTS", lambda p, c, r: (p, c, {"state": state, "id": evidence_id or r["id"]}))
    def rights_port(self, key, f, avail, asof):
        """rights evidence whose `version` is the NON-REPEATING authority epoch: a restore of an earlier grant is a NEW epoch, never a reused version"""
        self._refresh()
        with self._lock: st, i, e = self._d_rights["state"], self._d_rights["id"], self._epoch
        return V.RightsEvidence(st, 0, i, None, e)
