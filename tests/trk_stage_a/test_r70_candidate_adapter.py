"""R70 candidate-only composition path (SYNTHETICALLY_INTEGRATED): existing EventContextStore / Gateway H1-H2 checks / News Hub resolver / Registry snapshot / Composer evaluator driven by candidate-coded objects.
CODER_AUTHORED_EXECUTION. All producers, codes, vocabularies and ceilings are SYNTHETIC FIXTURES; the H2 producer below is NOT the missing governed producer."""
import copy, os, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import r70_fixtures as X
from stage_a.errors import Refusal, IntegrityFailure, UnknownCommit
from stage_a.candidate_s3a import codec as C, specs as S, scalar as Z, adapter as A, profile as P
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.file_object_store import FileObjectStore
from stage_a.gateway import v038 as V
from stage_a.composer.expression import ceilings as DC
CTX = X.ctx()
def code(f, *a, **k):
    try: f(*a, **k)
    except (Refusal, IntegrityFailure) as e: return getattr(e, "code", type(e).__name__)
    return None
def ev(**kw):
    a = kw.pop("actual", True); eid = kw.pop("eid", "ev1-1"); return C.seal(S.EVENT, X.event(eid=eid, actual=a) | kw, CTX)
def dy(**kw):
    return C.seal(S.DAILY, X.daily(**kw), CTX)
def plane(raw=None): return A.CandidatePlane(raw or InMemoryObjectStore(), CTX)
def producer(g): return {"CONTEXT_PACKAGE_ID": "ctxpkg-1", "CONTEXT_PACKAGE_HASH": X.hx(32, 0x33), "CONTEXT_OMISSIONS_REASON_CODES": []}      # SYNTHETIC producer
def bind(pl, ie, idd, h1=None, **kw):
    return pl.bind_h2(h1 or X.h1(), requirement="REQUIRED", daily_ident=idd, event_idents=ie, window_start=1000, window_end=2000, **kw)

def test_end_to_end_synthetic_delivery_and_h1_h2_agreement():
    pl = plane(); ie = pl.put_event(ev()); idd = pl.put_daily(dy())
    d = bind(pl, [ie], idd, producer=producer)
    assert d.governed is False and "OPERATIONALLY_UNQUALIFIED" in d.labels and d.used_event_ids == ("ev1-1",)
    assert d.h2_digest == C.digest(S.H2, X.h2(), CTX)                                    # the bound H2 equals the independently written fixture H2
    h1 = C.decode(S.H1, C.encode(S.H1, X.h1(), CTX), CTX)
    V.check_h1_h2_agree(h1, d.h2_record)
    for k, v in (("CONSUMER_BINDING_ID", "other"), ("AVAILABLE_ASOF", 99), ("COVERAGE_STATE", "PARTIAL")):
        assert code(V.check_h1_h2_agree, h1, dict(d.h2_record, **{k: v})) is not None, k
    assert code(V.check_h1_h2_agree, h1, dict(d.h2_record, COVERAGE_BASIS=dict(d.h2_record["COVERAGE_BASIS"], VINTAGE_BASIS="other"))) == "H2_DISAGREES_WITH_H1_CONTEXT"
    t = A.typed_h1(h1); assert t.fields["CONSUMER_BINDING_ID"] == "cbid-1"                 # existing immutable H1 record accepts the candidate record
def test_missing_producer_and_uninterpreted_prerequisites_keep_delivery_unqualified():
    pl = plane(); ie = pl.put_event(ev()); idd = pl.put_daily(dy())
    assert code(bind, pl, [ie], idd) == "CAND_H2_PRODUCER_MISSING_DELIVERY_UNQUALIFIED"
    for k, v in (("CONSUMER_STAGE", "SYN_STAGE_1"), ("STAGE_ADVANCE_EVENT_REF", X.opaque("01")), ("RESEARCH_FAMILY_REFERENCE", X.opaque("02")), ("FAMILY_LEDGER_STATE_REF", X.opaque("03"))):
        assert code(bind, pl, [ie], idd, h1=X.h1() | {k: v}, producer=producer) == "CAND_DELIVERY_UNQUALIFIED_UNINTERPRETED_PREREQUISITE", k
    assert code(pl.bind_h2, X.h1(), requirement="REQUIRED", daily_ident=idd, event_idents=[ie], window_start=900, window_end=2000, producer=producer) == "CAND_H2_WINDOW_OUTSIDE_DAILY_COVERAGE"
    assert code(bind, pl, [ie], idd, producer=lambda g: {"CONTEXT_PACKAGE_ID": "x"}) == "CAND_H2_PRODUCER_RESULT_INVALID"
    assert code(bind, pl, ["EVENT:" + "0" * 64], idd, producer=producer) == "CONTEXT_NAMED_FACT_ABSENT"
    assert code(bind, pl, [ie], "DAILY:" + "0" * 64, producer=producer) == "CONTEXT_NAMED_FACT_ABSENT"
    assert code(bind, pl, [idd], idd, producer=producer) == "CONTEXT_FACT_NOT_AN_EVENT_RECORD"
