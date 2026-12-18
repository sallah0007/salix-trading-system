"""R70 candidate-only composition path (SYNTHETICALLY_INTEGRATED): existing EventContextStore / Gateway H1-H2 checks / News Hub resolver / Registry snapshot / Composer evaluator driven by candidate-coded objects.
CODER_AUTHORED_EXECUTION. All producers, codes, vocabularies and ceilings are SYNTHETIC FIXTURES; the H2 producer below is NOT the missing governed producer."""
import copy, os, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import r70_fixtures as X
from stage_a.errors import Refusal, IntegrityFailure, UnknownCommit
from stage_a.candidate_s3a import codec as C, specs as S, scalar as Z, adapter as A, profile as P
from stage_a.schema import encoding as E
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
    assert d.governed is False and "OPERATIONALLY_UNQUALIFIED" in d.labels and d.used_event_ids == ("ev1-1",) and d.used_event_hashes == (ev()["EVENT_RECORD_HASH"],)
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
    assert pl.resolver("REQUIRED", i1, [ie], 100, None, "SNAPSHOT_FENCE")["used_event_refs"] == [ev()["EVENT_RECORD_HASH"]]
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

# ---- R71 ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
def rev2(e1, **kw):
    r = X.event(eid=e1["EVENT_RECORD_ID"], seq=2, payload=0x56); r.update({"REVISION_AVAILABLE_AT": 150, "PUBLICLY_AVAILABLE_AT": 150, "SALIX_RECEIVED_AT": 151, "AVAILABLE_ASOF": 151, "ACTUAL_PUBLICLY_AVAILABLE_AT": 150, "ACTUAL_SALIX_RECEIVED_AT": 151,
                                                "ACTUAL_AVAILABLE_ASOF": 151, "SUPERSEDES_REF": A.opaque_of_hash(e1["EVENT_RECORD_HASH"])}); r.update(kw); return C.seal(S.EVENT, r, CTX)
def test_h2_binds_the_EXACT_selected_stored_record_across_a_revision_history_and_a_cold_restart():
    """M3: revisions share EVENT_RECORD_ID; the H2 reference is the selected record's EVENT_RECORD_HASH, so it resolves to that immutable record and never to a later revision of the same logical event."""
    with tempfile.TemporaryDirectory() as td:
        pl = plane(FileObjectStore(td)); e1 = ev(); e2 = rev2(e1); i1 = pl.put_event(e1); i2 = pl.put_event(e2); idd = pl.put_daily(dy())
        assert e1["EVENT_RECORD_ID"] == e2["EVENT_RECORD_ID"] and e1["EVENT_RECORD_HASH"] != e2["EVENT_RECORD_HASH"]
        cold = plane(FileObjectStore(td))                                                                              # new plane, new store handle: no shared state
        def go(pl_, ident, asof): return pl_.bind_h2(X.h1() | {"ELIGIBILITY_AS_OF_T": asof}, requirement="REQUIRED", daily_ident=idd, event_idents=[ident], window_start=1000, window_end=2000, producer=producer)
        d1 = go(cold, i1, 100)                                                                                          # cutoff before rev2 is available: rev1
        assert d1.used_event_hashes == (e1["EVENT_RECORD_HASH"],) and d1.used_event_ids == ("ev1-1",) and d1.h2_record["EVENT_RECORD_REFS"] == [A.opaque_of_hash(e1["EVENT_RECORD_HASH"])]
        d2 = go(cold, i2, 200)                                                                                          # cutoff after: rev2, a DIFFERENT exact record under the SAME logical id
        assert d2.used_event_hashes == (e2["EVENT_RECORD_HASH"],) and d2.used_event_ids == ("ev1-1",) and d2.h2_digest != d1.h2_digest
        for d, e in ((d1, e1), (d2, e2)):
            for h, lid in zip(d.used_event_hashes, d.used_event_ids):
                got = cold.store.get("EVENT:" + h); assert got == C.decode(S.EVENT, C.encode(S.EVENT, e, CTX), CTX) and got["EVENT_RECORD_ID"] == lid          # every bound ref resolves to the selected stored record
        assert cold.resolver("REQUIRED", idd, [i1, i2], 200, None, "SNAPSHOT_FENCE")["verdict"] == "MULTIPLE_CANDIDATES"       # existing resolver, unchanged: two revisions supplied together are not silently reduced by logical id
        assert go(cold, i1, 200).used_event_hashes == (e1["EVENT_RECORD_HASH"],)      # the supplied identity is honoured as given: a later revision of the same logical id is NOT substituted
    assert code(lambda: C.encode(S.H2, X.h2() | {"EVENT_RECORD_REFS": [X.opaque("6576312d31")]}, CTX)) == "CAND_H2_EVENT_REF_NOT_A_RECORD_HASH"            # a logical id is no longer an acceptable reference form
