"""R70 candidate S-3a codecs: fixed expected bytes/digests (CODER_AUTHORED_EXECUTION: the expected values were produced by the candidate code and then frozen; they are NOT independent evidence),
plus hand-derived bytes for the smallest object, optional groups, unknown codes, list order, hash/content disagreement, REF structure, detached input handling and the program codec.
Every code, vocabulary member and ceiling used here is a SYNTHETIC FIXTURE (r70_fixtures.py)."""
import copy, hashlib, struct, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import r70_fixtures as X
from stage_a.errors import Refusal
from stage_a.schema import encoding as E
from stage_a.candidate_s3a import codec as C, specs as S, scalar as Z, profile as P

CTX = X.ctx()
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
def sealed(o, r): return C.seal(o, r, CTX) if o.self_hash else r
OBJS = {"OBSERVATION": (S.OBSERVATION, X.observation), "FINAL": (S.FINAL_IDENTITY, X.final_identity), "SNAPSHOT": (S.SNAPSHOT, X.snapshot), "H1": (S.H1, X.h1), "H2": (S.H2, X.h2),
        "EVENT": (S.EVENT, X.event), "DAILY": (S.DAILY, X.daily)}
GOLDEN = {   # (record length, sha256(record bytes), candidate digest) under profile V2. R71 re-froze these ONCE (V1 -> V2: grouped presence byte, UINT8 tags, new domain, H2 refs = 32-byte hashes); CODER_AUTHORED_EXECUTION
"OBSERVATION": (97, "51fc50d2ae1d7a656a33e28bf1806cd547299bc01cd4f8a74daade3b29e0e8ce", "29e5808d074f13b6ec99cfd06fd14883b1cbb42ef72e5b3e737169e307c6e795"),
"FINAL": (26, "c6fa8b0be941c16d95279cba5049b5074b515f4aa0141b78818e1378dbae9be1", "6988f8104d6f015316f5a7e39996ef0a151c69be416fd8e08a630f22e5b86ff6"),
"SNAPSHOT": (228, "4396d9e62d3206a895c92e7b7eb4189d6d2482d7ea27b84de646a96085a727e6", "0d0a67310fe5d9e1c8e59b7ea6569faf6d9634d65a6a18603fd3bdb895de461a"),
"H1": (438, "6108dd85635bd89ffc65d5265910450547caef8e5778ceb0c50ccb97d8569af0", "587cb288ff456c4f546765b3b9c770f4b5e3bfcf11c2b6bab5ba36d48f56568b"),
"H2": (226, "412cb4ff7b1a859e85e4bd7355ec1013509bf1536fcfd90b01bce5bc5028ec20", "09618f58cf7613efcb8e896fd552969ca6d478de3ab52e202d58a65ac76d281a"),
"EVENT": (417, "2a2738e86cc6acc3c6ac0c0e12e8829b9a29ba9e34bb63e83378f888e403a850", "e0ff8ca6d85eeb3382ce98fec46e18e3ed9bffd16f44361824242a934e0c1510"),
"DAILY": (175, "0613c2343f70489bc6ba9097e33772294ae12692e47566d7dc1ad078ed40d0e3", "a2590b0ede5e2a03191fc289e6f90bc18349111d0da5b1ebd8a65ea1f8adb741")}
PROG = {"inputs": ["x", "y"], "nodes": [{"id": "nx", "op": "input", "name": "x"}, {"id": "ny", "op": "input", "name": "y"}, {"id": "c0", "op": "const", "value": "0000000000000000"},
        {"id": "gt1", "op": "gt", "args": ["nx", "c0"]}, {"id": "dv", "op": "div", "args": ["ny", "nx"]}, {"id": "out", "op": "select", "args": ["gt1", "dv", "c0"]}], "output": "out", "fit_refs": []}

def test_fixed_expected_bytes_and_digests_per_object():
    for k, (o, mk) in OBJS.items():
        r = sealed(o, mk()); b = C.encode(o, r, CTX); n, h, d = GOLDEN[k]
        assert (len(b), hashlib.sha256(b).hexdigest(), C.digest(o, r, CTX)) == (n, h, d), k
        dd = C.decode(o, b, CTX); assert C.encode(o, dd, CTX) == b and C.decode(o, C.encode(o, dd, CTX), CTX) == dd and set(dd) == {n for n, _ in o.fields}
def test_program_fixed_bytes_and_digest():
    b = Z.encode_program(PROG)
    assert (len(b), hashlib.sha256(b).hexdigest(), Z.program_digest(PROG)) == (184, "9832fcfd139b9e2fb0077cdcc978a5d0123c825f181eb6da302f68af9c6edb64", "2ed9711c5001d31b2f4406c1fe61f95e380dab6461783dd20a5f03ff512711cd")
def test_final_identity_bytes_hand_derived_without_the_codec():
    """method: UINT32 length + UTF-8 per BYTE_STRING; one presence byte 0x00 for the absent optional id; fields in table order (consumer_id, binding id, scope, window_fence_id)."""
    def bs(t): return len(t.encode()).to_bytes(4, "big") + t.encode()
    expect = bs("FW") + b"\x00" + bs("scope-1") + bs("wf-1")
    assert expect.hex() == "000000024657000000000773636f70652d310000000477662d31"
    assert C.encode(S.FINAL_IDENTITY, X.final_identity(), CTX) == expect
    assert C.digest(S.FINAL_IDENTITY, X.final_identity(), CTX) == hashlib.sha256(bs(P.PROFILE_ID + "/FINAL_RESOLUTION_IDENTITY") + expect).hexdigest()