def test_l0_l1_pass_while_l2_lineage_refuses_and_lineage_cases():
    pl = plane(); e1 = ev(); i1 = pl.put_event(e1)
    e2 = ev(REVISION_SEQ=2, REVISION_ID="rev-2", SUPERSEDES_REF=A.opaque_of_hash(e1["EVENT_RECORD_HASH"]), FACTUAL_PAYLOAD_HASH=X.hx(32, 0x56))
    C.decode(S.EVENT, C.encode(S.EVENT, e2, CTX), CTX)                                    # single-record layers accept it
    assert pl.put_event(e2) == "EVENT:" + e2["EVENT_RECORD_HASH"] and code(pl.put_event, e2) is None            # idempotent retry
    orphan = ev(REVISION_SEQ=3, REVISION_ID="rev-3", SUPERSEDES_REF=A.opaque_of_hash(X.hx(32, 0x77)))
    assert code(C.encode, S.EVENT, orphan, CTX) is None and code(pl.put_event, orphan) == "EVENT_LINEAGE_PREDECESSOR_ABSENT"
    other = ev(eid="ev2-1", SUPERSEDES_REF=A.opaque_of_hash(e1["EVENT_RECORD_HASH"]), REVISION_SEQ=2)
    assert code(pl.put_event, other) == "EVENT_LINEAGE_PREDECESSOR_OTHER_EVENT"
    flat = ev(REVISION_SEQ=1, REVISION_ID="rev-x", SUPERSEDES_REF=A.opaque_of_hash(e2["EVENT_RECORD_HASH"]), FACTUAL_PAYLOAD_HASH=X.hx(32, 0x58))
    assert code(pl.put_event, flat) == "EVENT_LINEAGE_SEQUENCE_NOT_INCREASING"
    undeclared = ev(REVISION_SEQ=5, REVISION_ID="rev-5", FACTUAL_PAYLOAD_HASH=X.hx(32, 0x59))
    assert code(pl.put_event, undeclared) == "EVENT_LINEAGE_UNDECLARED_PREDECESSOR"
    assert code(pl.put_event, ev(SUPERSEDES_REF=X.opaque("aabb"))) in ("EVENT_LINEAGE_REF_NOT_A_RECORD_HASH",)
def _daily_pair(prior_kw=None, **kw):
    pl = plane(); prior = dy(did="day-prior", issued=kw.pop("prior_issued", 20), **(prior_kw or {})); pid = pl.put_daily(prior)
    cur = dy(did="day-cur", SOURCE_AVAILABILITY_STATE="UNAVAILABLE", PRIOR_COVERAGE_OBJECT_REF=A.opaque_of_hash(prior["RECORD_HASH"]), **kw)
    return pl, prior, cur
