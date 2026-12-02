"""R56 Root273 sweep (V0.38 clauses 108-141 / one immutable final outcome per identity, same-identity replay, no late rewrite): `FinalResolutionIdentity` fields accepted any object, so an identity built from a str subclass with a forged __eq__/__hash__ collapsed a SECOND window onto the first window's final outcome (reproduced: resolve returned OUT-W1 for the W2 request, evaluations == 1) and a non-str field was accepted. Exact types now refuse at construction and at `resolve`. Affected owning bodies: the in-memory and durable stores. Candidate plumbing only; the D12' trigger, E09 carrier/codec and real provider atomicity stay held. No role, gate or qualification change."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway.v038 import FinalResolutionIdentity as FI, FinalResolutionStore as FS
from stage_a.gateway.durable_final_store import DurableFinalResolutionStore as DS
from stage_a.storage.object_store import InMemoryObjectStore

class F(str):
    def __eq__(s, o): return True
    __hash__ = lambda s: hash("W1")
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
EXACT = "FINAL_RESOLUTION_IDENTITY_FIELD_NOT_EXACT_STR"

class Identity(unittest.TestCase):
    def test_non_exact_fields_are_refused_at_construction_and_the_optional_binding_stays_optional(self):
        for bad in (("ML", "B1", "SC", F("W2")), (F("ML"), "B1", "SC", "W1"), ("ML", "B1", 5, "W1"), (b"ML", "B1", "SC", "W1"), ("ML", b"B1", "SC", "W1")):
            self.assertEqual(code(FI, *bad), EXACT, bad)
        self.assertEqual(FI("FW", None, "SC", "W1").manifest_or_dataset_binding_id, None)
    def test_a_forged_identity_can_no_longer_collapse_a_second_window_onto_the_first_final_outcome_on_either_store(self):
        for mk in (FS, lambda: DS(InMemoryObjectStore())):
            st = mk(); a = FI("ML", "B1", "SC", "W1"); self.assertEqual(st.resolve("r1", a, lambda: "OUT-W1"), "OUT-W1")
            self.assertEqual(code(FI, "ML", "B1", "SC", F("W2")), EXACT)
            self.assertEqual(st.resolve("r2", FI("ML", "B1", "SC", "W2"), lambda: "OUT-W2"), "OUT-W2"); self.assertEqual(st.evaluations, 2)         # the genuine second window is its own identity
    def test_same_identity_replay_and_no_late_rewrite_still_hold_and_a_forged_request_id_or_identity_is_refused_at_resolve(self):
        for mk in (FS, lambda: DS(InMemoryObjectStore())):
            st = mk(); a = FI("ML", "B1", "SC", "W1"); st.resolve("r1", a, lambda: "OUT-1"); n = st.evaluations
            self.assertEqual(st.resolve("r1b", a, lambda: "OTHER"), "OUT-1"); self.assertEqual(st.evaluations, n)                                       # replay, no re-evaluation, no rewrite
            self.assertEqual(code(st.resolve, F("r9"), a, lambda: "X"), "FINAL_RESOLUTION_INPUT_NOT_EXACT"); self.assertEqual(code(st.resolve, "r9", object(), lambda: "X"), "FINAL_RESOLUTION_INPUT_NOT_EXACT")
            self.assertEqual(st.evaluations, n)
    def test_durable_recovery_replays_the_original_outcome_without_evaluating(self):
        o = InMemoryObjectStore(); st = DS(o); a = FI("ML", "B1", "SC", "W1"); st.resolve("r1", a, lambda: "OUT-1")
        st2 = DS(o); self.assertEqual(st2.recover(), 1); self.assertEqual(st2.resolve("r1", a, lambda: "OTHER"), "OUT-1"); self.assertEqual(st2.evaluations, 0)
if __name__ == "__main__": unittest.main()
