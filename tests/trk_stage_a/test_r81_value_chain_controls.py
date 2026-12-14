"""R81 mutation-driven controls for `sim_value_chain` runtime protections that the integrated chain tests did NOT catch when removed (M3 half-open fence, M4 payload re-hash, M5 exact candidate): each is exercised on a STUB Core/adapter so the protection is the only thing that can refuse. SIMULATION; CODER_AUTHORED_EXECUTION."""
import unittest
from stage_a.errors import Refusal
from stage_a.tracker import sim_value_chain as V
from stage_a.storage.byte_primitives import domain_hash

FACTS = {"instrument": "XAUUSD", "timeframe": "H1", "bar_identity": "P1", "source_provider": "p", "raw_source_version": "r", "schema_version": "s"}
def stub(payload=b"x=1.0", digest=None, n=1, facts=None, usable=True, avail=8, vint=1):
    d = digest or domain_hash("TRK/PAYLOAD", payload); f = dict(facts or FACTS)
    cand = {"available_asof": avail, "vintage": vint, "payload_hex": payload.hex(), "digest": d, "facts": f}
    class Core:
        def observation_facts(s, k): return f
        def observations_for(s, i): return [("K", f, avail, vint)]
        def observation_usable(s, k): return usable
        def candidates(s, k): return {str(i): dict(cand) for i in range(n)}
    return Core()
class Hold(unittest.TestCase):
    def code(self, f):
        try: f()
        except Refusal as e: return e.code
    def test_1_a_matching_candidate_selects_exactly_its_bytes(self):
        s = V.select_payload(stub(), "K"); self.assertEqual((s.payload, s.available_asof), (b"x=1.0", 8))
    def test_2_payload_bytes_that_do_not_hash_to_the_recorded_digest_are_refused(self):          # M4
        self.assertEqual(self.code(lambda: V.select_payload(stub(digest="00" * 32), "K")), "SIM_OBSERVATION_PAYLOAD_DISAGREES_WITH_IDENTITY")
    def test_3_zero_or_several_candidates_for_the_observation_row_are_refused_not_first_or_newest(self):   # M5
        for n in (0, 2): self.assertEqual(self.code(lambda: V.select_payload(stub(n=n), "K")), "SIM_OBSERVATION_CANDIDATE_NOT_EXACT", n)
    def test_4_an_unusable_observation_is_refused(self):
        self.assertEqual(self.code(lambda: V.select_payload(stub(usable=False), "K")), "SIM_OBSERVATION_NOT_USABLE")
    def test_5_the_half_open_fence_is_enforced_here_independently_of_the_adapter(self):           # M3: selected.available_asof >= fence is out of scope
        class M: canonical_bar_or_event_identity = "K"; timeframe_watermarks = ()
        class A:
            def resolve(s, **kw): return {"state": "RESOLVED", "manifest": M(), "resolved_manifest_hash": "h"}
        ok = lambda c, fence: self.code(lambda: V.derive_inputs(c, A(), instrument="XAUUSD", timeframe="H1", query_asof=fence, fence=fence, held_inputs={}, decoder=lambda b, f: {"x": 1.0}, rights_port=lambda *a: V.RightsEvidence("ALLOWED", 0, "e"), input_names=("x",)))
        self.assertIsNone(ok(stub(avail=8), 9)); self.assertEqual(ok(stub(avail=8), 8), "SIM_SELECTED_OBSERVATION_OUTSIDE_SCOPE"); self.assertEqual(ok(stub(avail=8), 7), "SIM_SELECTED_OBSERVATION_OUTSIDE_SCOPE")
