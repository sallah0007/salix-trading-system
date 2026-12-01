"""B19/B20/B11 walk gaps: constructor/input/foreign-record/contention refusals in research_lineage, evidence_resolver and status_emitter that survived
as author mutants over their owning test files. Supplied TEST journals/paths; nothing here defines a source rule."""
import dataclasses, unittest
from tracker_component.journal_port import HeadMismatch
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker.research_lineage import ResearchLineage, MAX_CAS_ATTEMPTS
from stage_a.tracker.evidence_resolver import JournalEvidenceStore
from stage_a.tracker.status_emitter import StatusEmitter
from . import test_r37_sim_publication_path as SPP, test_r50_status_emitter as SE


def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None


def J(ns="w56"):
    j = ObjectStoreJournal(InMemoryObjectStore(), ns, "w"); j.acquire_epoch(); return j


class Lineage(unittest.TestCase):
    def test_blank_family_or_battery_refused_and_foreign_record_kind_refuses_replay(self):
        l = ResearchLineage(J()); self.assertIsNotNone(l.register_battery("F", "B"))                     # positive control
        for f, b in (("", "B"), ("F", ""), (None, "B"), ("F", 3)):
            self.assertEqual(code(l.register_battery, f, b), "LINEAGE_INPUT_INVALID", (f, b))
        l._j.append(l._j.head(), "SOMETHING_ELSE", {"x": 1})
        self.assertEqual(code(l.register_battery, "F", "B2"), "LINEAGE_UNKNOWN_RECORD_KIND")
        self.assertEqual(code(l.multiplicity_facts, "F", "B"), "LINEAGE_UNKNOWN_RECORD_KIND")

    def test_persistent_head_mismatch_exhausts_the_bounded_attempts_and_lands_nothing(self):
        j = J()
        class Racy:
            calls = 0
            def append(s, head, kind, body): s.calls += 1; raise HeadMismatch(head, j.head())
            def __getattr__(s, n): return getattr(j, n)
        r = Racy(); l = ResearchLineage(r)
        self.assertEqual(code(l.register_battery, "F", "B"), "LINEAGE_COMMIT_CONTENTION_UNKNOWN")
        self.assertEqual(r.calls, MAX_CAS_ATTEMPTS); self.assertEqual(j.head().seq, 0)


class Constructors(unittest.TestCase):
    def test_evidence_store_id_must_be_a_non_empty_string(self):
        JournalEvidenceStore(J(), "store-1")                                                            # positive control
        for bad in ("", None, 5):
            self.assertEqual(code(JournalEvidenceStore, J(), bad), "EVIDENCE_STORE_ID_INVALID", repr(bad))

    def test_status_emitter_needs_the_real_simulation_path_and_a_committed_lifecycle_record(self):
        rig, fk, fj, path, body = SPP.build()
        self.assertEqual(code(StatusEmitter, object()), "STATUS_EMITTER_PATH_INVALID")
        self.assertEqual(code(StatusEmitter, None), "STATUS_EMITTER_PATH_INVALID")
        em = StatusEmitter(path, kind_to_token=SE.MAP)
        other = dataclasses.replace(fk, feature_version="99")
        before = path._sj.head()
        self.assertEqual(code(em.emit, other, SPP.supplied(), **SE.kw()), "STATUS_EMIT_NO_COMMITTED_LIFECYCLE_RECORD")
        self.assertEqual(path._sj.head(), before)                                                       # nothing written
        self.assertIsNotNone(em.emit(fk, SPP.supplied(), **SE.kw()))                                   # the committed feature emits