def test_event_hash_is_last_field_and_preimage_excludes_it():
    r = sealed(S.EVENT, X.event()); b = C.encode(S.EVENT, r, CTX)
    assert b[-32:] == bytes.fromhex(r["EVENT_RECORD_HASH"])
    assert hashlib.sha256(E.byte_string(S.EVENT.domain) + b[:-32]).hexdigest() == r["EVENT_RECORD_HASH"]
def test_hash_content_disagreement_is_refused_and_packages_hashes_are_supplied_not_derived():
    b = bytearray(C.encode(S.EVENT, sealed(S.EVENT, X.event()), CTX)); b[10] ^= 1
    assert code(C.decode, S.EVENT, bytes(b), CTX) in ("CAND_SELF_HASH_DISAGREES_WITH_CONTENT", "CAND_BOUND", "CAND_BAD_UTF8", "CAND_TRUNCATED")
    r = sealed(S.EVENT, X.event()); r["REVISION_ID"] = "rev-9"; assert code(C.encode, S.EVENT, r, CTX) == "CAND_SELF_HASH_DISAGREES_WITH_CONTENT"
    b = bytearray(C.encode(S.EVENT, sealed(S.EVENT, X.event()), CTX)); b[-1] ^= 1; assert code(C.decode, S.EVENT, bytes(b), CTX) == "CAND_SELF_HASH_DISAGREES_WITH_CONTENT"
    assert code(C.seal, S.EVENT, dict(X.event(), EVENT_RECORD_HASH=X.hx(32, 9)), CTX) == "CAND_SELF_HASH_DISAGREES_WITH_CONTENT"
    a, c2 = X.h1(), dict(X.h1(), PURPOSE="other")        # the H1 digest follows the content; PACKAGE_HASH is only what was supplied
    assert C.digest(S.H1, a, CTX) != C.digest(S.H1, c2, CTX) and a["PACKAGE_HASH"] == c2["PACKAGE_HASH"]
    assert code(C.encode, S.H1, dict(X.h1(), PACKAGE_HASH="00" * 31), CTX) == "CAND_BAD_HEX"
