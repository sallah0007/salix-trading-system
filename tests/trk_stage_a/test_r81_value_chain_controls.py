"""R81/R82 controls for `sim_value_chain` protections on a STUB payload Core and a STUB snapshot Core, so each protection is the only thing that can refuse: exact sealed-member binding (R82: candidate selected by the SEALED digest/availability/vintage, not by the observation row), payload re-hash, half-open fence. SIMULATION; CODER_AUTHORED_EXECUTION."""
import unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from stage_a.tracker import sim_value_chain as V
from stage_a.storage.byte_primitives import domain_hash

FACTS = {"instrument": "XAUUSD", "timeframe": "H1", "bar_identity": "P1", "source_provider": "p", "raw_source_version": "r", "schema_version": "s"}
def member(payload=b"x=1.0", avail=8, vint=1, key="K", digest=None): return {"key": key, "timeframe": "H1", "vintage": vint, "available_asof": avail, "digest": digest or domain_hash("TRK/PAYLOAD", payload), "schema_version": "s"}
def stub(payload=b"x=1.0", digest=None, extra=0, usable=True, avail=8, vint=1, facts=None):
    f = dict(facts or FACTS); d = digest or domain_hash("TRK/PAYLOAD", payload); cid = TrackerCore._cid(d, avail, vint)
    cands = {cid: {"available_asof": avail, "vintage": vint, "payload_hex": payload.hex(), "digest": d, "facts": f, "cid": cid, "key": "K"}}
    for i in range(extra): cands["z%d" % i] = dict(cands[cid], vintage=99 + i)
    class Core:
        def observation_facts(s, k): return dict(f)
        def observations_for(s, i): return [("K", dict(f), avail, vint)]
        def observation_usable(s, k): return usable
        def candidates(s, k): return dict(cands)
    return Core()
class Hold(unittest.TestCase):
    def code(self, f):
        try: f()
        except Refusal as e: return e.code
    def test_1_the_sealed_member_selects_exactly_its_candidate_and_bytes(self):
        s, cid = V.select_payload(stub(), "K", member()); self.assertEqual((s.payload, s.available_asof, cid), (b"x=1.0", 8, TrackerCore._cid(member()["digest"], 8, 1)))
    def test_2_bytes_that_do_not_hash_to_the_sealed_digest_are_refused(self):
        self.assertEqual(self.code(lambda: V.select_payload(stub(digest="00" * 32), "K", member())), "SIM_SEALED_MEMBER_NOT_IN_PAYLOAD_SOURCE")        # the sealed cid is not held by that source
        s = stub(); other = member(digest=domain_hash("TRK/PAYLOAD", b"x=9.0"))                                                                            # a different store: same labels, other sealed bytes
        self.assertEqual(self.code(lambda: V.select_payload(s, "K", other)), "SIM_SEALED_MEMBER_NOT_IN_PAYLOAD_SOURCE")
    def test_3_a_candidate_whose_bytes_were_swapped_under_its_digest_is_refused(self):                  # M4: the payload re-hash
        class Bad(stub().__class__):
            def candidates(s, k): return {c: dict(v, payload_hex=b"x=9.0".hex()) for c, v in super().candidates(k).items()}
        self.assertEqual(self.code(lambda: V.select_payload(Bad(), "K", member())), "SIM_OBSERVATION_PAYLOAD_DISAGREES_WITH_IDENTITY")
    def test_4_other_candidates_for_the_key_are_never_first_or_newest(self):                              # M5: extra candidates do not change the selected one
        self.assertEqual(V.select_payload(stub(extra=2), "K", member())[0].payload, b"x=1.0")
        self.assertEqual(self.code(lambda: V.select_payload(stub(), "OTHER", member())), "SIM_SEALED_MEMBER_KEY_DIFFERS")
    def test_5_unusable_observation_is_refused(self): self.assertEqual(self.code(lambda: V.select_payload(stub(usable=False), "K", member())), "SIM_OBSERVATION_NOT_USABLE")
    def test_6_the_half_open_fence_is_enforced_in_the_build_independently_of_the_adapter(self):          # M3
        body = {"instrument": "XAUUSD", "query_asof": 9, "fence": 9, "base_seal_hash": "S", "entries": [{"timeframe": "H1", "selection_state": "SELECTED", "parent_id": "K", "parent_available_asof": 8, "vintage": 1, "watermark": 9}]}
        class SC:
            def __init__(s, av): s.av = av
            def resolved_manifest(s, mh): return dict(body, entries=[dict(body["entries"][0], parent_available_asof=s.av)])
            def sealed_snapshot(s, h): return {"members": [member(avail=s.av)]}
        run = lambda av, fence: self.code(lambda: V._build(stub(avail=av), SC(av), "M", instrument="XAUUSD", timeframe="H1", query_asof=fence, fence=fence, decoder=lambda b, f: {"x": 1.0}, rights_port=lambda *a: V.RightsEvidence("ALLOWED", 0, "e"), input_names=("x",)))
        body["query_asof"] = body["fence"] = 9; self.assertIsNone(run(8, 9))
        body["query_asof"] = body["fence"] = 8; self.assertEqual(run(8, 8), "SIM_SELECTED_OBSERVATION_OUTSIDE_SCOPE")