def test_prior_coverage_lookup_containment_and_issue_time():
    pl, prior, cur = _daily_pair(prior_kw={"COVERAGE_BASIS": dict(X.CB, WINDOW_START=500, WINDOW_END=2500)})
    idd = pl.put_daily(cur)
    r = pl.resolver("REQUIRED", idd, [], 100, None, "SNAPSHOT_FENCE"); assert r["verdict"] == "USABLE"           # prior ISSUED_AT 20 (read from the prior OBJECT) <= the current record ISSUED_AT 30 <= cutoff 100
    pl2, prior2, cur2 = _daily_pair(prior_kw={"COVERAGE_BASIS": dict(X.CB, WINDOW_START=500, WINDOW_END=2500)}, prior_issued=300)
    i2 = pl2.put_daily(cur2); assert code(pl2.resolver, "REQUIRED", i2, [], 100, None, "SNAPSHOT_FENCE") == "UNAVAILABLE_COMPLETE_INVALID"      # prior issued AFTER the current record (existing R56 rule), time taken from the prior object
    pl3, p3, c3 = _daily_pair(prior_kw={"COVERAGE_BASIS": dict(X.CB, WINDOW_START=1500, WINDOW_END=2500)}); assert code(pl3.put_daily, c3) == "PRIOR_COVERAGE_DOES_NOT_CONTAIN_WINDOW"
    pl4, p4, c4 = _daily_pair(prior_kw={"COVERAGE_STATE": "PARTIAL"}); assert code(pl4.put_daily, c4) == "PRIOR_COVERAGE_NOT_COMPLETE"
    pl5, p5, c5 = _daily_pair(prior_kw={"COVERAGE_BASIS": dict(X.CB, VINTAGE_BASIS="other")}); assert code(pl5.put_daily, c5) == "PRIOR_COVERAGE_BASIS_DIFFERS"
    pl6, p6, c6 = _daily_pair(prior_kw={"GOVERNED_DAY": "2026-01-03"}); assert code(pl6.put_daily, c6) == "PRIOR_COVERAGE_OTHER_SCOPE_OR_DAY"
    absent = dy(did="d-abs", SOURCE_AVAILABILITY_STATE="UNAVAILABLE", PRIOR_COVERAGE_OBJECT_REF=A.opaque_of_hash(X.hx(32, 0x42))); assert code(plane().put_daily, absent) == "PRIOR_COVERAGE_OBJECT_ABSENT"
    selfref = dy(did="d-self", SOURCE_AVAILABILITY_STATE="UNAVAILABLE", PRIOR_COVERAGE_OBJECT_REF=A.opaque_of_hash(X.hx(32, 0)))
    assert code(plane().put_daily, selfref) == "PRIOR_COVERAGE_OBJECT_ABSENT"
    short = dy(did="d-short", SOURCE_AVAILABILITY_STATE="UNAVAILABLE", PRIOR_COVERAGE_OBJECT_REF=X.opaque("aa")); assert code(plane().put_daily, short) == "PRIOR_COVERAGE_REF_NOT_ANOTHER_RECORD_HASH"
    assert code(C.encode, S.DAILY, dy(did="d-none", SOURCE_AVAILABILITY_STATE="UNAVAILABLE"), CTX) == "UNAVAILABLE_COMPLETE_INVALID"          # L1 presence rule; containment/time are L2
def test_daily_correction_target_scope_and_day_and_resolver_cases():
    pl = plane(); d1 = dy(); i1 = pl.put_daily(d1)
    d2 = dy(did="day-2", issued=31, CORRECTS_DAILY_EVENT_STATE_ID="day-1", REASON_CODES=[{"enum": "SYN_REASON_A"}]); i2 = pl.put_daily(d2, corrects=i1)
    assert pl.store.corrections_of(i1) == [i2] and code(pl.put_daily, dy(did="d3", CORRECTS_DAILY_EVENT_STATE_ID="day-1"), corrects=None) == "DAILY_CORRECTS_WITHOUT_TARGET"
    assert code(pl.put_daily, dy(did="d4", CORRECTS_DAILY_EVENT_STATE_ID="day-1", GOVERNED_DAY="2026-01-09"), corrects=i1) == "DAILY_CORRECTION_OTHER_SCOPE_OR_DAY"
    assert code(pl.put_daily, dy(did="d5", CORRECTS_DAILY_EVENT_STATE_ID="zzz"), corrects=i1) == "DAILY_CORRECTION_ID_DIFFERS_FROM_TARGET"
    ie = pl.put_event(ev())
    assert pl.resolver("REQUIRED", i1, [ie], 100, None, "SNAPSHOT_FENCE")["used_event_refs"] == ["ev1-1"]
    assert code(pl.resolver, "REQUIRED", i1, [ie], 25, None, "SNAPSHOT_FENCE") == "REQUIRED_CONTEXT_FAIL_CLOSED"          # daily ISSUED_AT 30 is not before the fence 25: not joinable, never a quiet day
    pn = plane(); inone = pn.put_daily(dy(did="dn", EVENT_PRESENCE_STATE="NO_EVENT_RECORDED")); ien = pn.put_event(ev(eid="evn"))
    assert code(pn.resolver, "REQUIRED", inone, [ien], 100, None, "SNAPSHOT_FENCE") == "DAILY_PRESENCE_CONTRADICTS_EVENTS"      # existing resolver rule through the candidate plane
    assert pn.resolver("REQUIRED", inone, [], 100, None, "SNAPSHOT_FENCE")["verdict"] == "USABLE"
    assert pn.resolver("NOT_REQUESTED", None, [], 100, None, "SNAPSHOT_FENCE")["verdict"] == "USABLE"
