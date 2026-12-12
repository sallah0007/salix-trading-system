"""INDEPENDENT golden-fixture writer for the R57 Registry candidate encodings (revision 9, section 9.7).

PROVENANCE: written from the specification text BEFORE the codec (stage_a/tracker/registry_candidate_synthetic) existed. It imports ONLY struct, hashlib, json and sys:
no code is shared with the codec under test, and the codec never computes an expected value used here. Author: the Coder (same author as the codec; a different code path, not an
independent person: Manager review of these bytes is still required). The encodings are CANDIDATE encodings, not normative Annex assignments. `ACTIVE_NAME` and similar are example text.
Usage: python tools/r57_registry_golden.py > tests/trk_stage_a/golden/r57_registry_candidate_golden.json
"""
import hashlib, json, struct, sys

def sha(*p): return hashlib.sha256(b"".join(p)).digest()
def u8(n): return struct.pack(">B", n)
def u16(n): return struct.pack(">H", n)
def u32(n): return struct.pack(">I", n)
def u64(n): return struct.pack(">Q", n)
def bs(b): return u32(len(b)) + b
def lst(items): return u32(len(items)) + b"".join(items)
def scope(i, t, e): return bs(i) + bs(t) + bs(e)
def pref(i, v, h): return bs(i) + bs(v) + h
def proof(t, s, st): return bs(t) + bs(s) + bs(st)
def basis(j, e, q, h): return bs(j) + u64(e) + u64(q) + h
def vec(bases): return lst(bases)
def slot(bases=None): return u8(0) if bases is None else u8(1) + vec(bases)

F = {}
def put(name, b, **extra):
    F[name] = dict(hex=b.hex(), **extra)

# ---- shared constants (all labels hashed so every value is reproducible by hand)
H = lambda label: sha(label.encode())
SC1 = scope(b"XAUUSD", b"H4", b"ERA_1")
SC2 = scope(b"XAUUSD", b"D1", b"ERA_1")
B41 = basis(b"J1", 1, 41, H("h41"))
B50 = basis(b"J1", 1, 50, H("h50"))
B2 = basis(b"J2", 1, 7, H("j2h7"))
FEATURE_ID = bytes(range(16))
SEARCHPOL = pref(b"SEARCHPOL", b"v1", H("searchpol"))
VISPOL = pref(b"VISPOL", b"v1", H("vispol"))
DERPOL = pref(b"DERPOL", b"v1", H("derpol"))

# ---- primitives
put("u8_max", u8(255)); put("u16_max", u16(65535)); put("u32_max", u32(4294967295)); put("u64_max", u64(18446744073709551615))
put("bytestring_abc", bs(b"abc")); put("bytestring_empty", bs(b""))
put("scope_sc1", SC1); put("policy_ref", SEARCHPOL); put("proof_shape", proof(b"T1", b"signer-1", b"statement"))
put("basis_b41", B41); put("basis_vector_41_and_j2", vec([B41, B2])); put("basis_slot_present", slot([B41])); put("basis_slot_absent", slot(None))
put("scope_heads_one", lst([SC1 + bs(b"J1")]))

# ---- identity and operation objects
ENTRY = bs(b"SALIX_R57_ENTRY_PREIMAGE_V1") + u16(1) + FEATURE_ID + bs(b"v1") + bs(b"XAUUSD") + bs(b"H4") + bs(b"subject-1") + H("manifest") + H("graph") + H("program")
put("entry_preimage_v1", ENTRY, binding_hash=sha(ENTRY).hex())
BINDING = (bs(b"SALIX_R57_OPERATION_BINDING_V1") + bs(b"ACCEPT_NEW") + bs(b"OP-1") + bs(b"REQ-1") + bs(b"ORD-1") + bs(b"BLD-1") + bs(b"CLM-1")
           + u64(3) + u64(4) + u64(5) + bs(b"subject-1") + bs(b"XAUUSD/H4/mom3") + H("package"))
OBD = sha(BINDING)
put("operation_binding_v1", BINDING, digest=OBD.hex())
put("operation_binding_v1_no_claim", BINDING.replace(bs(b"CLM-1"), bs(b"")), note="claim_id zero length iff no claim exists yet")

# ---- content request (CCRB) for the three selectors
def ccrb(selector, req, mode, minb):
    return bs(b"SALIX_R57_S2_CONTENT_REQUEST_V1") + u16(1) + selector + req + mode + minb
