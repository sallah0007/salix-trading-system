"""R92 B (SIM ONLY; CODER_AUTHORED; no real ancestry resolver, completeness witness, policy or authority is appointed, and none is inferred from this fixture). An independently PINNED synthetic ancestry graph (model, generation, issuance, accepted feature, causal parents, FW results) classified for the ML consumer as STANDALONE / FW_AUGMENTED / WITHHELD. Three independent derivations must AGREE or the answer is WITHHELD (fail closed): (1) `closure.derive` on a ClosureRecord built from the graph, (2) a separate reachability ORACLE written here, (3) the pinned digest carried separately (`Pin`). WITHHELD cases: unknown edge class, undeclared FW ancestry, declared-but-absent FW ancestry, cycle, wrong node version, contradictory edges, missing/unresolved edges, a model/generation with NO issuance (a self-asserted id), a generation that is not an ancestor of the subject, unpinned/changed graph. LIMITS: no one is named as the witness that the edge set is the whole union (the source names none); a PASS is a SIM candidate, `qualified` stays False."""
import contextlib, copy, hashlib, json, threading, time
from ..errors import Refusal
from ..ml import closure as CL
STANDALONE, AUGMENTED, WITHHELD = "STANDALONE", "FW_AUGMENTED", "WITHHELD"
class Graph:
    def __init__(self, subject, nodes, edges, *, declared="ML_STANDALONE", issuances=(), versions=None, missing=(), unresolved=(), model_generation=None):
        self.subject, self.nodes, self.edges, self.declared, self.issuances = subject, dict(nodes), [tuple(e) for e in edges], declared, tuple(tuple(i) for i in issuances); self.versions = dict(versions or {}); self.missing, self.unresolved = tuple(missing), tuple(unresolved); self.mg = tuple(model_generation) if model_generation else None
    def as_obj(self): return {"subject": self.subject, "nodes": {k: list(v) for k, v in sorted(self.nodes.items())}, "edges": sorted(map(list, self.edges)), "declared": self.declared, "issuances": sorted(map(list, self.issuances)), "versions": self.versions, "missing": list(self.missing), "unresolved": list(self.unresolved), "mg": list(self.mg) if self.mg else None}
    def digest(self): return hashlib.sha256(json.dumps(self.as_obj(), sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
class Pin:
    """the INDEPENDENT carried expectation: the graph digest, the subject, and the exact node versions. Never derived from the graph being classified."""
    def __init__(self, digest, subject, versions, origin="CARRIED"): self.digest, self.subject, self.versions, self.origin = digest, subject, dict(versions), origin      # R98: `origin` CARRIED = supplied from a source OUTSIDE the candidate graph
    @classmethod
    def of(cls, g): return cls(g.digest(), g.subject, g.versions, origin="DERIVED_FROM_CANDIDATE")      # R98: a pin made FROM the candidate is never the sole authority of a strict integrated run
def oracle(g):
    """independent reachability: (ancestors, fw_taint, cycle). child -> parent walk over CONTENT edges only; written separately from closure.derive"""
    par = {}
    for p, c, cls, content in g.edges:
        if cls == "ADMINISTRATIVE_NON_CONTENT_EDGE" or not content: continue
        par.setdefault(c, set()).add(p)
    seen, order, cyc = set(), [g.subject], False
    def walk(n, path):
        nonlocal cyc
        for p in par.get(n, ()):
            if p in path: cyc = True; continue
            if p not in seen: seen.add(p); walk(p, path | {p})
    walk(g.subject, {g.subject})
    fw = any(g.nodes.get(a, ("", ""))[0] in ("FW_RESULT", "FW_MODEL") for a in seen) or any(cls == "FW_PREDICTIVE_EDGE" and (c == g.subject or c in seen) for p, c, cls, content in g.edges if content)
    return seen, fw, cyc
def _record(g, taint_declared):
    nodes = tuple(CL.ClosureNode(k, v[0], v[1], "SYN:" + k) for k, v in sorted(g.nodes.items()))
    edges = tuple(CL.ClosureEdge(p, c, cls, "SYN-EVIDENCE", bool(content)) for p, c, cls, content in g.edges)
    return CL.ClosureRecord("CL-SYN", g.subject, "FEATURE", g.nodes[g.subject][1], "POL-SYN", "1", "h" * 8, nodes, edges, tuple(g.unresolved), tuple(), tuple(g.missing), not (g.missing or g.unresolved), taint_declared, ("SYN-FW",) if taint_declared else (), taint_declared, "PASS" if not taint_declared else "FAIL_CLOSED", (), 0, "R", "1", "h" * 8, "f" * 8)

ROLES = {"MODEL_GENERATION_INPUT_EDGE": (("MODEL",), ("GENERATION",)), "DATASET_SOURCE_EDGE": (("DATASET",), ("MODEL", "FEATURE", "DATASET")), "LEARNED_DERIVED_MODEL_EDGE": (("GENERATION",), ("FEATURE", "MODEL"))}
def structure_problems(g):
    """R97: EXACT structural validity, checked BEFORE any coercion or traversal: every edge is (str, str, str-class, bool) with the Boolean EXACT (the string 'False' and the integer 1 are malformed, never coerced to True); the learned
    classes carry the right node CLASSES and DIRECTION; the model/generation pair `mg` is a real MODEL->GENERATION link; every issuance is a real live (MODEL, GENERATION) link; the subject's OWN producing pair (its generation and that generation's models)
    carries an issuance and node versions. Upstream learned-parent chains stay legitimate (classes/direction validated; an issuance is required only for the subject's own producing pair, a named limit). Returns a sorted list of tags."""
    out = set(); E = []
    for e in g.edges:
        if type(e) is not tuple or len(e) != 4 or not all(type(x) is str for x in e[:3]) or type(e[3]) is not bool: out.add("EDGE_MALFORMED")
        else: E.append(e)
    if "EDGE_MALFORMED" in out: return sorted(out)
    kind = lambda n: g.nodes.get(n, ("", ""))[0]; live = lambda e: e[3] and e[2] != "ADMINISTRATIVE_NON_CONTENT_EDGE"
    for p, c, cls, content in E:
        if content and cls in ROLES and not (kind(p) in ROLES[cls][0] and kind(c) in ROLES[cls][1]): out.add("EDGE_ROLE_OR_DIRECTION")
    links = {(p, c) for p, c, cls, content in E if live((p, c, cls, content)) and cls == "MODEL_GENERATION_INPUT_EDGE" and kind(p) == "MODEL" and kind(c) == "GENERATION"}
    for i in g.issuances:
        if type(i) is not tuple or len(i) != 2 or i not in links: out.add("ISSUANCE_NOT_A_LINK")
    if g.mg is not None:
        if type(g.mg) is not tuple or len(g.mg) != 2 or g.mg not in links: out.add("MODEL_GENERATION_PAIR_NOT_A_LINK")
    gens = {p for p, c, cls, content in E if live((p, c, cls, content)) and c == g.subject and cls == "LEARNED_DERIVED_MODEL_EDGE" and kind(p) == "GENERATION"}
    if gens and g.mg is None: out.add("MODEL_GENERATION_PAIR_MISSING")
    for ge in gens:
        pairs = [(m, x) for (m, x) in links if x == ge]
        if not pairs: out.add("PRODUCING_GENERATION_HAS_NO_MODEL_LINK")
        for pr in pairs:
            if pr not in g.issuances: out.add("NO_ISSUANCE_FOR_THE_MODEL_GENERATION_PAIR")
            for n in pr:
                if n not in g.versions: out.add("PRODUCING_NODE_VERSION_MISSING")
        if ge not in g.versions: out.add("PRODUCING_NODE_VERSION_MISSING")
    return sorted(out)
def classify(g, pin):
    """-> (class, reasons, evidence). Every doubt is WITHHELD."""
    R = []
    if pin is None or type(pin) is not Pin: return WITHHELD, ["NO_INDEPENDENT_PIN"], None
    if g.digest() != pin.digest: R.append("GRAPH_DIFFERS_FROM_THE_PINNED_DIGEST")
    if g.subject != pin.subject or g.subject not in g.nodes: R.append("SUBJECT_NOT_THE_PINNED_ONE")
    if g.versions != pin.versions or any(g.nodes.get(k, (None, None))[1] != v for k, v in pin.versions.items()): R.append("NODE_VERSION_NOT_THE_PINNED_ONE")
    if g.declared not in ("ML_STANDALONE", "ML_FW_AUGMENTED"): R.append("DECLARED_CLASS_UNKNOWN")
    keys = {}
    for p, c, cls, content in g.edges:
        if cls not in CL.EDGE_CLASSES or cls == "UNKNOWN": R.append("UNKNOWN_EDGE_CLASS")
        if (p, c) in keys and keys[(p, c)] != (cls, content): R.append("CONTRADICTORY_EDGES")
        keys[(p, c)] = (cls, content)
        if p not in g.nodes or c not in g.nodes: R.append("EDGE_ENDPOINT_NOT_A_NODE")
    sp = structure_problems(g); R.extend(sp)
    if "EDGE_MALFORMED" in sp: return WITHHELD, sorted(set(R)), None      # R97: nothing below may coerce a malformed edge
    if g.missing: R.append("MISSING_EDGES")
    if g.unresolved: R.append("UNRESOLVED_EDGES")
    seen, fw, cyc = oracle(g)
    if cyc: R.append("CYCLE")
    if g.mg is not None:
        m, ge = g.mg
        if ge not in seen: R.append("GENERATION_NOT_AN_ANCESTOR_OF_THE_SUBJECT")
        if m not in seen: R.append("MODEL_NOT_AN_ANCESTOR_OF_THE_SUBJECT")
        if (m, ge) not in g.issuances: R.append("NO_ISSUANCE_FOR_THE_MODEL_GENERATION_PAIR")      # a self-asserted model id
    declared_aug = g.declared == "ML_FW_AUGMENTED"
    if fw and not declared_aug: R.append("FW_ANCESTRY_UNDECLARED")
    if declared_aug and not fw: R.append("AUGMENTED_DECLARED_BUT_NO_FW_ANCESTRY")
    try: v = CL.derive(_record(g, declared_aug and fw))
    except Refusal as e: v = None; R.append("CLOSURE_RECORD_REFUSED:" + e.code)
    if v is not None:
        want = {"FW_TAINT_REACHED", "FW_TAINT_DECLARED", "ML_FW_AUGMENTED_ANCESTRY_DECLARED"} if (declared_aug and fw) else set()
        if set(v.reasons) != want and not R: R.append("CLOSURE_DERIVATION_DISAGREES_WITH_THE_ORACLE:" + ",".join(sorted(set(v.reasons) ^ want))[:100])
        if v.derived_fw_taint != fw and not cyc: R.append("TAINT_DISAGREEMENT")
    cls = WITHHELD if R else (AUGMENTED if declared_aug else STANDALONE)
    return cls, sorted(set(R)), {"graph": g.digest(), "ancestors": sorted(seen), "fw": fw, "declared": g.declared, "qualified": False}

def world_problem(g, want):
    """R96: the FIRST problem (a short tag) binding the graph's CONTENT relationships to an INDEPENDENT world identity `want` = {subject, version, dataset, generation}, or None. The binding is on the producing chain of the SUBJECT, never on "some node somewhere in the graph" (R95 accepted a disconnected `outside` node as the match while the connected one was another dataset): exactly one GENERATION feeds the subject by a content LEARNED_DERIVED_MODEL_EDGE and it is the world's; the DATASET source(s) of that generation's model(s) are exactly the world's (a second dataset into the same model is a wrong/extra branch); a DATASET/GENERATION node not connected to the subject at all is held; recorded versions must agree. Further upstream ancestors (the legitimate learned-parent chain) are allowed. Administrative / non-content edges never connect. NOT a real ancestry resolver or completeness witness."""
    sp = structure_problems(g)
    if sp: return "STRUCTURE_" + sp[0]
    sub = g.nodes.get(g.subject)
    if sub is None or sub[0] != "FEATURE" or g.subject != want["subject"] or sub[1] != want["version"]: return "SUBJECT_NOT_THIS_ROW"
    seen = oracle(g)[0]; kind = lambda n: g.nodes.get(n, ("", ""))[0]; val = lambda n: g.nodes[n][1]
    live = lambda e: e[3] is True and e[2] != "ADMINISTRATIVE_NON_CONTENT_EDGE"
    for k, kd in (("dataset", "DATASET"), ("generation", "GENERATION")):
        if [n for n, v in g.nodes.items() if v[0] == kd and n not in seen]: return kd + "_NODE_NOT_CONNECTED_TO_THE_SUBJECT"
    gens = {e[0] for e in g.edges if live(e) and e[1] == g.subject and e[2] == "LEARNED_DERIVED_MODEL_EDGE" and kind(e[0]) == "GENERATION"}
    if {val(n) for n in gens} != {want["generation"]} or len(gens) != 1: return "GENERATION_NOT_THIS_ROW"
    models = {e[0] for e in g.edges if live(e) and e[1] in gens and e[2] == "MODEL_GENERATION_INPUT_EDGE"}
    dss = {e[0] for e in g.edges if live(e) and e[1] in models and e[2] == "DATASET_SOURCE_EDGE" and kind(e[0]) == "DATASET"}
    if not models or {val(n) for n in dss} != {want["dataset"]}: return "DATASET_NOT_THIS_ROW"
    for n, w in ((n, want["generation"]) for n in gens): 
        if n in g.versions and g.versions[n] != w: return "GENERATION_VERSION_NOT_THIS_ROW"
    for n in dss:
        if n in g.versions and g.versions[n] != want["dataset"]: return "DATASET_VERSION_NOT_THIS_ROW"
    return None

KNOWN_KINDS = ("FEATURE", "GENERATION", "MODEL", "DATASET", "FW_RESULT", "FW_MODEL")
def integrated_problems(g, pin):
    """R98 (STRICT INTEGRATED SIMULATION only; the older optional demonstrations and `classify` are unchanged): -> sorted tags (empty = none). Requires (1) an INDEPENDENTLY CARRIED pin (never `Pin.of(candidate)` as the sole authority); (2) every node of a known kind and CONNECTED to the subject (no stray, unknown or disconnected node);
    (3) EVIDENCE for EVERY applicable content-carrying learned link: each live LEARNED_DERIVED_MODEL_EDGE that reaches the subject needs a live MODEL->GENERATION link for its generation, a supplied issuance for each such (model, generation) pair, and node versions equal to the node values for the generation and each model; (4) `mg` is the subject's OWN producing pair when the subject has a direct producing generation (and absent otherwise).
    No production issuance field is invented and there is no one-generation rule: chains of any length are accepted when every link is evidenced."""
    out = set()
    if type(pin) is not Pin or getattr(pin, "origin", None) != "CARRIED": out.add("PIN_NOT_INDEPENDENTLY_CARRIED")
    out.update(structure_problems(g))
    if "EDGE_MALFORMED" in out: return sorted(out)
    kind = lambda n: g.nodes.get(n, ("", ""))[0]; seen = oracle(g)[0] | {g.subject}; live = lambda e: e[3] is True and e[2] != "ADMINISTRATIVE_NON_CONTENT_EDGE"
    for n, v in g.nodes.items():
        if type(v) is not tuple or len(v) != 2 or v[0] not in KNOWN_KINDS: out.add("UNKNOWN_NODE_KIND")
        elif n not in seen: out.add("DISCONNECTED_NODE")
    links = {(e[0], e[1]) for e in g.edges if live(e) and e[2] == "MODEL_GENERATION_INPUT_EDGE" and kind(e[0]) == "MODEL" and kind(e[1]) == "GENERATION"}
    gens_all = {e[0] for e in g.edges if live(e) and e[2] == "LEARNED_DERIVED_MODEL_EDGE" and kind(e[0]) == "GENERATION" and e[1] in seen}
    for ge in gens_all:
        pairs = [pr for pr in links if pr[1] == ge]
        if not pairs: out.add("LEARNED_LINK_HAS_NO_MODEL_LINK")
        if g.versions.get(ge) is None or g.versions.get(ge) != g.nodes[ge][1]: out.add("LEARNED_LINK_VERSION_MISSING_OR_DIFFERENT")
        for pr in pairs:
            if pr not in g.issuances: out.add("LEARNED_LINK_NO_ISSUANCE")
            if g.versions.get(pr[0]) is None or g.versions.get(pr[0]) != g.nodes[pr[0]][1]: out.add("LEARNED_LINK_VERSION_MISSING_OR_DIFFERENT")
    own = {e[0] for e in g.edges if live(e) and e[1] == g.subject and e[2] == "LEARNED_DERIVED_MODEL_EDGE" and kind(e[0]) == "GENERATION"}
    if own and (g.mg is None or g.mg[1] not in own): out.add("MG_NOT_THE_SUBJECTS_PRODUCING_PAIR")
    if not own and g.mg is not None: out.add("MG_WITHOUT_A_DIRECT_PRODUCING_GENERATION")
    if not gens_all and g.issuances: out.add("ISSUANCE_WITHOUT_A_LEARNED_LINK")
    return sorted(out)
def integrated_evidence(g, pin):
    """R99 item 12: the STRICT ENTRY EVIDENCE a strict integrated consume binds into its durable request: the pin's origin and digest, the graph digest and, PER LEARNED LINK that reaches the subject, [model, generation, model version, generation version, issued]. It is derived from the authoritative evidence at the strict check (never from an origin string or a self-hash alone); the composite requires every link issued."""
    kind = lambda n: g.nodes.get(n, ("", ""))[0]; seen = oracle(g)[0] | {g.subject}; live = lambda e: e[3] is True and e[2] != "ADMINISTRATIVE_NON_CONTENT_EDGE"
    gens = {e[0] for e in g.edges if live(e) and e[2] == "LEARNED_DERIVED_MODEL_EDGE" and kind(e[0]) == "GENERATION" and e[1] in seen}
    links = sorted([e[0], e[1], str(g.versions.get(e[0])), str(g.versions.get(e[1])), (e[0], e[1]) in g.issuances] for e in g.edges if live(e) and e[2] == "MODEL_GENERATION_INPUT_EDGE" and kind(e[0]) == "MODEL" and e[1] in gens)
    return {"pin_origin": getattr(pin, "origin", None), "pin": pin.digest, "graph": g.digest(), "links": links}
def strict_evidence_ok(anc):
    """R100 item 14: the request's ancestry binding carries the STRICT ENTRY EVIDENCE (independently CARRIED pin whose digest equals the bound one, the graph digest, and EVERY learned link issued). Shared by the composite seal and the standalone strict reader."""
    if type(anc) is not dict: return False
    ev = anc.get("integrated")
    return type(ev) is dict and ev.get("pin_origin") == "CARRIED" and ev.get("pin") == anc.get("pin") and type(ev.get("links")) is list and ev.get("graph") == anc.get("graph") and all(type(l) is list and len(l) == 5 and l[4] is True for l in ev["links"])
class AuthoritativeSource:
    """R98: an SIM evidence store holding the ancestry (graph, pin); `get()` returns DEEP COPIES (a caller that mutates a returned copy changes nothing: a harmless detached mutation) and raises when the authoritative evidence is lost (a hold). `replace`/`drop` are the test seams for a swap/loss.
    R99 item 11: the source is also VERSIONED. Every `replace` and `drop` advances a monotone `version` (an ABA - replace with something else, then back - still moves it), `token()` returns the current version (raises when lost) and `read_fenced()` returns (version, graph, pin) bracketed by two version reads, so a loss/swap/ABA DURING or between reads is visible to the effect guard of the consumers (they compare the token at the LAST read before the write)."""
    def __init__(self, graph, pin): self._v = (copy.deepcopy(graph), copy.deepcopy(pin)); self.version = 1; self._mx = threading.RLock(); self.waiting = 0; self.pubwait = 0; self._wl = threading.Lock(); self._tl = threading.local()
    def get(self):
        if self._v is None: raise LookupError("authoritative ancestry evidence lost")
        return copy.deepcopy(self._v)
    def token(self):
        if self._v is None: raise LookupError("authoritative ancestry evidence lost")
        return self.version
    def _mutate(self, fn):
        """R100 item 13: every withdrawal/replacement is serialised with the PUBLICATION WINDOW of every consumer of this source. A thread that is not the publisher BLOCKS here until the window closes (its mutation then completes AFTER the durable publication: the effect is a legitimate pre-withdrawal one); the publisher's own thread (a harness callback inside the guard, e.g. the provider's final read) re-enters and is caught by the token bracket of the guard itself; there is NO callback between the last token read and the put."""
        if getattr(self._tl, "put", False): raise Refusal("ancestry", code="SIM_ANCESTRY_WITHDRAWAL_DURING_THE_PUT_HELD")      # R101 item 32: the publisher's OWN thread may not withdraw or replace the source while the durable put is in progress (a synchronous wrapper of the store used to drop it immediately before the real put: the withdrawal was then 'before' the window closed and the publication still went through)
        with self._wl: self.waiting += 1
        try:
            with self._mx: fn()
        finally:
            with self._wl: self.waiting -= 1
    def replace(self, graph, pin): self._mutate(lambda: (setattr(self, "_v", (copy.deepcopy(graph), copy.deepcopy(pin))), setattr(self, "version", self.version + 1)))
    def drop(self): self._mutate(lambda: (setattr(self, "_v", None), setattr(self, "version", self.version + 1)))
    @contextlib.contextmanager
    def put_phase(self):
        """R101 item 32: marks the ACTUAL durable put of this thread; any withdrawal or replacement attempted by this same thread while it is set is a typed hold (the put is then not performed). Re-entrant."""
        prev = getattr(self._tl, "put", False); self._tl.put = True
        try: yield
        finally: self._tl.put = prev
    @contextlib.contextmanager
    def publication(self):
        """R100 item 13: the in-process exclusion a consumer holds from the effect guard THROUGH the durable put (re-entrant per thread). Cross-process exclusion is NOT provided here (named hold: it needs the storage/publisher owners' conditional commit)."""
        depth = getattr(self._tl, "d", 0)
        if depth == 0:      # WRITER ARRIVAL ORDER (R100): a mutator that was already blocked here arrived FIRST and is linearised first. A publisher that does not yet hold the window therefore lets an already-waiting mutator take it (bounded, so a stuck mutator can never starve the publisher); otherwise a window released and re-taken at once would starve the waiting withdrawal and the two orders would be a timing accident.
            end = time.time() + 2.0
            while self.waiting > 0 and time.time() < end: time.sleep(0.001)
        with self._wl: self.pubwait += 1
        try: self._mx.acquire()
        finally:
            with self._wl: self.pubwait -= 1
        self._tl.d = depth + 1
        try: yield
        finally:
            self._tl.d = depth; self._mx.release()
def publication_window(ancestry):
    """-> the context manager a consumer holds from its effect guard through the durable put: the source's own exclusion for a fenced `AuthoritativeSource.get`, else a no-op (an unfenced source cannot be excluded: its callers keep the PARTIAL label)"""
    own = getattr(ancestry, "__self__", None)
    return own.publication() if own is not None and hasattr(own, "publication") and getattr(ancestry, "__name__", "") == "get" else contextlib.nullcontext()
_NATIVE_METHODS = ("get", "token", "_mutate", "replace", "drop", "put_phase", "publication")
def native_source(ancestry):
    """R102: -> the `AuthoritativeSource` whose own `get` this callable IS, else None. The exclusion that matters is the source's OWN lock tied to its OWN token and write, so it is accepted only when (a) the callable is the bound `AuthoritativeSource.get` of an instance of that class (not a forwarding wrapper, a Reader, a lambda or a look-alike), (b) the class has not overridden any of the exclusion, token or mutation methods, and (c) the instance carries no per-instance override of them (a no-op `publication` or `put_phase` attached to the object). A duck-typed object that merely exposes `token` and a `publication()` returning a null context is a NO-OP guard and is not native."""
    own = getattr(ancestry, "__self__", None)
    if own is None or not isinstance(own, AuthoritativeSource) or getattr(ancestry, "__func__", None) is not AuthoritativeSource.get: return None
    if any(getattr(type(own), n, None) is not getattr(AuthoritativeSource, n) for n in _NATIVE_METHODS) or any(n in vars(own) for n in _NATIVE_METHODS): return None
    return own
def require_exclusion(ancestry, strict):
    """R102 (tightens R101 item 32): a STRICT consumer needs the source's OWN native in-process exclusion (see `native_source`). A fence token alone (Reader) is `SIM_ANCESTRY_FENCED_SOURCE_WITHOUT_EXCLUSION_HELD`; a token plus a foreign, forwarded, subclass-overridden or no-op `publication` / `put_phase` is `SIM_ANCESTRY_EXCLUSION_NOT_NATIVE_HELD`; both are typed holds BEFORE any effect (zero writes). An unfenced callable (no token at all) keeps its own strict hold elsewhere. The guard is cross-checked again at the write: `publication_window` / `put_phase` below only ever return the native source's window."""
    own = getattr(ancestry, "__self__", None)
    if not (strict and ancestry is not None and own is not None and getattr(ancestry, "__name__", "") == "get" and hasattr(own, "token")): return
    if native_source(ancestry) is not None: return
    raise Refusal("ancestry", code="SIM_ANCESTRY_EXCLUSION_NOT_NATIVE_HELD" if hasattr(own, "publication") or hasattr(own, "put_phase") else "SIM_ANCESTRY_FENCED_SOURCE_WITHOUT_EXCLUSION_HELD")
def put_phase(ancestry):
    """R101 item 32: the put-phase marker of the source (see `AuthoritativeSource.put_phase`), else a no-op"""
    own = getattr(ancestry, "__self__", None)
    return own.put_phase() if own is not None and hasattr(own, "put_phase") and getattr(ancestry, "__name__", "") == "get" else contextlib.nullcontext()
def source_token(ancestry):
    """-> the fence token of a callable ancestry source that exposes one (`AuthoritativeSource.get`), else None (an unfenced source). Raises LookupError when the evidence is lost."""
    own = getattr(ancestry, "__self__", None)
    return own.token() if own is not None and hasattr(own, "token") and getattr(ancestry, "__name__", "") == "get" else None
