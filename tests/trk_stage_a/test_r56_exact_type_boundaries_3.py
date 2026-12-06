"""R56 s30: ordering gates compared with `!=` must not be satisfiable by a str subclass whose __ne__ answers False (ops.rehearsal MigrationPlan / RollbackRun). Synthetic only."""
import unittest
from stage_a.errors import Refusal
from stage_a.ops import rehearsal as R

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None

class Always(str):
    def __ne__(self, o): return False
    def __eq__(self, o): return True
    __hash__ = str.__hash__
class Ev(str): pass

class Rehearsal(unittest.TestCase):
    def test_in_order_phase_and_action_still_record(self):
        m = R.MigrationPlan(); m.record_phase(R.PHASES[0], "ev"); self.assertEqual(m.completed(), ((R.PHASES[0], "ev"),))
        r = R.RollbackRun(); r.record(R.ROLLBACK[0], "ev"); self.assertEqual(len(r.completed()), 1)
    def test_forged_out_of_order_phase_or_action_is_refused(self):
        m = R.MigrationPlan(); self.assertEqual(code(m.record_phase, Always(R.PHASES[-1]), "ev"), "MIGRATION_PHASE_OUT_OF_ORDER"); self.assertEqual(m.completed(), ())
        r = R.RollbackRun(); self.assertEqual(code(r.record, Always(R.ROLLBACK[1]), "ev"), "ROLLBACK_ACTION_OUT_OF_ORDER"); self.assertEqual(r.completed(), ())
    def test_subclass_evidence_ref_is_not_evidence(self):
        m = R.MigrationPlan(); self.assertEqual(code(m.record_phase, R.PHASES[0], Ev("e")), "MIGRATION_PHASE_EVIDENCE_MISSING")
        r = R.RollbackRun(); self.assertEqual(code(r.record, R.ROLLBACK[0], Ev("e")), "ROLLBACK_EVIDENCE_MISSING")
