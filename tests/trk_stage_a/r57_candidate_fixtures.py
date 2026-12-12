"""Shared candidate fixtures: the SAME logical values as tools/r57_registry_golden.py, built through the PUBLIC candidate codec.
Expected bytes/hashes are NEVER computed here: they come from the committed independent golden JSON."""
import hashlib, json, os
from stage_a.tracker.registry_candidate_synthetic import objects as O
from stage_a.tracker.registry_candidate_synthetic.wire import Basis, BasisSlot, BasisVector, PolicyRef, Proof, Scope, ScopeHeads

GOLDEN = json.load(open(os.path.join(os.path.dirname(__file__), "golden", "r57_registry_candidate_golden.json")))
def g(name): return bytes.fromhex(GOLDEN[name]["hex"])
def gx(name, field): return bytes.fromhex(GOLDEN[name][field])
def H(label): return hashlib.sha256(label.encode()).digest()

SC1 = Scope(b"XAUUSD", b"H4", b"ERA_1"); SC2 = Scope(b"XAUUSD", b"D1", b"ERA_1")
B41 = Basis(b"J1", 1, 41, H("h41")); B50 = Basis(b"J1", 1, 50, H("h50")); B2 = Basis(b"J2", 1, 7, H("j2h7"))
FEATURE_ID = bytes(range(16))
SEARCHPOL = PolicyRef(b"SEARCHPOL", b"v1", H("searchpol")); VISPOL = PolicyRef(b"VISPOL", b"v1", H("vispol")); DERPOL = PolicyRef(b"DERPOL", b"v1", H("derpol"))
def vec(*b): return BasisVector(tuple(b))
def slot(*b): return BasisSlot(vec(*b)) if b else BasisSlot(None)
SH1 = ScopeHeads(((SC1, b"J1"),)); SH2 = ScopeHeads(((SC2, b"J2"), (SC1, b"J1")))   # raw-key order: D1 < H4

ENTRY = O.EntryPreimage(FEATURE_ID, b"v1", b"XAUUSD", b"H4", b"subject-1", H("manifest"), H("graph"), H("program"))
BINDING = O.OperationBinding(b"ACCEPT_NEW", b"OP-1", b"REQ-1", b"ORD-1", b"BLD-1", b"CLM-1", 3, 4, 5, b"subject-1", b"XAUUSD/H4/mom3", H("package"))
REQ_KW = dict(lookup_era_scope=2, required_scopes=(SC1,), search_policy=SEARCHPOL)
import dataclasses as _dc
CQ = O.ContentRequest(2, (FEATURE_ID, b"v1", None), **REQ_KW)
Q_ABSENT = _dc.replace(CQ, required_scopes=(SC2, SC1))              # the independently written golden queries (tools/r57_registry_golden.py): ABSENT searches (D1, H4)
Q_STALE = _dc.replace(CQ, min_basis=BasisVector((B50,)))            # STALE: min_basis = the body's required_basis
VIS_FULL = O.Visibility(1, VISPOL); VIS_RESTRICTED = O.Visibility(2, VISPOL, (SC1,)); VIS_NONE = O.Visibility(0, VISPOL)
FOUND = O.Found(b"ENTRY-REF-1", b"ACTIVE_NAME", (), SH1)
FOUND_CHAIN = O.Found(b"ENTRY-REF-1", b"ACTIVE_NAME", ((b"ENTRY-REF-1", b"ACTIVE_NAME"), (b"ENTRY-REF-2", b"RETIRED")), SH1)
NEAR = O.NearMatch(((b"ENTRY-REF-3", b"ACTIVE_NAME", (b"PRICE_BASIS",)),))
ABSENT = O.AbsentComplete(2, (SC2, SC1), SH2, 1)
INCOMP = O.Incomplete((b"ALL_ERAS_COVERAGE_INCOMPLETE", b"TOO_MANY_JOURNALS"))
CONFL = O.Conflict(b"TWO_SURVIVORS", ((b"ENTRY-REF-1", b"ACTIVE_NAME"), (b"ENTRY-REF-2", b"ACTIVE_NAME")))
STALE = O.Stale(vec(B50)); UNAUTH = O.Unauthorized(); UNAVAIL = O.Unavailable(1)
RESULT_CASES = {"found": (FOUND, slot(B41)), "found_with_chain": (FOUND_CHAIN, slot(B41)), "near_match": (NEAR, slot(B41)), "absent_complete": (ABSENT, slot(B41, B2)),
                "incomplete": (INCOMP, slot(B41)), "conflict": (CONFL, slot(B41)), "stale": (STALE, slot(B41)), "unauthorized": (UNAUTH, slot()), "unavailable": (UNAVAIL, slot())}
