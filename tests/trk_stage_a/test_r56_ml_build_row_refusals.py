"""TR-14 walk gaps: ml.receiver.build_row refusals that survived the full suite as author mutants (code assertions, each with a
positive control through the same rig). Simulated Gateway fixtures; not qualified delivery."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.ml import receiver as ML
from .test_boundaries import _entry, _gw, _health, I, J, R, NONE_


def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    return None


def row(entries, outs, gw, mode="ORIGINAL_AS_OBSERVED", **k):
    return ML.build_row("r", R("gen"), entries, outs, gw, mode, NONE_, lambda o: NONE_, allow_unverified_hash=True, **k)


class BuildRowRefusals(unittest.TestCase):
    def test_duplicate_dependency_refused_with_positive_control(self):
        gw = _gw(); e = _entry(opt=True, fid=J); o = gw.resolve("o", e, I, I, 3, 10, _health())
        self.assertTrue(row([e], [o], gw).included)
        self.assertEqual(code(row, [e, e], [o, o], gw), "DUPLICATE_DEPENDENCY")

    def test_binding_for_a_different_dependency_version_refused(self):
        gw = _gw(); e = _entry(); b = gw.resolve("b", e, I, I, 3, 10, _health())
        self.assertIsInstance(b, G.Binding); self.assertTrue(row([e], [b], gw).included)
        self.assertEqual(code(row, [_entry(ver="f2")], [b], gw), "WRONG_VERSION")

    def test_vintage_mode_substitution_refused(self):
        gw = _gw(); e = _entry(); b = gw.resolve("b", e, I, I, 3, 10, _health())
        self.assertTrue(row([e], [b], gw, "ORIGINAL_AS_OBSERVED").included)
        self.assertEqual(code(row, [e], [b], gw, "POINT_IN_TIME_CORRECTED"), "VINTAGE_MODE_MIXED_OR_SUBSTITUTED")

    def test_optional_non_delivery_is_not_silently_absent(self):
        gw = _gw(); e = _entry(opt=True)
        nd = gw.resolve("n", e, I, I, 3, 101, _health())        # fence beyond the 100 watermark: issued STALE_WATERMARK non-delivery
        self.assertIsInstance(nd, G.NonDeliveryResolution)
        self.assertEqual(code(row, [e], [nd], gw), "OPTIONAL_NON_DELIVERY")
        ok = gw.resolve("a", _entry(opt=True, fid=J), I, I, 3, 10, _health())      # same-rig positive: the governed absence rule resolves to AbsenceApplied
        self.assertTrue(row([_entry(opt=True, fid=J)], [ok], gw).included)


if __name__ == "__main__": unittest.main()