def test_optional_groups_and_same_record_rules():
    assert code(C.encode, S.H1, X.h1(ctx_group=False), CTX) is None
    assert code(C.encode, S.H1, {k: v for k, v in X.h1().items() if k != "EVENT_PRESENCE_STATE"}, CTX) == "H1_CONDITIONAL_GROUP_INCOMPLETE"
    assert code(C.encode, S.H1, {k: v for k, v in X.h1().items() if k != "APPLICABILITY_MAP_VERSION"}, CTX) == "H1_CONDITIONAL_GROUP_INCOMPLETE"
    assert code(C.encode, S.H1, dict(X.h1(), REVOCATION_WATERMARK_REF=X.opaque("01")), CTX) == "H1_CONDITIONAL_GROUP_INCOMPLETE"
    assert code(C.encode, S.H1, dict(X.h1(), REVOCATION_WATERMARK_REF=X.opaque("01"), REVOCATION_WATERMARK_OBSERVED_AT=5), CTX) is None
    assert code(C.encode, S.H1, dict(X.h1(), PACKAGE_CLASS="NEUTRAL_GOVERNED_PACKAGE"), CTX) == "NEUTRAL_PACKAGE_NOT_AUTHORIZED"
    assert code(C.encode, S.H1, dict(X.h1(), CONSUMER_ID="ML"), CTX) == "H1_FIELD_MISSING"                               # ML requires the manifest/generation classes (existing check)
    assert code(C.encode, S.H1, dict(X.h1(), CONSUMER_ID="ML", ML_MANIFEST_CLASS="RESEARCH_MANIFEST", GENERATION_AUTHORITY_CLASS="ML_STANDALONE", PACKAGE_CLASS="ML_PACKAGE"), CTX) is None
    assert code(C.encode, S.H1, dict(X.h1(), COVERAGE_BASIS=None), CTX) == "H1_CONDITIONAL_GROUP_INCOMPLETE"             # COMPLETE needs COVERAGE_BASIS
    assert code(C.encode, S.H1, dict(X.h1(), COVERAGE_BASIS=dict(X.CB, WINDOW_END=1000)), CTX) == "CAND_COVERAGE_BASIS_WINDOW_NOT_START_BEFORE_END"
    assert code(C.encode, S.H1, dict(X.h1(), COVERAGE_BASIS=dict(X.CB, APPLICABILITY_MAP_VERSION=None)), CTX) == "CAND_COVERAGE_BASIS_APPLICABILITY_GROUP_INCOMPLETE"
    assert code(C.encode, S.H1, dict(X.h1(), BOUND_FEATURE_IDS_AND_VERSIONS=[]), CTX) == "CAND_LIST_TOO_SHORT"
    # H2 / daily / event / snapshot
    assert code(C.encode, S.H2, dict(X.h2(), REQUESTED_WINDOW_START=2000), CTX) == "CAND_H2_WINDOW_NOT_START_BEFORE_END"
    assert code(C.encode, S.H2, dict(X.h2(), COVERAGE_STATE="UNKNOWN", CONTEXT_REQUIREMENT_CLASS="OPTIONAL"), CTX) == "H2_OPTIONAL_DEGRADED_POLICY_REF_REQUIRED"
    assert code(C.encode, S.H2, dict(X.h2(), SOURCE_AVAILABILITY_STATE="UNAVAILABLE"), CTX) == "H2_PRIOR_COVERAGE_OBJECT_REF_REQUIRED"
    assert code(C.seal, S.DAILY, X.daily(EVENT_PRESENCE_STATE="NO_EVENT_RECORDED", COVERAGE_STATE="PARTIAL"), CTX) is None and code(lambda: C.encode(S.DAILY, C.seal(S.DAILY, X.daily(EVENT_PRESENCE_STATE="NO_EVENT_RECORDED", COVERAGE_STATE="PARTIAL"), CTX), CTX)) == "NO_EVENT_WITHOUT_COMPLETE"
    assert code(lambda: C.encode(S.DAILY, C.seal(S.DAILY, X.daily(SOURCE_AVAILABILITY_STATE="UNAVAILABLE"), CTX), CTX)) == "UNAVAILABLE_COMPLETE_INVALID"
    assert code(lambda: C.encode(S.DAILY, C.seal(S.DAILY, X.daily(OPTIONAL_DEGRADED_POLICY_REF=X.opaque("aa")), CTX), CTX)) == "CAND_DAILY_POLICY_REF_WITHOUT_OPTIONAL_CLASS"
    assert code(lambda: C.encode(S.DAILY, C.seal(S.DAILY, X.daily(GOVERNED_DAY="2026-13-45"), CTX), CTX)) == "CAND_BAD_DAY"
    for bad in (dict(CONSENSUS_VALUE={"value_kind": "BYTE_STRING", "value_hex": "aa"}), dict(PREVIOUS_AVAILABLE_ASOF=5), dict(ACTUAL_AVAILABLE_ASOF=99), dict(IMPACT_RATING_VINTAGE=None), dict(REVISION_SEQ=0), dict(ACTUAL_PUBLICLY_AVAILABLE_AT=None)):
        assert code(lambda: C.encode(S.EVENT, C.seal(S.EVENT, X.event(**{}) | bad, CTX), CTX)) is not None, bad
    assert code(lambda: C.encode(S.EVENT, C.seal(S.EVENT, X.event(actual=False) | {"ACTUAL_RELEASE_AT": 5}, CTX), CTX)) == "CAND_EVENT_ACTUAL_STAMPS_WITHOUT_VALUE"
    assert code(C.encode, S.SNAPSHOT, dict(X.snapshot(), query_asof=101), CTX) == "CAND_SNAPSHOT_QUERY_ASOF_AFTER_FENCE"
    assert code(C.encode, S.SNAPSHOT, dict(X.snapshot(), timeframe_watermarks=[{"timeframe": "M5", "watermark": 101}]), CTX) == "CAND_SNAPSHOT_WATERMARK_AFTER_FENCE"
    assert code(C.encode, S.SNAPSHOT, dict(X.snapshot(), timeframe_watermarks=[]), CTX) == "CAND_LIST_TOO_SHORT"
def test_unknown_codes_absent_vocabularies_and_tables_refuse():
    r = dict(X.h2(), CONTEXT_REQUIREMENT_CLASS="REQUIRED"); raw = bytearray(C.encode(S.H2, r, CTX)); off = 4 + len("cbid-1")      # first enum follows CONSUMER_BINDING_ID
    assert raw[off:off + 2] == b"\x00\x01"; raw[off:off + 2] = b"\x00\x63"; assert code(C.decode, S.H2, bytes(raw), CTX) == "UNKNOWN_ENUM_CODE"
    raw = bytearray(C.encode(S.H2, r, CTX)); raw[off:off + 2] = b"\x00\x00"; assert code(C.decode, S.H2, bytes(raw), CTX) == "UNKNOWN_ENUM_CODE"          # 0 is reserved
    assert code(C.encode, S.H2, dict(r, CONTEXT_REQUIREMENT_CLASS="MAYBE"), CTX) == "UNKNOWN_ENUM_CODE"
    nov = X.ctx(vocab=False)
    assert code(C.seal, S.EVENT, X.event(), nov) == "CAND_VOCABULARY_NOT_SUPPLIED"
    assert code(sealed, S.EVENT, X.event() | {"QUALITY_STATE": "NOT_IN_SET"}) == "CAND_VOCABULARY_VALUE_UNKNOWN"
    assert code(C.encode, S.H1, X.h1() | {"CONSUMER_STAGE": "SYN_STAGE_1"}, CTX) is None and code(C.encode, S.H1, X.h1() | {"CONSUMER_STAGE": "x"}, CTX) == "CAND_VOCABULARY_VALUE_UNKNOWN"
    noe = X.ctx(enums=False)
    assert code(C.encode, S.H1, X.h1(), noe) == "UNKNOWN_ENUM_CODE"                                         # the ENUM reason-code branch has no table; only REF branch would work
    only_ref = X.h1() | {"OMISSIONS_EXCLUSIONS_REASON_CODES": [{"ref": X.rref("REASON_REF", "03")}]}
    assert code(C.encode, S.H1, only_ref, noe) is None