def test_generic_object_persistence_one_frozen_basis_readback_retry_restart_and_kind_profile_enforcement():
    OBJ = [(S.OBSERVATION, X.observation()), (S.FINAL_IDENTITY, X.final_identity()), (S.SNAPSHOT, X.snapshot()), (S.H1, X.h1()), (S.H2, X.h2())]
    pl = plane()
    for o, r in OBJ:
        c = C.canonical(o, r, CTX); d = pl.put_object(o, r)
        assert d == c.digest and pl.put_object(o, r) == d and pl.get_object(o, d) == c.record
        k = "cand-s3a/%s/%s" % (o.kind, d); assert pl.raw.get(k)[0] == A._envelope(3, c.bytes) == E.byte_string(P.PROFILE_ID.encode()) + b"\x03" + c.bytes      # exactly the validated bytes
    assert pl.get_object(S.H1, "0" * 64) is None and code(pl.get_object, S.H1, "xyz") == "CAND_DIGEST_SHAPE" and code(pl.get_object, S.H1, "A" * 64) == "CAND_DIGEST_SHAPE"
    assert code(pl.put_object, S.EVENT, ev()) == "CAND_USE_THE_FACT_PATH" and code(pl.put_object, S.DAILY, dy()) == "CAND_USE_THE_FACT_PATH"
    class D(dict): pass
    assert code(pl.put_object, S.OBSERVATION, D(X.observation())) == "CAND_NOT_PLAIN_DATA"
    r = X.observation(); d = pl.put_object(S.OBSERVATION, r); r["instrument"] = "CHANGED"; assert pl.get_object(S.OBSERVATION, d)["instrument"] == "XAUUSD"      # later mutation of the caller's record cannot reach the stored object
    # uncertain commit: dropped write, lost ack; exact retry is idempotent and the object is then readable
    for flag in ("drop_next_write", "lose_ack_on_next_write"):
        raw = InMemoryObjectStore(); p = plane(raw); setattr(raw, flag, True); snap = X.snapshot() | {"tracker_snapshot_id": "retry-" + flag}
        try: p.put_object(S.SNAPSHOT, snap); assert False, "an uncertain commit must propagate"
        except UnknownCommit: pass
        dg = C.digest(S.SNAPSHOT, snap, CTX); landed = raw.get("cand-s3a/TRACKER_SNAPSHOT_MANIFEST/" + dg) is not None
        assert landed == (flag == "lose_ack_on_next_write")
        assert p.put_object(S.SNAPSHOT, snap) == dg and p.get_object(S.SNAPSHOT, dg)["tracker_snapshot_id"] == "retry-" + flag and len(raw.list_prefix("cand-s3a/")) == 1
    with tempfile.TemporaryDirectory() as td:                                                                         # restart over a directory
        a = plane(FileObjectStore(td)); dg = a.put_object(S.H1, X.h1()); b = plane(FileObjectStore(td)); assert b.get_object(S.H1, dg) == C.canonical(S.H1, X.h1(), CTX).record and b.put_object(S.H1, X.h1()) == dg
    # kind and profile enforcement on read
    k = "cand-s3a/%s/%s" % (S.OBSERVATION.kind, d); body = pl.raw.get(k)[0][len(A._envelope(3, b"")):]
    for env, want in ((A._envelope(1, body), "CAND_ENVELOPE_KIND_MISMATCH"), (A._envelope(2, body), "CAND_ENVELOPE_KIND_MISMATCH"), (E.byte_string(P.PRIOR_PROFILE_IDS[0].encode()) + b"\x03" + body, "CAND_ENVELOPE_PROFILE_MISMATCH"),
                      (b"\x00\x00\x00\x00\x03" + body, "CAND_ENVELOPE_PROFILE_MISMATCH"), (A._envelope(3, body)[:-1], "CAND_TRUNCATED")):
        px = plane(); px.raw.put_if_absent(k, env); assert code(px.get_object, S.OBSERVATION, d) == want, want
    pe = plane(); e = ev(); ie = pe.put_event(e); fk = [x for x in pe.raw.list_prefix("event-context/fact/")][0]; fb, fe = pe.raw.get(fk)
    body_ev = fb[len(A._envelope(1, b"")):]; pe.raw.put_if_match(fk, A._envelope(3, body_ev), fe); assert code(pe.store.get, ie) == "CAND_ENVELOPE_KIND_UNKNOWN"      # a generic-object envelope is not a fact
    pe.raw.put_if_match(fk, A._envelope(2, body_ev), pe.raw.get(fk)[1]); assert code(pe.store.get, ie) is not None                                                # a DAILY-kind envelope over EVENT bytes does not decode
    # same key, different bytes: integrity failure; a write that does not read back is an integrity failure
    px = plane(); dg = C.digest(S.OBSERVATION, X.observation(), CTX); px.raw.put_if_absent("cand-s3a/OBSERVATION/" + dg, A._envelope(3, b"other")); assert code(px.put_object, S.OBSERVATION, X.observation()) == "INTEGRITY_FAILURE"
    class Lossy(InMemoryObjectStore):
        def get(self, key): return None if key.startswith("cand-s3a/") else super().get(key)
    class Swap(InMemoryObjectStore):
        def get(self, key):
            v = super().get(key); return v if v is None or not key.startswith("cand-s3a/") else (v[0][:-1] + bytes([v[0][-1] ^ 1]), v[1])
    for cls in (Lossy, Swap): assert code(plane(cls()).put_object, S.OBSERVATION, X.observation()) == "INTEGRITY_FAILURE", cls