def test_store_clean_retry_restart_and_integrity():
    raw = InMemoryObjectStore(); pl = plane(raw); e = ev()
    raw.drop_next_write = True
    try: pl.put_event(e); assert False
    except UnknownCommit: pass
    assert plane(raw).store.get("EVENT:" + e["EVENT_RECORD_HASH"]) is None
    assert pl.put_event(e) == "EVENT:" + e["EVENT_RECORD_HASH"]
    raw2 = InMemoryObjectStore(); p2 = plane(raw2); raw2.lose_ack_on_next_write = True
    try: p2.put_event(e); assert False
    except UnknownCommit: pass
    assert p2.put_event(e) == "EVENT:" + e["EVENT_RECORD_HASH"]                                                    # exact retry after a lost ack is idempotent
    with tempfile.TemporaryDirectory() as td:
        fp = plane(FileObjectStore(td)); ie = fp.put_event(e); idd = fp.put_daily(dy())
        fresh = plane(FileObjectStore(td))                                                                           # restart: a new plane over the same directory, no shared memory
        assert fresh.store.get(ie) == C.decode(S.EVENT, C.encode(S.EVENT, e, CTX), CTX) and fresh.store.get(idd)["DAILY_EVENT_STATE_ID"] == "day-1"
        assert bind(fresh, [ie], idd, producer=producer).h2_digest == C.digest(S.H2, X.h2(), CTX)
        k = [k for k in fresh.raw.list_prefix("event-context/fact/")][0]; b, et = fresh.raw.get(k)
        bad = bytearray(b); bad[-40] ^= 1; fresh.raw.put_if_match(k, bytes(bad), et)
        assert code(lambda: [fresh.store.get(i) for i in (ie, idd)]) is not None and code(plane(FileObjectStore(td)).events_by_id, "ev1-1") is not None      # a tampered stored object refuses on read
    d = A.CandidatePlane(InMemoryObjectStore(), CTX); dig = d.put_object(S.SNAPSHOT, X.snapshot()); assert d.put_object(S.SNAPSHOT, X.snapshot()) == dig and d.get_object(S.SNAPSHOT, dig)["snapshot_fence_ts"] == 100
    assert d.get_object(S.SNAPSHOT, "0" * 64) is None
    k = "cand-s3a/TRACKER_SNAPSHOT_MANIFEST/" + dig; b, et = d.raw.get(k); d.raw.put_if_match(k, b[:-1] + bytes([b[-1] ^ 1]), et); assert code(d.get_object, S.SNAPSHOT, dig) is not None
def test_existing_gateway_and_registry_objects_accept_candidate_records():
    fi = C.decode(S.FINAL_IDENTITY, C.encode(S.FINAL_IDENTITY, X.final_identity() | {"manifest_or_dataset_binding_id": "mdb-1"}, CTX), CTX)
    ident = A.final_identity(fi); assert ident.manifest_or_dataset_binding_id == "mdb-1"
    h1 = C.decode(S.H1, C.encode(S.H1, X.h1() | {"MANIFEST_OR_DATASET_BINDING_ID": "mdb-1"}, CTX), CTX)
    assert A.typed_h1(h1).correlation(ident).manifest_or_dataset_binding_id == "mdb-1"
    assert code(A.typed_h1(C.decode(S.H1, C.encode(S.H1, X.h1(), CTX), CTX)).correlation, ident) == "H1_MANIFEST_OR_DATASET_BINDING_ID_HELD"
    s = A.registry_snapshot(C.decode(S.SNAPSHOT, C.encode(S.SNAPSHOT, X.snapshot(), CTX), CTX)); assert s.snapshot_fence_ts == 100 and len(s.manifest_hash()) == 64
    from stage_a.tracker.registry_semantics import included_in_snapshot
    assert included_in_snapshot(99, 100) and not included_in_snapshot(100, 100)