def test_list_order_duplicates_and_encoder_order_independence():
    a = X.h1(); b = copy.deepcopy(a); b["COVERAGE_BASIS"]["SOURCE_SET"].reverse()
    assert C.encode(S.H1, a, CTX) == C.encode(S.H1, b, CTX)                                                  # ascending sets are canonicalised by the encoder
    assert code(C.encode, S.H1, dict(a, COVERAGE_BASIS=dict(X.CB, SOURCE_SET=["s", "s"])), CTX) == "CAND_LIST_DUPLICATE"
    raw = bytearray(C.encode(S.SNAPSHOT, X.snapshot(), CTX)); one, two = C.enc(C.txt(1, 256), "enr-a", CTX), C.enc(C.txt(1, 256), "enr-b", CTX)
    assert bytes(raw).count(one + two) == 1; swapped = bytes(raw).replace(one + two, two + one)
    assert code(C.decode, S.SNAPSHOT, swapped, CTX) == "CAND_LIST_NOT_ASCENDING_OR_DUPLICATE"
    dup = bytes(raw).replace(one + two, one + one)
    assert code(C.decode, S.SNAPSHOT, dup, CTX) == "CAND_LIST_NOT_ASCENDING_OR_DUPLICATE"
    ordered = X.h1() | {"OMISSIONS_EXCLUSIONS_REASON_CODES": [{"ref": X.rref("REASON_REF", "09")}, {"enum": "SYN_REASON_A"}]}     # reason codes are ORDERED (not sorted)
    assert C.decode(S.H1, C.encode(S.H1, ordered, CTX), CTX)["OMISSIONS_EXCLUSIONS_REASON_CODES"][0] == {"ref": X.rref("REASON_REF", "09")}
def test_structure_truncation_trailing_and_presence_bytes():
    b = C.encode(S.OBSERVATION, X.observation(), CTX)
    assert code(C.decode, S.OBSERVATION, b[:-1], CTX) == "CAND_TRUNCATED" and code(C.decode, S.OBSERVATION, b + b"\x00", CTX) == "CAND_TRAILING_BYTES"
    f = bytearray(C.encode(S.FINAL_IDENTITY, X.final_identity(), CTX)); f[6] = 2; assert code(C.decode, S.FINAL_IDENTITY, bytes(f), CTX) == "CAND_BAD_PRESENCE_BYTE"
    assert code(C.decode, S.OBSERVATION, bytearray(b), CTX) == "CAND_INPUT_NOT_BYTES"
    huge = C.enc(C.txt(1, 256), "a", CTX); assert code(C.decode, S.SNAPSHOT, b"\xff\xff\xff\xff" + huge, CTX) in ("CAND_BOUND", "CAND_TRUNCATED")
    assert code(C.decode, S.H1, C.encode(S.H1, X.h1(), CTX)[:200] , CTX) == "CAND_TRUNCATED"
    assert code(C.encode, S.OBSERVATION, dict(X.observation(), extra=1), CTX) == "CAND_UNKNOWN_FIELD" and code(C.encode, S.OBSERVATION, {k: v for k, v in X.observation().items() if k != "timeframe"}, CTX) == "CAND_REQUIRED_FIELD_MISSING"
    assert code(C.encode, S.OBSERVATION, dict(X.observation(), utc_time=True), CTX) == "CAND_NOT_PLAIN_DATA" and code(C.encode, S.OBSERVATION, dict(X.observation(), instrument="a b"), CTX) == "CAND_BAD_TOKEN"
    assert code(C.encode, S.OBSERVATION, dict(X.observation(), bar_identity=""), CTX) == "CAND_BOUND"
def test_ref_structure_is_the_annex_ref_and_target_version_hash_differences_change_bytes():
    r = X.h1(); fld = C.enc(C.ref("TEMPORAL_CONTRACT_REF"), r["TEMPORAL_CONTRACT_ID"], CTX)
    assert fld == E.ref(CTX.tables, E.Ref("TEMPORAL_CONTRACT_REF", b"\x01", b"v1", bytes([3]) * 32))               # the EXISTING Annex encoder's bytes, unchanged
    base = C.encode(S.H1, r, CTX); seen = {base}
    for ch in ({"target_id_hex": "05"}, {"target_version_hex": "7632"}, {"target_hash_hex": X.hx(32, 9)}, {"target_hash_hex": None}):
        v = C.encode(S.H1, dict(r, TEMPORAL_CONTRACT_ID=dict(r["TEMPORAL_CONTRACT_ID"], **ch)), CTX); assert v not in seen; seen.add(v)
    assert code(C.encode, S.H1, dict(r, TEMPORAL_CONTRACT_ID=X.rref("REASON_REF", "01")), CTX) == "CAND_REF_FAMILY_MISMATCH"       # a known family cannot be filled with another family
    assert code(C.encode, S.H1, dict(r, TEMPORAL_CONTRACT_ID=X.opaque("01")), CTX) == "CAND_REF_SHAPE"                           # nor with a candidate opaque value
    assert code(C.encode, S.H1, dict(r, RESOLVER_POLICY_ID=X.rref("TEMPORAL_CONTRACT_REF")), CTX) == "CAND_OPAQUE_SHAPE"           # an unmapped field only carries a labelled opaque value
    raw = bytearray(C.encode(S.H1, r, CTX)); i = raw.index(fld); raw[i:i + 2] = b"\x00\x63"; assert code(C.decode, S.H1, bytes(raw), CTX) == "UNKNOWN_REF_TYPE"
    raw = bytearray(C.encode(S.H1, r, CTX)); raw[i:i + 2] = CTX.tables.ref_types["REASON_REF"].to_bytes(2, "big"); assert code(C.decode, S.H1, bytes(raw), CTX) == "CAND_REF_FAMILY_MISMATCH"
    assert all(v[0] in ("FAMILY", "UNMAPPED") for v in P.FIELD_REF_MAP.values()) and {v[1] for v in P.FIELD_REF_MAP.values() if v[0] == "FAMILY"} <= set(CTX.tables.ref_types)
