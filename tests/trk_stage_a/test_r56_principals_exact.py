"""R56 D2 (decision package: principal / grant evidence; role lookups are documentary): names are EXACT str. EXECUTED before the repair: a str subclass with a forged __eq__/__hash__ obtained tracker-acceptor capabilities and passed the prohibited-merge check; unhashable names raised TypeError instead of a Refusal. No production caller exists (tests only), so LOW. Appoints nobody, defines no principal, clears no gate."""
import pytest
from stage_a.errors import Refusal
from stage_a.security import principals as P
class Evil(str):
    def __eq__(s, o): return True
    def __hash__(s): return hash("tracker-acceptor")
def code(f, *a):
    with pytest.raises(Refusal) as e: f(*a)
    return e.value.code
def test_exact_names_still_work_and_lookalikes_or_unhashables_refuse():
    assert P.capabilities("tracker-verifier") == P.E06["tracker-verifier"] and P.replica_capabilities("acceptance-origin") and P.authorize("tracker-verifier", "READ_CANONICAL") is None
    for bad in (Evil("zzz"), type("S", (str,), {})("tracker-verifier"), [], {}, None, 1, b"tracker-verifier"):
        assert code(P.capabilities, bad) in ("PRINCIPAL_NOT_AN_EXACT_STR",), bad
        assert code(P.replica_capabilities, bad) == "PRINCIPAL_NOT_AN_EXACT_STR"
        assert code(P.authorize, bad, "READ_CANONICAL") == "PRINCIPAL_NOT_AN_EXACT_STR"
        assert code(P.check_no_prohibited_merge, [bad]) == "PRINCIPAL_NOT_AN_EXACT_STR" and code(P.replica_check_no_prohibited_merge, [bad]) == "PRINCIPAL_NOT_AN_EXACT_STR"
    for bad in (Evil("READ_CANONICAL"), [], None, 5): assert code(P.authorize, "tracker-verifier", bad) == "CAPABILITY_NOT_AN_EXACT_STR"
    assert code(P.authorize, "tracker-verifier", "WRITE_HEAD_TRANSITION") == "CAPABILITY_NOT_GRANTED" and code(P.capabilities, "acceptance-origin") == "REPLICA_ONLY_ROLE_NOT_IN_E06"
    assert code(P.check_no_prohibited_merge, ["tracker-acceptor", "tracker-materializer"]) == "PROHIBITED_PRINCIPAL_MERGE"
def test_grant_evidence_scope_is_an_exact_str():
    rec = {f: "x" for f in P.GRANT_EVIDENCE_FIELDS}; rec["role"] = "tracker-verifier"
    assert P.check_grant_evidence_shape(dict(rec)) == rec
    for bad in (Evil("E06"), type("S", (str,), {})("E06"), None, ["E06"]): assert code(P.check_grant_evidence_shape, dict(rec), bad) == "GRANT_EVIDENCE_SCOPE_UNKNOWN", bad
    rec2 = dict(rec, role=Evil("tracker-acceptor")); assert code(P.check_grant_evidence_shape, rec2) == "GRANT_EVIDENCE_FIELD_MISSING"      # a subclass role is not an exact str field value