DELIVERY_PROOF = Proof(b"DELIVERY", b"responder-1", b"delivery-statement"); ORIGIN_PROOF = Proof(b"ORIGIN", b"origin-signer-1", b"origin-statement")
READER = H("reader"); CHAL = b"C" * 16

def build_chain(variant, slot_, vis=VIS_FULL, derived=None, query=None, binding=None, request_id=b"R7", challenge=None, read_class=1):
    """Public-codec build of a complete current (mode 1) chain."""
    binding = binding or BINDING; challenge = challenge or CHAL; query = query or CQ; rb = O.encode_result(variant, slot_); crd = query.digest; vd = vis.digest; rd = O.result_digest(crd, vd, rb)
    env = O.Envelope(rd, request_id, challenge, READER, vis.encode(), 1, read_class, slot_).encode()
    pkg = O.Package(env, DELIVERY_PROOF).encode(); sdd = O.delivery_digest(env); obd = binding.digest
    comp = O.Companion(obd, rd, sdd, read_class, vd, variant, slot_, derived).encode()
    evo = O.EvidenceObject(obd, query.encode(), crd, vis.encode(), rb, rd, pkg, sdd, O.origin_attest(obd, sdd), ORIGIN_PROOF, comp, hashlib.sha256(comp).digest())
    return dict(rb=rb, rd=rd, env=env, pkg=pkg, sdd=sdd, obd=obd, comp=comp, evo=evo, vis=vis.encode(), slot=slot_, query=query, binding=binding)
FOUND_DERIVED = O.Derived(1, 2, DERPOL)

def opev(chain, **over):
    f = dict(operation_binding_digest=chain["obd"], entry_binding_hash=ENTRY.binding_hash, package_hash=H("package"), report_hash=H("report"), certification_hash=H("cert"),
             verification_hash=H("verif"), materialization_hash=H("material"), s2_result_digest=chain["rd"], s2_delivery_digest=chain["sdd"], lookup_binding_digest=H("lookup"), pins_digest=H("pins"))
    f.update(over); return O.OperationEvidence(**f)

def build_replay(chain, request_id=b"R9", challenge=b"D" * 16, reader=None):
    env = O.Envelope(chain["rd"], request_id, challenge, reader or H("reader2"), chain["vis"], 2, 3, chain["slot"], chain["obd"], b"R7", chain["rd"], chain["sdd"]).encode()
    return env, O.Package(env, Proof(b"DELIVERY", b"responder-1", b"replay-delivery-statement"), ORIGIN_PROOF).encode()

# the four POSITIVE chains, each with the query a consumer would actually hold (names match tools/r57_registry_golden.py)
CHAIN_CASES = {"found": (FOUND, lambda: slot(B41), VIS_FULL, FOUND_DERIVED, CQ), "absent": (ABSENT, lambda: slot(B41, B2), VIS_FULL, None, Q_ABSENT),
               "stale": (STALE, lambda: slot(B41), VIS_FULL, None, Q_STALE), "unauthorized": (UNAUTH, lambda: slot(), VIS_NONE, None, CQ)}
def case_chain(name):
    v, sl, vis, der, q = CHAIN_CASES[name]; return build_chain(v, sl(), vis, der, q)
def fixture(variant=FOUND, slot_=None, vis=VIS_FULL, derived=FOUND_DERIVED, query=None):
    """The query is carried into the chain (the stored canonical bytes and the result digest both use it)."""
    return build_chain(variant, slot_ or slot(B41), vis, derived if variant.TAG == 1 else None, query)
def b_inputs(c, **over):
    oe = opev(c)
    kw = dict(binding_bytes=BINDING.encode(), expected_operation_binding_digest=BINDING.digest, s2_evidence_bytes=c["evo"].encode(), operation_evidence_bytes=oe.encode(), frozen_pointer_value=oe.evidence_digest, originating_evidence=b"ORIGINATING-EVIDENCE-PRESENT"); kw.update(over); return kw
def a_inputs(c, **over):
    kw = dict(own_query=c["query"], own_request_id=b"R7", own_challenge=CHAL, own_reader_digest=READER, package_bytes=c["pkg"], visibility_bytes=c["vis"], result_bytes=c["rb"]); kw.update(over); return kw
def c_inputs(c, **over):
    env2, pkg2 = build_replay(c); kw = dict(b_inputs(c)); kw.pop("expected_operation_binding_digest")
    kw.update(supplied_crd=c["query"].digest, replay_request_id=b"R9", replay_challenge=b"D" * 16, replay_reader_digest=H("reader2"), replay_package_bytes=pkg2, visibility_bytes=c["vis"], result_bytes=c["rb"],
              read_authorized=True)                                                                  # an explicit SYNTHETIC DIAGNOSTIC boolean: never authentication
    kw.update(over); return kw