def test_detached_input_encode_does_not_mutate_and_decode_returns_fresh_objects():
    r = sealed(S.EVENT, X.event()); before = copy.deepcopy(r); b = C.encode(S.EVENT, r, CTX); assert r == before
    d1, d2 = C.decode(S.EVENT, b, CTX), C.decode(S.EVENT, b, CTX); d1["REVISION_ID"] = "x"; assert d2["REVISION_ID"] == "rev-1"
    h = X.h1(); b1 = C.encode(S.H1, h, CTX); h["COVERAGE_BASIS"]["SOURCE_SET"].append("zzz"); assert C.encode(S.H1, X.h1(), CTX) == b1
def test_profile_manifest_covers_all_decisions_and_domains_are_not_governed_strings():
    assert all("D-S3A-%02d" % i in P.CHOICES for i in range(1, 28))
    assert P.profile_digest() == "c44d6e94152da1d1628ecea72f976ba8a0c4e5357568467334c37ddd725b875d" and "SALIX_R57" not in P.PROFILE_ID and S.EVENT.domain.startswith(b"SALIX_R71_CANDIDATE") and P.PRIOR_PROFILE_IDS == ("SALIX_R70_CANDIDATE_S3A_PROFILE_V1",)
    r57 = hashlib.sha256(E.byte_string(b"SALIX_R57_FINAL_RESOLUTION_IDENTITY_V1") + C.encode(S.FINAL_IDENTITY, X.final_identity(), CTX)).hexdigest()
    assert r57 != C.digest(S.FINAL_IDENTITY, X.final_identity(), CTX)                                         # never equal to the R69-proposed governed-looking domain
# ---- scalar program codec ---------------------------------------------------------------------------------------------------------------------------------------------------
def test_program_round_trip_order_independence_and_refusals():
    b = Z.encode_program(PROG); assert Z.decode_program(b) == Z.decode_program(Z.encode_program(Z.decode_program(b)))
    p2 = copy.deepcopy(PROG); p2["nodes"].reverse(); p2["inputs"].reverse(); assert Z.encode_program(p2) == b
    for bad, c in (({"id": "w", "op": "lag", "args": ["nx"], "n": 2}, "CAND_PROGRAM_OPCODE_NOT_IN_S3A"), ({"id": "w", "op": "case", "args": ["a"]}, "CAND_PROGRAM_OPCODE_NOT_IN_S3A"), ({"id": "w", "op": "add", "args": ["a"]}, "CAND_PROGRAM_ARITY"),
                   ({"id": "w", "op": "const", "value": "7ff0000000000000"}, "CAND_NON_FINITE")):
        p = copy.deepcopy(PROG); p["nodes"].append(bad); assert code(Z.encode_program, p) == c, bad
    raw = bytearray(b); raw[0] = 2; assert code(Z.decode_program, bytes(raw)) == "CAND_PROGRAM_OUTPUT_MODE_REFUSED"
    raw = bytearray(b); raw[1] = 1; assert code(Z.decode_program, bytes(raw)) == "CAND_PROGRAM_STATE_SCHEMA_REFUSED"
    gt = E.version_id("gt1") + b"\x01\x01\x00\x0d"                           # node 'gt1': kind OPERATOR, presence 1, opcode 13 (GT)
    assert b.count(gt) == 1
    assert code(Z.decode_program, b.replace(gt, E.version_id("gt1") + b"\x01\x01\x00\x10")) == "CAND_PROGRAM_OPCODE_S3B_REFUSED"          # 16..25 assigned and refused
    assert code(Z.decode_program, b.replace(gt, E.version_id("gt1") + b"\x01\x01\x00\x00")) == "CAND_PROGRAM_OPCODE_UNKNOWN"             # 0 reserved
    assert code(Z.decode_program, b.replace(gt, E.version_id("gt1") + b"\x01\x01\x00\x1a")) == "CAND_PROGRAM_OPCODE_UNKNOWN"             # 26 (CASE slot) not assigned
    assert code(Z.decode_program, b.replace(gt, E.version_id("gt1") + b"\x04\x01\x00\x0d")) == "CAND_PROGRAM_NODE_KIND_S3B_REFUSED"      # kinds 4-7 reserved and refused
    assert code(Z.decode_program, b.replace(gt, E.version_id("gt1") + b"\x09\x01\x00\x0d")) == "CAND_PROGRAM_NODE_KIND_UNKNOWN"
    assert code(Z.decode_program, b[:-1]) == "CAND_TRUNCATED" and code(Z.decode_program, b + b"\x00") == "CAND_TRAILING_BYTES"
    assert [Z.OPCODES[i] for i in range(1, 16)] == ["add", "sub", "mul", "div", "neg", "abs", "sqrt", "min", "max", "lt", "le", "ge", "gt", "eq_canonical", "select"]

