"""R114 S2 (action 12): current validity must reflect the SAME full evidence verify_stored / the gate use; and a malformed closure is a typed hold before any digest."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F
from tests.trk_stage_a.test_r113_v6 import trial, legacy_off


class Validity(unittest.TestCase):
    def test_1_a_changed_run_context_makes_current_false_and_names_why(self):
        def stg(sp, store):
            def st(l):
                if l == 'legML_done':
                    stg.before = sp.validity(); sp.sides['ML']['context']['run'] = 'wrong-run'; stg.mid = sp.validity()
                    try: sp.verify_stored('ML')
                    except Refusal as e: stg.verify = e.code
                    sp.sides['ML']['context']['run'] = stg.orig; stg.restored = sp.validity()      # evaluated INSIDE the active environment (the issuer policy is the run's)
            return st
        def probe(sp, store):
            stg.orig = sp.sides['ML']['context']['run']; return stg(sp, store)
        with legacy_off(): f, sp, store, c = trial('ml', stages=probe, strict=False)
        self.assertTrue(stg.before['ML']['current'])
        self.assertFalse(stg.mid['ML']['current']); self.assertEqual(stg.mid['ML']['why_not_current'], 'SIM_SETTLED_PARENT_DECLARATION_CHANGED_HELD'); self.assertEqual(stg.verify, 'SIM_SETTLED_PARENT_DECLARATION_CHANGED_HELD')
        self.assertTrue(stg.restored['ML']['current'], 'restored'); self.assertIsNone(stg.restored['ML']['why_not_current'])

    def test_2_a_malformed_closure_is_a_typed_hold_never_an_attribute_error(self):
        for bad in ({b'k': ('other',)}, {}, {'k': (b'x',)}, {b'k': 'x'}, [b'k'], {b'k': (1,)}):
            with self.assertRaises(Refusal) as cm: F.Feed.closure_digest(bad)
            self.assertEqual(cm.exception.code, 'SIM_FEED_FAILED_CLOSURE_MALFORMED_HELD')
        self.assertIsNone(F.Feed.closure_digest(None)); self.assertEqual(len(F.Feed.closure_digest({b'k': (b'x',)})), 64)
