"""R118 item 10 (removal re-anchor of case 37; SIM; CODER_AUTHORED_EXECUTION). The write-once comparison inside `_record_declared` (`got[0] != data`) STILL PASSED the R115 test when removed, because `_check_declared` repeats the comparison earlier on every path the R115 test drives. It is the only guard when a DIFFERENT record is present at the moment of the write (the race between the check and the put), so this test calls `_record_declared` directly over a stored record that differs and requires the typed hold and NO change to the stored record."""
import unittest
from . import test_r112_recovery as R
from .test_r107_source import code
HELD = 'SIM_SETTLED_PARENT_REGISTERED_REQUEST_DIFFERS_FROM_THE_RECORDED_ONE_HELD'
class Write(unittest.TestCase):
    def test_1_a_different_record_present_at_the_write_is_held_and_never_overwritten_and_the_same_record_is_idempotent(self):
        for k, lab in (('fw', 'published1'), ('ml', 'published1'), ('fw', 'legFW_done')):
            with R.legacy_off():
                env = R.Env(k)
                with env.active():
                    f, sp, box = R.cut(k, env, lab); g = R.reopen(k, env, box, env.sp()); sp2 = g._gate_port.__self__ if hasattr(g, "_gate_port") else sp
                    self.assertIn("settle/declared-request", env.store._d, (k, lab)); same = dict(env.store._d)
                    self.assertIsNone(code(sp2._record_declared, g), (k, lab, "the same record is idempotent")); self.assertEqual(dict(env.store._d), same)
                    old = env.store._d["settle/declared-request"]; env.store._d["settle/declared-request"] = (b'{"different":1}',) + tuple(old[1:]) if isinstance(old, tuple) else b'{"different":1}'; planted = dict(env.store._d)
                    self.assertEqual(code(sp2._record_declared, g), HELD, (k, lab)); self.assertEqual(dict(env.store._d), planted, (k, lab, "nothing is overwritten"))
if __name__ == "__main__": unittest.main()