# ---- R71: manually laid-out positive byte fixtures (struct/int.to_bytes only; NO candidate code is used to build an expected value) --------------------------------------------------------
def bs(t): t = t.encode(); return len(t).to_bytes(4, "big") + t                 # BYTE_STRING / VERSION_ID: UINT32 length + UTF-8
def i64(n): return n.to_bytes(8, "big", signed=True)
def u32(n): return n.to_bytes(4, "big")
CB1 = {"SOURCE_SET": ["a"], "EVENT_CLASSES": ["c"], "APPLICABILITY_MAP_ID": "m", "APPLICABILITY_MAP_VERSION": "v", "WINDOW_START": 1, "WINDOW_END": 2, "VINTAGE_BASIS": "x"}
def test_coverage_basis_struct_has_ONE_grouped_presence_byte_hand_laid():
    """derivation: LIST (UINT32 count, elements) SOURCE_SET; LIST EVENT_CLASSES; ONE presence byte then (map id BYTE_STRING, map version VERSION_ID) as a group; WINDOW_START INT64; WINDOW_END INT64; VINTAGE_BASIS BYTE_STRING."""
    head = u32(1) + bs("a") + u32(1) + bs("c")
    present = head + b"\x01" + bs("m") + bs("v") + i64(1) + i64(2) + bs("x")
    absent = head + b"\x00" + i64(1) + i64(2) + bs("x")
    assert present.hex() == "00000001" "0000000161" "00000001" "0000000163" "01" "000000016d" "0000000176" "0000000000000001" "0000000000000002" "0000000178"
    assert C.enc(S.COVERAGE_BASIS, CB1, CTX) == present and len(present) == 50
    nb = dict(CB1, APPLICABILITY_MAP_ID=None, APPLICABILITY_MAP_VERSION=None)
    assert C.enc(S.COVERAGE_BASIS, nb, CTX) == absent and len(absent) == 40
    assert C.dec(S.COVERAGE_BASIS, C.Reader(present), CTX) == CB1 and C.dec(S.COVERAGE_BASIS, C.Reader(absent), CTX) == nb
    for half in (dict(CB1, APPLICABILITY_MAP_VERSION=None), dict(CB1, APPLICABILITY_MAP_ID=None)): assert code(C.enc, S.COVERAGE_BASIS, half, CTX) == "CAND_COVERAGE_BASIS_APPLICABILITY_GROUP_INCOMPLETE"
    bad = head + b"\x02" + i64(1) + i64(2) + bs("x"); assert code(C.dec, S.COVERAGE_BASIS, C.Reader(bad), CTX) == "CAND_BAD_PRESENCE_BYTE"
    two_byte_v1 = head + b"\x01" + bs("m") + b"\x01" + bs("v") + i64(1) + i64(2) + bs("x")      # the V1 layout (two presence bytes) is NOT readable under V2
    assert code(C.dec, S.COVERAGE_BASIS, C.Reader(two_byte_v1), CTX) is not None
def test_scope_and_value_kind_tags_are_UINT8_hand_laid():
    for name, n in (("INSTRUMENT", 1), ("MARKET", 2), ("CONTEXT", 3)):
        e = bytes([n]) + bs("EUR"); assert C.enc(C.SCOPE, {"scope_kind": name, "value": "EUR"}, CTX) == e and len(e) == 8
        assert C.dec(C.SCOPE, C.Reader(e), CTX) == {"scope_kind": name, "value": "EUR"}
    assert code(C.dec, C.SCOPE, C.Reader(b"\x00\x01" + bs("EUR")), CTX) == "CAND_SCOPE_KIND_UNKNOWN" and code(C.dec, C.SCOPE, C.Reader(b"\x04" + bs("EUR")), CTX) == "CAND_SCOPE_KIND_UNKNOWN"
    assert code(C.enc, C.SCOPE, {"scope_kind": "OTHER", "value": "x"}, CTX) == "CAND_SCOPE_KIND_UNKNOWN"
    bits = bytes.fromhex("3ff0000000000000")
    assert C.enc(C.TVAL, {"value_kind": "BINARY64_BITS", "bits_hex": bits.hex()}, CTX) == b"\x01" + bits
    assert C.enc(C.TVAL, {"value_kind": "BYTE_STRING", "value_hex": "abcd"}, CTX) == b"\x02" + u32(2) + b"\xab\xcd"
    assert C.dec(C.TVAL, C.Reader(b"\x02" + u32(2) + b"\xab\xcd"), CTX) == {"value_kind": "BYTE_STRING", "value_hex": "abcd"}
    assert code(C.dec, C.TVAL, C.Reader(b"\x00\x01" + bits), CTX) == "CAND_TVALUE_SHAPE" and code(C.dec, C.TVAL, C.Reader(b"\x03" + bits), CTX) == "CAND_TVALUE_SHAPE"
    ev = C.encode(S.EVENT, sealed(S.EVENT, X.event()), CTX); sc = bytes([1]) + bs("XAUUSD"); assert ev.count(sc) == 1                  # INSTRUMENT scope inside the Event record is the 7-byte-tag form
