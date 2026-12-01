"""B21 walk gap (gateway/durable_final_store.recover): a LISTED pin or request-binding record whose read-back is absent is an integrity failure (a listing is not a
read; zero/None is never an empty store). The identity-record sibling is already covered; these two survived as author mutants."""
import unittest
from stage_a.errors import IntegrityFailure
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r35_durable_final_store as T35
from .test_boundaries import _entry, _health, I


class Hole(InMemoryObjectStore):
    """Lists every key but cannot read the ones under `hole` (a lost/unreadable record behind a visible listing)."""
    hole = None
    def get(self, k):
        if self.hole and k.startswith(self.hole): return None
        return super().get(k)


class ListedButUnreadable(unittest.TestCase):
    def _world(self):
        raw = Hole(); g = T35.gw(raw, 100); g.resolve_window("req1", T35.W1, _entry(), I, I, 3, 10, _health()); return raw

    def test_positive_control_recover_reads_the_written_world(self):
        raw = self._world(); self.assertEqual(T35.gw(raw, 100).final_store.recover(), 1)

    def test_a_listed_pin_record_that_cannot_be_read_refuses_recovery(self):
        raw = self._world(); self.assertTrue(list(raw.list_prefix("final-resolution/pin/")))
        raw.hole = "final-resolution/pin/"
        with self.assertRaises(IntegrityFailure) as e: T35.gw(raw, 100).final_store.recover()
        self.assertIn("pin record unreadable", str(e.exception))

    def test_a_listed_request_binding_that_cannot_be_read_refuses_recovery(self):
        raw = self._world(); self.assertTrue(list(raw.list_prefix("final-resolution/req/")))
        raw.hole = "final-resolution/req/"
        with self.assertRaises(IntegrityFailure) as e: T35.gw(raw, 100).final_store.recover()
        self.assertIn("request binding unreadable", str(e.exception))