def test_snapshot_key_uniqueness_agrees_across_table_codec_and_the_existing_registry_adapter():
    ok = X.snapshot(); assert A.registry_snapshot(C.canonical(S.SNAPSHOT, ok, CTX).record).timeframe_watermarks == (("H4", 70), ("M5", 80))
    dupk = ok | {"timeframe_watermarks": [{"timeframe": "M5", "watermark": 80}, {"timeframe": "M5", "watermark": 70}]}
    assert code(C.canonical, S.SNAPSHOT, dupk, CTX) == "CAND_LIST_DUPLICATE_KEY"                                         # the candidate codec refuses
    from stage_a.tracker.registry_semantics import TrackerSnapshotManifest
    d = dict(ok); d["external_enrichment_ids"] = tuple(ok["external_enrichment_ids"]); d["timeframe_watermarks"] = (("M5", 80), ("M5", 70))
    assert code(lambda: TrackerSnapshotManifest(**d).validate()) == "SNAPSHOT_TIMEFRAME_WATERMARKS_REQUIRED"             # the EXISTING Registry class refuses the same input: both layers agree on key cardinality
    assert code(C.canonical, S.SNAPSHOT, ok | {"instrument_id": "bad id"}, CTX) == "CAND_BAD_TOKEN"
def test_scalar_entry_points_use_one_detached_basis():
    class D(dict): pass
    assert code(Z.encode_program, D({"inputs": [], "nodes": [], "output": "o", "fit_refs": []})) == "CAND_NOT_PLAIN_DATA"
    p = {"inputs": ["x"], "nodes": [{"id": "n1", "op": "input", "name": "x"}, {"id": "n2", "op": "neg", "args": ["n1"]}], "output": "n2", "fit_refs": []}
    b = Z.encode_program(p); prog, dg = Z.program_digest_of_bytes(b); assert dg == Z.program_digest(p) and prog == Z.decode_program(b)
    p["nodes"][0]["name"] = "CHANGED"; assert Z.encode_program({"inputs": ["x"], "nodes": [{"id": "n1", "op": "input", "name": "x"}, {"id": "n2", "op": "neg", "args": ["n1"]}], "output": "n2", "fit_refs": []}) == b
    meta = dict(META); m = Z.to_manifest(prog, meta); meta["feature_id"] = "changed"; assert m.data["feature_id"] == "f1"
    assert code(Z.program_digest_of_bytes, b + b"\x00") == "CAND_TRAILING_BYTES" and code(Z.program_digest_of_bytes, bytearray(b)) == "CAND_INPUT_NOT_BYTES"
    r = run(); assert r["program_digest"] == hashlib_sha(PB)
def hashlib_sha(pb):
    import hashlib; return hashlib.sha256(E.byte_string(Z.DOMAIN) + pb).hexdigest()