def test_keyed_lists_are_ordered_and_unique_by_RAW_KEY_not_by_whole_element_hand_laid():
    """timeframe keys 'H12' and 'M5': RAW key order is H12 < M5 (0x48 < 0x4d) while whole-element order (UINT32 length prefix first) would put M5 (length 2) before H12 (length 3)."""
    w = [{"timeframe": "M5", "watermark": 7}, {"timeframe": "H12", "watermark": 5}]
    raw_key_order = u32(2) + bs("H12") + i64(5) + bs("M5") + i64(7); element_order = u32(2) + bs("M5") + i64(7) + bs("H12") + i64(5)
    spec = S.SNAPSHOT.fields[-1][1]
    assert C.enc(spec, w, CTX, "w") == raw_key_order != element_order
    assert C.dec(spec, C.Reader(raw_key_order), CTX) == [{"timeframe": "H12", "watermark": 5}, {"timeframe": "M5", "watermark": 7}]
    assert code(C.dec, spec, C.Reader(element_order), CTX) == "CAND_LIST_NOT_ASCENDING_OR_DUPLICATE"
    same_key = u32(2) + bs("M5") + i64(1) + bs("M5") + i64(2); assert code(C.dec, spec, C.Reader(same_key), CTX) == "CAND_LIST_NOT_ASCENDING_OR_DUPLICATE"      # equal key, different watermark: NOT a distinct element
    assert code(C.enc, spec, [{"timeframe": "M5", "watermark": 1}, {"timeframe": "M5", "watermark": 2}], CTX, "w") == "CAND_LIST_DUPLICATE_KEY"
    assert code(C.encode, S.SNAPSHOT, dict(X.snapshot(), timeframe_watermarks=[{"timeframe": "M5", "watermark": 1}, {"timeframe": "M5", "watermark": 2}]), CTX) == "CAND_LIST_DUPLICATE_KEY"
    assert code(S._snap_l1, dict(X.snapshot(), timeframe_watermarks=[{"timeframe": "M5", "watermark": 1}, {"timeframe": "M5", "watermark": 2}]), CTX) == "CAND_SNAPSHOT_TIMEFRAME_KEY_NOT_UNIQUE"      # the L1 boundary states it too
    assert code(C.encode, S.SNAPSHOT, dict(X.snapshot(), instrument_id="not a token"), CTX) == "CAND_BAD_TOKEN" and code(C.encode, S.SNAPSHOT, dict(X.snapshot(), timeframe_or_event_class="x" * 65), CTX) == "CAND_BOUND"
    assert code(C.encode, S.SNAPSHOT, dict(X.snapshot(), timeframe_watermarks=[{"timeframe": "bad tf", "watermark": 1}]), CTX) == "CAND_BAD_TOKEN"
    # the other keyed list in this batch: scalar nodes (key = node id), fit_refs (key = generation)
    p = {"inputs": ["x"], "nodes": [{"id": "b", "op": "input", "name": "x"}, {"id": "aa", "op": "neg", "args": ["b"]}], "output": "aa", "fit_refs": []}
    pb = Z.encode_program(p); assert pb.index(bs("aa")) < pb.index(bs("b" )) and Z.decode_program(pb)["nodes"][0]["id"] == "aa"          # raw id order: 'aa' before 'b' (whole-element order would put 'b' first)
    q = {"inputs": ["x"], "nodes": [{"id": "n1", "op": "input", "name": "x"}, {"id": "n2", "op": "neg", "args": ["n1"]}], "output": "n2", "fit_refs": []}
    qb = Z.encode_program(q); dup = qb.replace(bs("n2"), bs("n1"), 1)
    assert code(Z.decode_program, dup) == "CAND_LIST_NOT_ASCENDING_OR_DUPLICATE"                                                           # two nodes with id n1 and different content
    assert code(Z.encode_program, dict(q, nodes=q["nodes"] + [{"id": "n1", "op": "neg", "args": ["n1"]}])) == "CAND_PROGRAM_DUPLICATE_NODE_ID"
    assert code(Z.encode_program, dict(q, fit_refs=[{"generation": 1, "ref_hash": X.hx(32, 1)}, {"generation": 1, "ref_hash": X.hx(32, 2)}])) == "CAND_LIST_DUPLICATE"
