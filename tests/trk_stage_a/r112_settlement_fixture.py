"""R112 checkpoint A (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): SHARED same-Gateway settlement fixture built from the Manager R112 construction (items 10-13). The feed's OWN Gateway (f.w.o['B'][1].gateway) resolves a, b (CROSS_INSTRUMENT_DENIED at clock 62; RESOLUTION_BEFORE_SETTLEMENT at 54) and c through the genuine resolver with the SIM policy authority; a real ResponseIssuer issues the parent from that Gateway, a FRESH issuer recovers it and reads it back before the receiver. LABEL: policy/field/snapshot ports are SIM reachability ports (never real authority); no legacy label; no second Gateway; no monkeypatch ships in source (the patches live ONLY in this test fixture, restored on exit)."""
import contextlib, hashlib, json
from dataclasses import asdict, replace
from types import SimpleNamespace
from unittest.mock import patch
from stage_a.gateway import contracts as C, v038 as V, resolver_policy as RP
from stage_a.candidate_s3a import sim_assembly as SA, sim_feed as SF, sim_strict_profile as SP
from stage_a.candidate_s3a.sim_settled_parent import SettledParent
from stage_a.gateway.consumer_request import ManifestRegistry, ConsumerRequestManifest, Refusal
from stage_a.gateway.response_issue import ResponseIssuer, GOVERNED_EXACT
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r106_gateway import A
from .r126_clock import AV_CLOCK
from .test_r107_profile import DF, EXPS
from .test_r109_failed import run
from . import test_r111_gate as _G111      # module import: a bare `Gate` name here would make this fixture collect the R111 test class
IDS = [b'1' * 16, b'2' * 16, b'0123456789:;<=>?']
KEYS = [(i.hex(), 1) for i in IDS]
POLICY = C.Ref('RESOLVER_POLICY_REF', b'tracker.gateway.resolver', b'1', b'p' * 32)
@contextlib.contextmanager
def legacy_off():
    """The isolated-run label: legacy fixture scope None for the duration, restored in finally."""
    old = C.SimulatedGateway.legacy_fixture_scope; C.SimulatedGateway.legacy_fixture_scope = None
    try: yield
    finally: C.SimulatedGateway.legacy_fixture_scope = old
def registry(horizon='h', interval=(0, 65)):
    kinds = frozenset(['RAW'])
    r = ManifestRegistry(require=True, feature_key_of=lambda e: (e.feature_id.hex(), int(e.feature_version)), instrument_of=lambda i: 'XAUUSD', timeframe_of=lambda t: 'H1', label_access_classes=frozenset(['NONE']), missingness_behaviors=frozenset(['STOP']), raw_semantic_kinds=kinds, require_full=True, require_context=True, enforce_fence=True, run_of=lambda r: 'run', provider_of=lambda r: 'SIM_FIXTURE')
    features = tuple(key + ('REQUIRED' if n == 2 else 'OPTIONAL',) for n, key in enumerate(KEYS))
    for side in ('FW', 'ML'):
        m = ConsumerRequestManifest(side, 'build', 'policy', 'AS_KNOWN_REPLAY', 'run', 'try', 'XAUUSD', ('H1',), horizon, interval, features, (), (), ('SIM_FIXTURE',), 'STOP', True, 'NONE', tuple(key + ('RAW',) for key in KEYS))
        r.register('parent' + side, m)
        for s in ('a' + side, 'b' + side, side.lower() + '-a'): r.bind_sub(s, 'parent' + side)
    return r
def digest(x): return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
def body(p): return {key: v for key, v in asdict(p).items() if key != 'package_hash'}
def source_ports():
    return SimpleNamespace(raw_semantic_kinds=frozenset(['RAW']), snapshot_of=lambda e: ('H1', 'snap1'), lineage_of=lambda e: 'lin1', tie_break_of=lambda e: None, policy_hash_of=lambda p: 'hash:' + p, resolver_policy_hash_of_ref=lambda p: p.target_hash.hex(), watermark_ref_of=lambda w: 'wm' + str(w), watermarks_current=lambda w: w in ('wm60', 'wm100'), event_context_of=lambda m: ((), 'COMPLETE'))
def make_issuer(g, r, store):
    return ResponseIssuer(gateway=g, registry=r, hasher=digest, content_of=body, successor_of=lambda *args: None, formula_identity_of=lambda e: 'formula', resolver_policy=POLICY.target_id.decode(), label_access_classes=frozenset(['NONE']), missingness_behaviors=frozenset(['STOP']), optional_degradation_permitted=True, durable=store, full_source=source_ports())
def sides_for(k, g_of, a):
    own = {i.consumer_id: i for i in SA.window_identities()}; out = {}
    for side in (('FW', 'ML') if k == 'fw' else ('ML',)):
        subs = ['a' + side, 'b' + side, side.lower() + '-a']
        kids = [(subs[n], V.FinalResolutionIdentity(side, 'build', 'XAUUSD', 'Wa' + subs[n]), C.DependencyEntry(IDS[n], '1', 'OPTIONAL', 'close', a, a, a, a, a), b'z' * 16) for n in range(2)]
        out[side] = dict(parent='parent' + side, keys=list(KEYS), subs=subs, children=kids, context=dict(build='build', run='run', attempt='try', policy='policy'), principal=own[side])
    return out
def v6(k, sp):
    from .test_r107_source import make
    from .test_r107_facts import table; from .test_r107_profile import ed; from .test_r108_receipts import receipts, CONTRACTS; from .test_r109_failed import FID
    return SP.enter(make(k), steps=SF.STEPS, facts=table(), expected_delivery=ed(k), receipts=receipts(), contracts=CONTRACTS, decision_clock=AV_CLOCK, failed_subjects=lambda: (), failed_closure={FID: ()}, settled_parent=sp)