# ---- R72: producer handoff ownership (ordinary contract/conformance checks) ----------------------------------------------------------------------------------------------------
def test_producer_gets_an_independent_view_and_cannot_change_resolver_owned_fields_or_selected_identities():
    pl = plane(); ie = pl.put_event(ev()); idd = pl.put_daily(dy()); h1 = X.h1(); h1_before = copy.deepcopy(h1); idents = [ie]
    base = bind(pl, [ie], idd, producer=producer)
    seen = {}
    def meddling(g):
        seen["in"] = copy.deepcopy(g)
        g["COVERAGE_BASIS"]["SOURCE_SET"].append("zzz"); g["COVERAGE_BASIS"]["EVENT_CLASSES"].clear(); g["EVENT_RECORD_REFS"].clear(); g["EVENT_RECORD_REFS"].append("00" * 32)
        g["COVERAGE_STATE"] = "PARTIAL"; g["REQUESTED_WINDOW_END"] = 1; g["CONSUMER_BINDING_ID"] = "x"; g["AVAILABLE_ASOF"] = 1
        out = {"CONTEXT_PACKAGE_ID": "ctxpkg-1", "CONTEXT_PACKAGE_HASH": X.hx(32, 0x33), "CONTEXT_OMISSIONS_REASON_CODES": []}
        seen["out"] = out; return out
    d = pl.bind_h2(h1, requirement="REQUIRED", daily_ident=idd, event_idents=idents, window_start=1000, window_end=2000, producer=meddling)
    assert d.h2_digest == base.h2_digest == C.digest(S.H2, X.h2(), CTX) and d.h2_bytes == base.h2_bytes                 # the producer's scribbling on ITS view changed nothing the delivery owns
    assert d.used_event_hashes == (ev()["EVENT_RECORD_HASH"],) and d.h2_record["COVERAGE_STATE"] == "COMPLETE" and h1 == h1_before and idents == [ie]
    assert seen["in"]["EVENT_RECORD_REFS"] == [ev()["EVENT_RECORD_HASH"]] and "SOURCE_SET" in seen["in"]["COVERAGE_BASIS"]          # the producer was given the full resolver-established binding
    seen["out"]["CONTEXT_PACKAGE_ID"] = "changed-after-return"; seen["out"]["CONTEXT_OMISSIONS_REASON_CODES"].append({"enum": "SYN_REASON_A"})      # nor can it reach the result it already returned
    assert d.h2_record["CONTEXT_PACKAGE_ID"] == "ctxpkg-1" and d.h2_record["CONTEXT_OMISSIONS_REASON_CODES"] == [] and C.canonical(S.H2, d.h2_record, CTX).bytes == d.h2_bytes
    d.h2_record["COVERAGE_BASIS"]["SOURCE_SET"].append("later"); assert pl.bind_h2(h1, requirement="REQUIRED", daily_ident=idd, event_idents=idents, window_start=1000, window_end=2000, producer=producer).h2_bytes == d.h2_bytes
    stored_daily = pl.store.get(idd); assert stored_daily["COVERAGE_BASIS"]["SOURCE_SET"] == ["src-a", "src-b"]                                 # the stored fact is untouched by all of the above
def test_producer_result_is_restricted_to_its_three_fields_and_validated_once():
    pl = plane(); ie = pl.put_event(ev()); idd = pl.put_daily(dy())
    ok = {"CONTEXT_PACKAGE_ID": "ctxpkg-1", "CONTEXT_PACKAGE_HASH": X.hx(32, 0x33), "CONTEXT_OMISSIONS_REASON_CODES": [{"ref": X.rref("REASON_REF", "03")}, {"enum": "SYN_REASON_B"}]}
    d = bind(pl, [ie], idd, producer=lambda g: copy.deepcopy(ok)); assert d.h2_record["CONTEXT_OMISSIONS_REASON_CODES"] == ok["CONTEXT_OMISSIONS_REASON_CODES"]      # ordered, both forms
    class D(dict): pass
    class S2(str): pass
    for bad in (ok | {"EVENT_RECORD_REFS": []}, ok | {"COVERAGE_STATE": "PARTIAL"}, {k: v for k, v in ok.items() if k != "CONTEXT_PACKAGE_ID"}, D(ok), ok | {"CONTEXT_PACKAGE_ID": S2("x")}, [ok], None):
        assert code(bind, pl, [ie], idd, producer=lambda g, b=bad: b) == "CAND_H2_PRODUCER_RESULT_INVALID", bad
    assert code(bind, pl, [ie], idd, producer=lambda g: ok | {"CONTEXT_PACKAGE_ID": 5}) == "CAND_NOT_EXACT_STR"
    assert code(bind, pl, [ie], idd, producer=lambda g: ok | {"CONTEXT_PACKAGE_HASH": "00"}) == "CAND_BAD_HEX"                                  # malformed values still refuse at the codec
