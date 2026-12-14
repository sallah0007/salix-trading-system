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
GOLDEN = {   # (record length, sha256(record bytes), candidate digest)
"OBSERVATION": (97, "51fc50d2ae1d7a656a33e28bf1806cd547299bc01cd4f8a74daade3b29e0e8ce", "738f46361403a1d7d62b1468f5a6c6789c79e15e7f8691313f3209188d374f81"),
"FINAL": (26, "c6fa8b0be941c16d95279cba5049b5074b515f4aa0141b78818e1378dbae9be1", "c153f5b211a25405660c75c4b63c600ca44ac52924eb38be55b67b0665563ceb"),
"SNAPSHOT": (228, "4396d9e62d3206a895c92e7b7eb4189d6d2482d7ea27b84de646a96085a727e6", "49e935a3e663f4870c56f8316254475f059226b91b68ba35305866a373e6607f"),
"H1": (439, "2e0a957db6e8eff5e24ce025d77a889fbcb8d57b88911cf0201f1874df1aa54a", "eb7daf230fe7abb03be4e7fc7d580c8d2be248d8835ad16f189d3e9b5cb33947"),
"H2": (200, "64506546ef0279f639764852fdd0cb27cca10acc9465b254045bf7f24f7f72d2", "9774f65bff65097ddfed4a4950c473832e2ee6d75770ad292bd5483671b9285c"),
"EVENT": (419, "c89cb71f850dd6e94efb8b151d5af102187c37d4ae99eddd307da362cf1611af", "aac5d4d0549fc4d666677b8999b3f3055486f9910c0c7177db200c05556f653e"),
"DAILY": (177, "aa1c2c5fbe5f15f01dcfd2deba886628d279a67fc8c22302930eae8ee2ac21df", "05eed9062cb2565f974e6dbc709a30f9c59a4e2b59f117f2d2b3735f55e44b09")}
PROG = {"inputs": ["x", "y"], "nodes": [{"id": "nx", "op": "input", "name": "x"}, {"id": "ny", "op": "input", "name": "y"}, {"id": "c0", "op": "const", "value": "0000000000000000"},
        {"id": "gt1", "op": "gt", "args": ["nx", "c0"]}, {"id": "dv", "op": "div", "args": ["ny", "nx"]}, {"id": "out", "op": "select", "args": ["gt1", "dv", "c0"]}], "output": "out", "fit_refs": []}

def test_fixed_expected_bytes_and_digests_per_object():
    for k, (o, mk) in OBJS.items():
        r = sealed(o, mk()); b = C.encode(o, r, CTX); n, h, d = GOLDEN[k]
        assert (len(b), hashlib.sha256(b).hexdigest(), C.digest(o, r, CTX)) == (n, h, d), k
        dd = C.decode(o, b, CTX); assert C.encode(o, dd, CTX) == b and C.decode(o, C.encode(o, dd, CTX), CTX) == dd and set(dd) == {n for n, _ in o.fields}
def test_program_fixed_bytes_and_digest():
    b = Z.encode_program(PROG)
    assert (len(b), hashlib.sha256(b).hexdigest(), Z.program_digest(PROG)) == (184, "abcac3fcd4676100ac60d9478f204199b0c830159b81fc3d65ded319aac6bdd8", "e4f323b6f66fde2a482d95743a5e357094f4f4dd427e593dd287177c9090abb1".replace("95743a5e", "95743a5e"))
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
    assert code(C.encode, S.OBSERVATION, dict(X.observation(), utc_time=True), CTX) == "CAND_NOT_EXACT_INT" and code(C.encode, S.OBSERVATION, dict(X.observation(), instrument="a b"), CTX) == "CAND_BAD_TOKEN"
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
    assert P.profile_digest() == "5c150026a3ce0f65c113b5f6055f9d675c99bdbbf3b560e8651175565a622000" and "SALIX_R57" not in P.PROFILE_ID and S.EVENT.domain.startswith(b"SALIX_R70_CANDIDATE")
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