def test_vocabulary_values_and_configured_members_must_match_TOKEN64():
    spec = C.voc("QUALITY_STATE")
    assert code(C.dec, spec, C.Reader(bs("-x")), CTX) == "CAND_BAD_TOKEN" and code(C.dec, spec, C.Reader(bs("a" * 65)), CTX) == "CAND_BOUND" and C.dec(spec, C.Reader(bs("SYN_Q_OK")), CTX) == "SYN_Q_OK"
    assert code(C.enc, spec, "SYN_Q_OK", CTX) is None
    for member in ("bad value", "-lead", "", "x" * 65, 7):
        assert code(C.Ctx, P.candidate_tables(), {"QUALITY_STATE": {member}}) == "CAND_VOCABULARY_CONFIG_NOT_TOKEN64", member
def test_one_frozen_basis_plain_data_only_and_configuration_is_snapshotted():
    class D(dict): pass
    class S2(str): pass
    for bad in (D(X.observation()), dict(X.observation(), instrument=S2("XAUUSD")), dict(X.observation(), utc_time=True), dict(X.observation(), utc_time=1.0), dict(X.observation(), instrument=b"XAUUSD"), dict(X.observation(), schema_version=object())):
        assert code(C.canonical, S.OBSERVATION, bad, CTX) == "CAND_NOT_PLAIN_DATA", bad
    cyc = X.observation(); cyc["self"] = cyc; assert code(C.canonical, S.OBSERVATION, cyc, CTX) == "CAND_NOT_PLAIN_DATA"
    r = sealed(S.EVENT, X.event()); c = C.canonical(S.EVENT, r, CTX)
    assert c.bytes == C.encode(S.EVENT, r, CTX) and c.digest == C.digest(S.EVENT, r, CTX) == r["EVENT_RECORD_HASH"] and c.record == C.decode(S.EVENT, c.bytes, CTX) and c.record is not r
    h = X.h1(); c = C.canonical(S.H1, h, CTX); assert c.digest == hashlib.sha256(E.byte_string(S.H1.domain) + c.bytes).hexdigest()           # the digest is over the SAME bytes returned
    assert C.digest_of_bytes(S.H1, c.bytes, CTX) == (c.record, c.digest)
    h["COVERAGE_BASIS"]["SOURCE_SET"].append("zzz"); c.record["COVERAGE_BASIS"]["SOURCE_SET"].append("yyy"); assert C.canonical(S.H1, X.h1(), CTX).bytes == c.bytes          # neither side shares structure with the other
    assert code(C.digest_of_bytes, S.H1, c.bytes + b"\x00", CTX) == "CAND_TRAILING_BYTES" and code(C.digest_of_bytes, S.H1, bytearray(c.bytes), CTX) == "CAND_INPUT_NOT_BYTES"
    # configuration: mutating the caller's tables / vocabulary AFTER constructing the Ctx changes nothing
    tabs = P.candidate_tables(X.SYN_ENUMS); voc_set = {"SYN_Q_OK"}; vocab = dict(X.SYN_VOCAB, QUALITY_STATE=voc_set); cx = C.Ctx(tabs, vocab)
    before = C.encode(S.H1, X.h1(), cx); b2 = C.encode(S.EVENT, C.seal(S.EVENT, X.event(), cx), cx)
    tabs.enums["PACKAGE_CLASS"]["FW_PACKAGE"] = 9; tabs.enums["ISSUER"].clear(); tabs.ref_types["REASON_REF"] = 999; voc_set.add("SYN_Q_NEW"); vocab["CAUSAL_AVAILABILITY"] = {"other"}
    assert C.encode(S.H1, X.h1(), cx) == before and C.encode(S.EVENT, C.seal(S.EVENT, X.event(), cx), cx) == b2
    assert code(C.seal, S.EVENT, X.event() | {"QUALITY_STATE": "SYN_Q_NEW"}, cx) == "CAND_VOCABULARY_VALUE_UNKNOWN"
def test_version_identity_is_V2_and_V1_bytes_are_refused_not_reinterpreted():
    assert P.PROFILE_ID.endswith("_V2") and P.PROFILE_ID != P.PRIOR_PROFILE_IDS[0]
    v1_domain = E.byte_string(b"SALIX_R70_CANDIDATE_S3A_PROFILE_V1/FINAL_RESOLUTION_IDENTITY") + C.encode(S.FINAL_IDENTITY, X.final_identity(), CTX)
    # claim precision (R72): V1 and V2 are separated by the profile-tagged envelope and the identity domains ONLY; raw record bytes have no profile header, so an unchanged layout is byte-identical across versions
    assert hashlib.sha256(C.encode(S.OBSERVATION, X.observation(), CTX)).hexdigest() == "51fc50d2ae1d7a656a33e28bf1806cd547299bc01cd4f8a74daade3b29e0e8ce"      # the V1 OBSERVATION record sha (R70 golden) is the V2 one
    assert hashlib.sha256(C.encode(S.SNAPSHOT, X.snapshot(), CTX)).hexdigest() == "4396d9e62d3206a895c92e7b7eb4189d6d2482d7ea27b84de646a96085a727e6"
    assert hashlib.sha256(v1_domain).hexdigest() == "c153f5b211a25405660c75c4b63c600ca44ac52924eb38be55b67b0665563ceb" != C.digest(S.FINAL_IDENTITY, X.final_identity(), CTX)      # the independently verified V1 FINAL digest is a different identity