# ---- scalar: candidate counting profile, certification gate, evaluation through the EXISTING evaluator ----------------------------------------------------------------------
META = {"feature_id": "f1", "feature_version": "v1", "instrument": "XAUUSD", "timeframe": "H4"}
def decl(m): 
    from stage_a.composer.expression.capability import extract_opcodes
    return {"PROGRAM_CAPABILITY_CLASS": "SCALAR_CLOSED_FORM_RATIO", "OPCODE_SET_USED": extract_opcodes(m), "RESOURCE_CEILING_REF": "ceil-syn-1", "PROGRAM_REF": "prog-syn-1"}
PB = Z.encode_program({"inputs": ["x", "y"], "nodes": [{"id": "nx", "op": "input", "name": "x"}, {"id": "ny", "op": "input", "name": "y"}, {"id": "c0", "op": "const", "value": "0000000000000000"},
      {"id": "gt1", "op": "gt", "args": ["nx", "c0"]}, {"id": "dv", "op": "div", "args": ["ny", "nx"]}, {"id": "out", "op": "select", "args": ["gt1", "dv", "c0"]}], "output": "out", "fit_refs": []})
def run(series=None, ceil=None, accept=("SCALAR_CLOSED_FORM_RATIO",), **kw):
    m = Z.to_manifest(Z.decode_program(PB), META)
    return A.run_candidate_program(PB, META, series or {"x": [0.0, 2.0, -1.0], "y": [1.0, 4.0, 3.0]}, kw.get("decl", decl(m)), "ceil-syn-1", ceil if ceil is not None else X.SYN_CEIL, accept)
def test_scalar_path_evaluates_lazily_through_the_existing_evaluator_and_counts_operators_only():
    r = run(); assert r["values"] == [0.0, 2.0, 0.0] and r["count_report"]["MAX_OPCODE_COUNT_PER_PROGRAM"] == 3 and r["count_report"]["MAX_BRANCH_COUNT"] == 1       # x=0: untaken div never evaluated
    assert r["labels"] == ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED")
    m = Z.to_manifest(Z.decode_program(PB), META)
    assert len(m.data["nodes"]) == 6                                                    # default profile counts ALL nodes, the candidate counts operators
    tight = dict(X.SYN_CEIL, MAX_OPCODE_COUNT_PER_PROGRAM=3)
    assert code(DC.check_program_within, m, DC.check_ceilings("c", tight)) == "CEILING_OPCODE_COUNT_EXCEEDED"       # DEFAULT profile unchanged: refuses (6 nodes > 3)
    assert run(ceil=tight)["values"] == [0.0, 2.0, 0.0]                                    # candidate profile accepts (3 operators <= 3)
    assert code(run, ceil=dict(X.SYN_CEIL, MAX_OPCODE_COUNT_PER_PROGRAM=2)) == "CAND_CEILING_MAX_OPCODE_COUNT_PER_PROGRAM_EXCEEDED"
    assert code(run, ceil=dict(X.SYN_CEIL, MAX_BRANCH_COUNT=0)) == "CAND_CEILING_MAX_BRANCH_COUNT_EXCEEDED"             # explicit zero is a legal bound that this program exceeds
def test_all_seven_ceilings_must_be_bound_absent_is_not_zero_and_zero_is_a_bound():
    for k in DC.CEILING_KEYS:
        c = {a: b for a, b in X.SYN_CEIL.items() if a != k}; assert code(run, ceil=c) == "RESOURCE_CEILING_VALUE_MISSING", k
    assert code(run, ceil=None) is None and code(run, ceil={}) == "RESOURCE_CEILING_VALUE_MISSING"
    assert code(run, ceil=dict(X.SYN_CEIL, MAX_VECTOR_LENGTH=-1)) == "RESOURCE_CEILING_NOT_A_NONNEGATIVE_INTEGER" and code(run, ceil=dict(X.SYN_CEIL, MAX_STATE_ELEMENTS=True)) == "RESOURCE_CEILING_NOT_A_NONNEGATIVE_INTEGER"
    assert run(ceil=dict(X.SYN_CEIL, MAX_VECTOR_LENGTH=0, MAX_MATRIX_ROWS=0, MAX_MATRIX_COLS=0, MAX_STATE_ELEMENTS=0, MAX_REDUCTION_LENGTH=0))["values"][1] == 2.0      # measured-zero constructs satisfy a zero bound
