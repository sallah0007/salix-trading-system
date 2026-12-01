"""B walk gaps across small owning bodies; each refusal survived the FULL suite as an author mutant and is asserted here by exact code with a
same-rig positive control. Supplied TEST inputs only; nothing here defines a source schema, calendar, owner or policy."""
import unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.core import time_family as TF
from stage_a.tracker import evidence_truth as ET, registry_semantics as RS, snapshot_binding as SB
from stage_a import replay as RP
from stage_a.ml.shadow_ledger import ShadowLedger
from . import test_r37_registry_semantics as T37, test_r50_shadow_publication as SP, test_r38_relationship_snapshot as T38


def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None


class TruthAndRegistry(unittest.TestCase):
    def test_verdict_has_no_truthiness(self):
        v = ET.Verdict("VALID", ())
        with self.assertRaises(TypeError): bool(v)
        with self.assertRaises(TypeError): "x" if v else "y"
        self.assertEqual(v.status, "VALID")

    def test_survivor_chain_inputs_and_enrichment_and_mixed_vintage_inputs(self):
        self.assertEqual(RS.resolve_survivor_chain({"a": "b"}, "a")[0], "a")                              # positive control
        self.assertEqual(code(RS.resolve_survivor_chain, ["a"], "a"), "SURVIVOR_INPUT_INVALID")
        self.assertEqual(code(RS.resolve_survivor_chain, {"a": "b"}, 5), "SURVIVOR_INPUT_INVALID")
        T37.man().validate()                                                                              # positive control
        for bad in (["e"], ("e", ""), ("e", 3)):
            self.assertEqual(code(T37.man(external_enrichment_ids=bad).validate), "SNAPSHOT_MANIFEST_FIELD_INVALID", repr(bad))
        m = {"f1": "ORIGINAL_AS_OBSERVED"}
        self.assertEqual(RS.check_mixed_vintage(m, None, None), "ORIGINAL_AS_OBSERVED")                # homogeneous modes resolve to that one mode
        for bad in ({}, {"f1": "BOGUS"}, ["f1"], None):
            self.assertEqual(code(RS.check_mixed_vintage, bad, None, None), "SNAPSHOT_VINTAGE_MODE_UNKNOWN", repr(bad))


class TimeFamilyAndReplay(unittest.TestCase):
    REG = staticmethod(lambda: TF.TimeframeRegistry([("H4", "H1"), ("H1", None)]))

    def test_parent_inputs_must_be_dicts_and_query_asof_must_be_a_non_negative_int(self):
        self.assertEqual(TF.parents_from_segmentation(self.REG(), "H4", {"P": ["a"]}, {"P": ["a"]}, {"P": 1})[0][0], "P")
        for o, a in (([], {}), ({}, []), (None, {})):
            self.assertEqual(code(TF.parents_from_segmentation, self.REG(), "H4", {"P": ["a"]}, o, a), "PARENT_INPUTS_INVALID")
        sv = TF.StreamView((("P", 1, True),), "v", 1)
        self.assertEqual(TF.resolve_snapshot(self.REG(), 10, {"H4": sv}).state, TF.RESOLVED)
        for q in (-1, True, 1.5, "10", None):
            self.assertEqual(code(TF.resolve_snapshot, self.REG(), q, {"H4": sv}), "ASOF_MALFORMED", repr(q))
            # no parent is ever compared, so the per-parent visibility check cannot be what refuses a malformed query_asof
            self.assertEqual(code(TF.resolve_snapshot, self.REG(), q, {"H4": TF.StreamView((), "v", 1)}), "ASOF_MALFORMED", repr(q))

    def test_replay_over_a_tampered_chain_is_an_integrity_failure(self):
        from tracker_component.journal_port import JournalRecord
        j = T38.Rel.__new__(T38.Rel)
        from stage_a.storage.object_store import InMemoryObjectStore
        from stage_a.coordination.object_store_journal import ObjectStoreJournal
        jr = ObjectStoreJournal(InMemoryObjectStore(), "rp56", "w"); jr.acquire_epoch()
        jr.append(jr.head(), "ACCEPTED", {"x": 1}); jr.append(jr.head(), "ACCEPTED", {"x": 2})
        recs = jr.read_from(1)
        bad = [recs[0], JournalRecord(recs[1].seq, "0" * 64, recs[1].kind, recs[1].body_json, recs[1].record_hash)] if hasattr(JournalRecord, "__dataclass_fields__") else None
        self.assertIsNotNone(bad)
        with self.assertRaises(IntegrityFailure): RP.replay("rp56", bad)


class ShadowBodies(unittest.TestCase):
    def test_non_canonical_payload_is_refused_with_its_own_code(self):
        r = SP.Rig(verdicts={"t1": ("PUBLISH", {"p": object()})}); r.p.declare_schedule()
        self.assertEqual(code(r.p.trigger, "k", "t1"), "SHADOW_PAYLOAD_NOT_CANONICAL")
        self.assertEqual(r.sink.commits, [])
        r2 = SP.Rig(); r2.p.declare_schedule(); self.assertEqual(r2.p.trigger("k", "t1"), "PUBLISHED")

    def test_provisional_abstention_after_seal_and_with_a_second_event_id_for_the_same_slot_refuse(self):
        l = ShadowLedger(); l.expect("k", "t1"); l.expect("k", "t2")
        self.assertEqual(l.provisional_abstain("k", "t1", "E1"), "PROVISIONAL")
        self.assertEqual(code(l.provisional_abstain, "k", "t1", "E2"), "SHADOW_EVENT_ID_CONFLICT")          # same slot, different event id
        self.assertEqual(l.provisional_abstain("k", "t1", "E1"), "PROVISIONAL")                            # same id: idempotent
        l.seal("k")
        self.assertEqual(code(l.provisional_abstain, "k", "t2", "E3"), "SHADOW_RETROACTIVE_BACKFILL_PROHIBITED")


class SnapshotMember(unittest.TestCase):
    def test_a_sealed_member_whose_observation_is_not_usable_refuses(self):
        t = T38.Bind("test_manifest_agreeing_with_every_owned_field_binds_and_lists_the_unbound_fields")
        c, out = t._resolved("ORIGINAL_AS_OBSERVED"); mh = out["resolved_manifest_hash"]
        self.assertIsNotNone(SB.bind_snapshot_manifest(c, t._mv(), mh))                                    # positive control
        class NoFacts:
            def __init__(s, c): s._c = c
            def observation_facts(s, k): return None
            def __getattr__(s, n): return getattr(s._c, n)
        self.assertEqual(code(SB.bind_snapshot_manifest, NoFacts(c), t._mv(), mh), "SNAPSHOT_MEMBER_OBSERVATION_NOT_USABLE")
