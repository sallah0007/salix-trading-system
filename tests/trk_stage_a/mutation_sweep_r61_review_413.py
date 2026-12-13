"""R61 scoped mutation sweep (run ALONE, serially, in an isolated clean copy; mutates source files in place and restores them byte for byte). SIMULATION; synthetic fixtures.
Each mutant puts back ONE live-dictionary read of the ownership scan; the R61 race controls must kill it by an exact assertion."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r61_review_of_413.py"]
CRQ, RI = "stage_a/gateway/consumer_request.py", "stage_a/gateway/response_issue.py"
M = [
    (CRQ, "        with self._roles: return dict(self._parent)", "        return self._parent"),
    (RI, "        for pid, st in tuple(self._issued.items()): add(pid, st[3].values())", "        for pid, st in self._issued.items(): add(pid, st[3].values())"),
    (RI, "        for sid, pid in self._r.parent_bindings().items():", "        for sid, pid in self._r._parent.items():"),
    (RI, "        found = {pid for pid, st in tuple(self._issued.items()) if sub_id in st[3].values()}\n        allp =", "        found = {pid for pid, st in self._issued.items() if sub_id in st[3].values()}\n        allp ="),
]
def main(): return SH.sweep(M, T, label="r61-review-413")
if __name__ == "__main__": sys.exit(main())