REQ = u8(2) + lst([SC1]) + SEARCHPOL
SEL_ID = u8(2) + FEATURE_ID + bs(b"v1") + u8(0)
CQ = ccrb(SEL_ID, REQ, u8(1), u8(0)); CRD = sha(CQ)
put("content_request_by_identity", CQ, digest=CRD.hex())
put("content_request_by_ref", ccrb(u8(1) + bs(b"ENTRY-REF-1"), REQ, u8(1), u8(0)))
put("content_request_by_content", ccrb(u8(3) + H("content") + bs(b"content-bytes") + pref(b"SCHEMA", b"v1", H("schema")), REQ, u8(1), u8(0)))
put("content_request_at_basis_with_min", ccrb(SEL_ID, REQ, u8(2) + vec([B41]), u8(1) + vec([B41])))
put("content_request_with_scope_selector", ccrb(u8(2) + FEATURE_ID + bs(b"v1") + u8(1) + SC1, REQ, u8(1), u8(0)))

# ---- visibility
def vis(cls, scopes): return bs(b"SALIX_R57_S2_VISIBILITY_V1") + u16(1) + u8(cls) + VISPOL + lst(scopes)
VIS1 = vis(1, []); VIS2 = vis(2, [SC1]); VIS0 = vis(0, [])
for n, v in (("visibility_full", VIS1), ("visibility_restricted", VIS2), ("visibility_none", VIS0)): put(n, v, digest=sha(v).hex())

# ---- the eight variants (result_bytes = tag + body + slot)
SH = lst([SC1 + bs(b"J1")])
FOUND = u8(1) + bs(b"ENTRY-REF-1") + bs(b"ACTIVE_NAME") + lst([]) + SH + slot([B41])
FOUND_CHAIN = u8(1) + bs(b"ENTRY-REF-1") + bs(b"ACTIVE_NAME") + lst([bs(b"ENTRY-REF-1") + bs(b"ACTIVE_NAME"), bs(b"ENTRY-REF-2") + bs(b"RETIRED")]) + SH + slot([B41])
NEAR = u8(2) + lst([bs(b"ENTRY-REF-3") + bs(b"ACTIVE_NAME") + lst([bs(b"PRICE_BASIS")])]) + slot([B41])
ABSENT = u8(3) + u8(2) + lst([SC2, SC1]) + lst([SC2 + bs(b"J2"), SC1 + bs(b"J1")]) + u8(1) + slot([B41, B2])   # raw-key order: D1 < H4
INCOMP = u8(4) + lst([bs(b"ALL_ERAS_COVERAGE_INCOMPLETE"), bs(b"TOO_MANY_JOURNALS")]) + slot([B41])
CONFL = u8(5) + bs(b"TWO_SURVIVORS") + lst([bs(b"ENTRY-REF-1") + bs(b"ACTIVE_NAME"), bs(b"ENTRY-REF-2") + bs(b"ACTIVE_NAME")]) + slot([B41])
STALE = u8(6) + vec([B50]) + slot([B41])
UNAUTH = u8(7) + slot(None)
UNAVAIL = u8(8) + u8(1) + slot(None)
VARIANTS = (("found", FOUND), ("found_with_chain", FOUND_CHAIN), ("near_match", NEAR), ("absent_complete", ABSENT), ("incomplete", INCOMP), ("conflict", CONFL), ("stale", STALE), ("unauthorized", UNAUTH), ("unavailable", UNAVAIL))
def rd(crd, visd, rb): return sha(bs(b"SALIX_R57_S2_RESULT"), crd, visd, rb)
for n, rb in VARIANTS: put("result_" + n, rb, result_digest_full_visibility=rd(CRD, sha(VIS1), rb).hex())

# ---- delivery envelope, package, digests: FOUND current chain
def envelope(mode, rd_, rid, chal, rctx, visb, rclass, sl, tail=b""):
    return bs(b"SALIX_R57_S2_DELIVERY_V1") + u16(1) + rd_ + bs(rid) + bs(chal) + rctx + bs(visb) + u8(mode) + u8(rclass) + sl + tail
def chain(prefix, rb, visb, sl_bytes, rclass_cur=1, read_class_note=""):
    vd = sha(visb); RD = rd(CRD, vd, rb)
    env = envelope(1, RD, b"R7", b"C" * 16, H("reader"), visb, rclass_cur, sl_bytes)
    pkg = bs(env) + proof(b"DELIVERY", b"responder-1", b"delivery-statement") + u8(0)
    SDD = sha(bs(b"SALIX_R57_S2_DELIVERY_DIGEST"), env)
    att = bs(b"SALIX_R57_S2_ORIGIN_ATTEST_V1") + OBD + SDD
    return dict(RD=RD, env=env, pkg=pkg, SDD=SDD, att=att, vd=vd)
def companion_header(c, tag, rclass):
    return bs(b"SALIX_R57_S2_COMPANION_V1") + u16(1) + OBD + c["RD"] + c["SDD"] + u8(tag) + u8(rclass) + c["vd"]
