"""B09 walk gaps (tracker/version_diff, tracker/relationship_store): refusals that survived the FULL suite as author mutants.
Supplied test schema/content; no source schema or owner is implied."""
import unittest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker import version_diff as VD, relationship_store as RS
from .test_r37_version_diff import S, BASE


def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None


def store(content=None):
    j = ObjectStoreJournal(InMemoryObjectStore(), "rel56", "w"); j.acquire_epoch()
    C = content if content is not None else {"F@1": dict(BASE), "F@2": dict(BASE, source_path="p2")}
    return j, RS.RelationshipStore(j, lambda x: x in C, schema=S, content_of=C.get), C


class VersionDiffGaps(unittest.TestCase):
    def test_non_schema_and_non_dict_content_are_schema_mismatch_with_positive_control(self):
        self.assertEqual(VD.compute(S, "F@1", BASE, "F@2", BASE).state, VD.COMPUTED)
        self.assertEqual(code(VD.compute, "not-a-schema", "F@1", BASE, "F@2", BASE), "SCHEMA_MISMATCH")
        self.assertEqual(code(VD.compute, VD.DiffSchema("", S.admitted, S.pairs), "F@1", BASE, "F@2", BASE), "SCHEMA_MISMATCH")
        self.assertEqual(code(VD.compute, S, "F@1", ["x"], "F@2", BASE), "SCHEMA_MISMATCH")
        self.assertEqual(code(VD.compute, S, "F@1", BASE, "F@2", None), "SCHEMA_MISMATCH")

    def test_ledger_refuses_a_non_relationship(self):
        L = VD.RelationshipLedger()
        self.assertEqual(code(L.append, {"predecessor": "a"}), "RELATIONSHIP_MALFORMED")
        self.assertEqual(code(L.append, None), "RELATIONSHIP_MALFORMED")


class RelationshipStoreGaps(unittest.TestCase):
    def test_non_callable_content_source_refused(self):
        j, _, _ = store()
        self.assertEqual(code(RS.RelationshipStore, j, lambda x: True, schema=S, content_of={"F@1": BASE}), "RELATIONSHIP_CONTENT_SOURCE_INVALID")

    def test_store_refuses_non_relationship_and_foreign_record_kind(self):
        j, st, C = store()
        self.assertEqual(code(st.append, {"predecessor": "F@1"}), "RELATIONSHIP_MALFORMED")
        st.append(VD.compute(S, "F@1", C["F@1"], "F@2", C["F@2"]))                              # positive control
        j.append(j.head(), "SOMETHING_ELSE", {"predecessor": "F@1"})
        self.assertEqual(code(st.successor_reference, "F@1", "F@2", "DS1"), "RELATIONSHIP_UNKNOWN_RECORD_KIND")

    def test_recorded_relationship_is_immutable_when_owning_content_later_changes(self):
        j, st, C = store()
        st.append(VD.compute(S, "F@1", C["F@1"], "F@2", C["F@2"]))
        C["F@2"] = dict(BASE, instrument_set="E")                                                  # the owner's content moved: a differing record for the same key
        self.assertEqual(code(st.append, VD.compute(S, "F@1", C["F@1"], "F@2", C["F@2"])), "RELATIONSHIP_IMMUTABLE_PER_SCHEMA_VERSION")
        self.assertEqual(j.head().seq, 1)
