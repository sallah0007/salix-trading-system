"""R62 scoped mutation sweep (run ALONE, serially, in an isolated clean copy; mutates source files in place and restores them byte for byte). SIMULATION; synthetic fixtures.
The mutant puts back the `isinstance(w, int)` width check that accepted `True`; the R62 control must kill it by an exact assertion."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r36_status_decoder.py"]
SD = "stage_a/tracker/status_decoder.py"
M = [
    (SD, "all(type(w) is int and w > 0 for w in bf.values())", "all(isinstance(w, int) and w > 0 for w in bf.values())"),
]
def main(): return SH.sweep(M, T, label="r62-exact-widths")
if __name__ == "__main__": sys.exit(main())