from stage_a.coordination import attempt_time as AT
from stage_a.candidate_s3a import sim_attempt_time as ATM
from stage_a.schema import objects as O
class Env:
    """one SIM environment (registry, policy-authority port, durable parent store) that outlives the feed: a cold reopen builds a NEW feed and a NEW SettledParent over the SAME durable store"""
    def __init__(self, k, time_backend=None, time_witness=None, **reg):
        self.k = k; self.r = registry(**reg); self.a = SA.R('tc'); self.store = InMemoryObjectStore(); self.box = {}; self.atomic = time_backend is None and time_witness is None; self.time_backend = time_backend or ATM.MemBackend(); self.time_witness = time_witness if time_witness is not None else InMemoryObjectStore(); self.mints = []      # R122: with no explicit backend or witness the world uses the ATOMIC store-bound time source (strict, one commit with the journal head); an explicit backend / witness selects the preserved R115-R120 split design inside the explicit legacy scope      # R115: the durable attempt-time counter outlives every feed built over this environment
    def _install(self):
        old = C.SimulatedGateway.set_settlement_authority; a = self.a
        def install(g, st):
            old(g, st)
            g.set_policy_authority(SimpleNamespace(entries_for=lambda typ, i, v: [RP.GovernedEntry(x, i.decode(), 'CURRENT') for x in (POLICY, a) if (x.ref_type, x.target_id, x.target_version) == (typ, i, v)]), POLICY)
        return install
    def expect(self, kind, d, step):
        x = EXPS[self.k][kind, step]
        return dict(x, bindings_encoded=tuple(DF.encode(self._from_chain(replace(DF.decode(w), resolver_policy_ref=POLICY), step)) for w in x['bindings_encoded']))
    def _from_chain(self, b, step):
        """R115 (item 10): the acceptance-derived fields of the expected binding (available_asof = the accepted time; canonical_transition_ref = the accepted record + the independently recomputed typed transition hash) are read from the AUTHORITATIVE acceptance chain of the world under test through the publication path's own PUBLIC READ-ONLY `authoritative_inputs`, never from the delivered object and never hardcoded; every other field still comes from the clean reference"""
        from . import r115_independent_chain as IC
        w = self.box['f'].w; co = w.o['B'][1]; e = b.entry
        t, tref, _r, _n = IC.facts(w.a.rig.journals, w.rows, SA.T, w.chain['B'][step][1].row_hash)      # independent raw-record oracle (NOT RowPublication._derive)
        e2 = replace(e, available_asof=t, canonical_transition_ref=tref); return replace(b, entry=e2, delivered_feature_hash=O.delivered_hash(co.gateway.t, e2))
    def _time_source(self, recover=False):
        if self.atomic: return ATM.AtomicAttemptTime(start=20, fence=60, recover=recover)
        env = self; ts = ATM.DurableAttemptTime(self.time_backend, start=20, fence=60, witness=self.time_witness, recover=recover); om = ts.mint      # R116: a typed, bound state + an independent witness; create only when both are empty, recover needs both
        def mint(): v = om(); env.mints.append(v); return v      # every durable mint of every time-source instance built in this environment, in order
        ts.mint = mint; return ts
    @contextlib.contextmanager
    def active(self):
        with contextlib.ExitStack() as es:
            if not self.atomic: es.enter_context(AT.legacy_split_proof_scope())
            with self._active():
                yield self
    @contextlib.contextmanager
    def _active(self):
        with patch.object(A, 'REQUEST_REGISTRY', lambda: self.r), patch.object(C.SimulatedGateway, 'set_settlement_authority', self._install()), patch.object(ResponseIssuer, 'bind_outcomes', True), patch.object(SA, 'ATTEMPT_TIME', self._time_source):
            yield self
    def sp(self):
        g_of = lambda: self.box['f'].w.o['B'][1].gateway
        return SettledParent(gateway_of=g_of, issuer_for=lambda g: make_issuer(g, self.r, self.store), sides=sides_for(self.k, g_of, self.a), query_asof=60)
    def adopt(self, f):
        self.box['f'] = f; f.r.ports['expected_delivery'] = self.expect
        if self.k == 'ml': f.w.h1['ML']['RESOLVER_POLICY_ID'] = RP.RESOLVER_POLICY_ID
        return f
def trial(k, *, settle=True, gate=None, mutate=None, stages=None, strict=True):
    """Run the connected strict feed `k` ('fw' = paired, 'ml' = solo) with the genuine same-Gateway settlement through the SHIPPED SettledParent port (strict profile V6). `settle=False` = the pre-fix V5 True-gate baseline (a,b never resolved, parent never issued). Returns (feed, sp, store). The registry and the policy-authority port are SUPPLIED SIM values installed by this test fixture only (restored on exit)."""
    env = Env(k)
    with env.active():
        sp = env.sp()
        if mutate is not None: mutate(sp, env.store)
        f = env.adopt(v6(k, sp) if settle else _G111.Gate().v5(k, gate or (lambda *x: True)))
        if strict: run(f, k, **({} if stages is None else {'stages': stages(sp, env.store)}))
        else:
            from .test_r107_source import code
            env.box['code'] = code(run, f, k, **({} if stages is None else {'stages': stages(sp, env.store)}))
    return (f, sp, env.store) if strict else (f, sp, env.store, env.box['code'])