def evidence_object(c, comp):
    return (bs(b"SALIX_R57_S2_EVIDENCE_V1") + u16(1) + OBD + bs(CQ) + CRD + bs(VISB_CUR) + bs(RB_CUR) + c["RD"] + bs(c["pkg"]) + c["SDD"]
            + bs(c["att"]) + proof(b"ORIGIN", b"origin-signer-1", b"origin-statement") + bs(comp) + sha(comp))

# 1. current FOUND
VISB_CUR, RB_CUR = VIS1, FOUND
c1 = chain("found", FOUND, VIS1, slot([B41]))
body_found_slot = FOUND[1:]
comp1 = companion_header(c1, 1, 1) + body_found_slot + u8(1) + u8(2) + DERPOL   # derived: state_class 1? see below
comp1 = companion_header(c1, 1, 1) + body_found_slot + u8(1) + u8(2) + DERPOL    # state_class 1 LISTED_REGISTRY_CORE, terminal_by_source 2 TERMINAL_UNDETERMINED
put("chain_found_envelope_mode1", c1["env"], result_digest=c1["RD"].hex())
put("chain_found_package_mode1", c1["pkg"], s2_delivery_digest=c1["SDD"].hex())
put("chain_found_origin_attest", c1["att"])
put("chain_found_companion", comp1, report_companion_digest=sha(comp1).hex())
ev1 = evidence_object(c1, comp1)
put("chain_found_evidence_object", ev1, digest=sha(ev1).hex())
# operation evidence (frozen digests)
OPEV = (bs(b"SALIX_R57_OPERATION_EVIDENCE_V1") + OBD + sha(ENTRY) + H("package") + H("report") + H("cert") + H("verif") + H("material") + c1["RD"] + c1["SDD"] + H("lookup") + H("pins"))
put("operation_evidence_v1", OPEV, evidence_digest=sha(OPEV).hex())
put("attempt_evidence_pointer_value", sha(OPEV))
# 5. historical replay of the FOUND chain (mode 2)
tail = OBD + bs(b"R7") + c1["RD"] + c1["SDD"]
env2 = envelope(2, c1["RD"], b"R9", b"D" * 16, H("reader2"), VIS1, 3, slot([B41]), tail)
pkg2 = bs(env2) + proof(b"DELIVERY", b"responder-1", b"replay-delivery-statement") + u8(1) + proof(b"ORIGIN", b"origin-signer-1", b"origin-statement")
put("chain_replay_envelope_mode2", env2, own_digest=sha(bs(b"SALIX_R57_S2_DELIVERY_DIGEST"), env2).hex())
put("chain_replay_package_mode2", pkg2)

# 2. ABSENT_COMPLETE
c2 = chain("absent", ABSENT, VIS1, slot([B41, B2]))
comp2 = companion_header(c2, 3, 1) + ABSENT[1:]
put("chain_absent_envelope", c2["env"], result_digest=c2["RD"].hex()); put("chain_absent_package", c2["pkg"], s2_delivery_digest=c2["SDD"].hex()); put("chain_absent_companion", comp2, report_companion_digest=sha(comp2).hex())
# 3. STALE
c3 = chain("stale", STALE, VIS1, slot([B41]))
comp3 = companion_header(c3, 6, 1) + STALE[1:]
put("chain_stale_envelope", c3["env"], result_digest=c3["RD"].hex()); put("chain_stale_package", c3["pkg"], s2_delivery_digest=c3["SDD"].hex()); put("chain_stale_companion", comp3, report_companion_digest=sha(comp3).hex())
# 4. UNAUTHORIZED (visibility class 0)
c4 = chain("unauth", UNAUTH, VIS0, slot(None))
comp4 = companion_header(c4, 7, 1) + UNAUTH[1:]
put("chain_unauthorized_envelope", c4["env"], result_digest=c4["RD"].hex()); put("chain_unauthorized_package", c4["pkg"], s2_delivery_digest=c4["SDD"].hex()); put("chain_unauthorized_companion", comp4, report_companion_digest=sha(comp4).hex())
# visibility changes the result digest (restricted class, same query/body/slot)
put("result_found_restricted_visibility_digest", sha(VIS2), result_digest=rd(CRD, sha(VIS2), FOUND).hex())

# ---- ORIGIN_ATTEST
put("origin_attest_v1", bs(b"SALIX_R57_S2_ORIGIN_ATTEST_V1") + OBD + c1["SDD"])

# ---- store keys / pointer
F["keys"] = dict(entry_preimage="entry-preimage/" + sha(ENTRY).hex(), operation_evidence="operation-evidence/" + sha(OPEV).hex(),
                 attempt_evidence="attempt-evidence/BLD-1", s2_evidence="s2-evidence/" + OBD.hex())
json.dump(F, sys.stdout, indent=1, sort_keys=True); print()