def test_multi_record_selection_keeps_exact_identities_through_delivery_and_cold_restart():
    with tempfile.TemporaryDirectory() as td:
        pl = plane(FileObjectStore(td)); e1 = ev(); e2 = ev(eid="ev2-1"); e3 = rev2(ev(eid="ev3-1")); r1 = ev(eid="ev3-1")
        ids = [pl.put_event(x) for x in (e1, e2, r1)]; i3 = pl.put_event(e3); idd = pl.put_daily(dy())
        cold = plane(FileObjectStore(td))
        d = cold.bind_h2(X.h1() | {"ELIGIBILITY_AS_OF_T": 200}, requirement="REQUIRED", daily_ident=idd, event_idents=[ids[0], ids[1], i3], window_start=1000, window_end=2000, producer=producer)
        want = sorted([e1["EVENT_RECORD_HASH"], e2["EVENT_RECORD_HASH"], e3["EVENT_RECORD_HASH"]])
        assert list(d.used_event_hashes) == want and [x["candidate_opaque_hex"] for x in d.h2_record["EVENT_RECORD_REFS"]] == want and len(set(d.used_event_ids)) == 3     # the revised event binds REVISION 2's hash, not rev 1 (same logical id)
        assert r1["EVENT_RECORD_HASH"] not in want and C.decode(S.H2, d.h2_bytes, CTX) == d.h2_record
        for h in want: assert cold.store.get("EVENT:" + h)["EVENT_RECORD_HASH"] == h
        again = plane(FileObjectStore(td)).bind_h2(X.h1() | {"ELIGIBILITY_AS_OF_T": 200}, requirement="REQUIRED", daily_ident=idd, event_idents=[i3, ids[1], ids[0]], window_start=1000, window_end=2000, producer=producer)
        assert again.h2_bytes == d.h2_bytes                                                                                  # caller-supplied identity order does not change the bound H2
def test_resolver_port_inconsistencies_are_refused_by_the_retained_snapshot_comparison():
    class Faulty(A.CandidatePlane):
        mode = None
        def resolver(self, *a):
            r = super().resolver(*a)
            if self.mode == "refs-differ-from-events": r["used_event_refs"] = [e2h]
            if self.mode == "daily-differs": r["daily_context"] = dict(r["daily_context"], COVERAGE_STATE="PARTIAL")
            return r
    raw = InMemoryObjectStore(); pl = Faulty(raw, CTX); e1 = ev(); e2 = rev2(e1); e2h = e2["EVENT_RECORD_HASH"]; i1 = pl.put_event(e1); pl.put_event(e2); idd = pl.put_daily(dy())
    assert bind(pl, [i1], idd, producer=producer).used_event_hashes == (e1["EVENT_RECORD_HASH"],)
    pl.mode = "refs-differ-from-events"; assert code(bind, pl, [i1], idd, producer=producer) == "CAND_H2_SELECTED_SET_DIFFERS_FROM_RESOLVER"
    pl.mode = "daily-differs"; assert code(bind, pl, [i1], idd, producer=producer) == "H2_DISAGREES_WITH_H1_CONTEXT"          # the EXISTING binder's agreement check refuses a resolver state that contradicts H1 first
def test_store_facts_are_detached_from_caller_records_and_returned_records():
    pl = plane(); e = ev(); ie = pl.put_event(e); dd = dy(); idd = pl.put_daily(dd)
    e["EVENT_CLASS"] = "mutated"; e["REVISION_CORRECTION_LINEAGE"].append(X.opaque("01")); dd["COVERAGE_BASIS"]["SOURCE_SET"].append("mutated")
    got = pl.store.get(ie); got["EVENT_CLASS"] = "also-mutated"; r = pl.resolver("REQUIRED", idd, [ie], 100, None, "SNAPSHOT_FENCE"); r["daily_context"]["COVERAGE_BASIS"]["SOURCE_SET"].append("zz"); r["events"][0]["EVENT_CLASS"] = "zz"
    assert pl.store.get(ie)["EVENT_CLASS"] == "cls-1" and pl.store.get(ie)["REVISION_CORRECTION_LINEAGE"] == [] and pl.store.get(idd)["COVERAGE_BASIS"]["SOURCE_SET"] == ["src-a", "src-b"]
    assert pl.resolver("REQUIRED", idd, [ie], 100, None, "SNAPSHOT_FENCE")["daily_context"]["COVERAGE_BASIS"] == C.canonical(S.DAILY, dy(), CTX).record["COVERAGE_BASIS"]