def test_class_compatibility_is_unsettled_unless_explicitly_accepted_and_declarations_are_checked():
    assert code(run, accept=None) == "CAPABILITY_CLASS_COMPATIBILITY_UNSETTLED" and code(run, accept=("BOUNDED_REDUCTION",)) == "CAPABILITY_CLASS_COMPATIBILITY_UNSETTLED"
    m = Z.to_manifest(Z.decode_program(PB), META)
    assert code(run, decl=dict(decl(m), OPCODE_SET_USED=["add"])) == "OPCODE_SET_USED_DIFFERS_FROM_PROGRAM"
    assert code(run, decl=dict(decl(m), RESOURCE_CEILING_REF="other")) == "DECLARATION_CEILING_REF_DIFFERS"
    assert code(run, decl=dict(decl(m), PROGRAM_CAPABILITY_CLASS="NOT_A_CLASS")) == "CAPABILITY_CLASS_NOT_ADMITTED_ROUTE_GENERIC_EXTENSION"
def test_scalar_semantics_signed_zero_comparison_types_and_unsupported_refusals():
    prog = lambda nodes, out, ins=("x",): Z.encode_program({"inputs": list(ins), "nodes": nodes, "output": out, "fit_refs": []})
    nz = prog([{"id": "nx", "op": "input", "name": "x"}, {"id": "o", "op": "neg", "args": ["nx"]}], "o")
    m = Z.to_manifest(Z.decode_program(nz), META)
    from stage_a.composer.expression.evaluator import evaluate
    out = evaluate(m, {"x": [0.0]})[0]; assert out == 0.0 and str(out) == "0.0"                    # -0.0 canonicalised to +0 by the existing evaluator
    cmpb = prog([{"id": "nx", "op": "input", "name": "x"}, {"id": "o", "op": "lt", "args": ["nx", "nx"]}], "o")
    assert code(Z.to_manifest, Z.decode_program(cmpb), META) == "OUTPUT_NOT_F64"                    # a BOOL is never a program output (existing typing)
    bad_arith = prog([{"id": "nx", "op": "input", "name": "x"}, {"id": "b", "op": "lt", "args": ["nx", "nx"]}, {"id": "o", "op": "add", "args": ["b", "nx"]}], "o")
    assert code(Z.to_manifest, Z.decode_program(bad_arith), META) == "TYPE_MISMATCH"
    cyc = prog([{"id": "a", "op": "neg", "args": ["b"]}, {"id": "b", "op": "neg", "args": ["a"]}], "a", ins=())
    assert code(Z.to_manifest, Z.decode_program(cyc), META) is not None
    assert Z.program_digest(Z.decode_program(nz)) == Z.program_digest(Z.decode_program(nz)) and Z.program_digest(Z.decode_program(nz)) != Z.program_digest(Z.decode_program(cmpb))
def test_candidate_default_isolation():
    import importlib, re, subprocess
    root = pathlib.Path(__file__).resolve().parents[2]
    hits = [str(p) for p in (root / "stage_a").rglob("*.py") if "candidate_s3a" not in p.parts and re.search(r"candidate_s3a", p.read_text())]
    assert hits == [], hits                                                                      # no default module imports or names the candidate package
    assert V.H2_HELD_SLASH_ITEMS == ("CONTEXT_PACKAGE_ID / HASH", "CONTEXT_OMISSIONS / REASON_CODES") and "CONTEXT_PACKAGE_ID" not in V.H2_REQUIRED
    from stage_a.gateway.context_delivery import bind_event_context
    from stage_a.schema import candidate_code_tables as T
    assert "PACKAGE_CLASS" not in T.candidate_tables().enums and "REASON_CODE" not in T.candidate_tables().enums and P.candidate_tables().admitted_source is None
    assert Z.OPCODES and DC.CEILING_KEYS == tuple(X.SYN_CEIL)
