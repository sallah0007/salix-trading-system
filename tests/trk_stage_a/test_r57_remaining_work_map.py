"""R57 remaining-work map: every one of the 62 trace rows appears exactly once in the map's row index, and the trace's
remaining-action ledger is exactly what the rows' own Disposition cells imply (D10/B16 are no longer mislabelled)."""
import re, unittest
from pathlib import Path

D = Path(__file__).resolve().parents[2] / "docs" / "closeout"
TRACE = (D / "TRK-STAGE-A-R57-FINISH-TRACE.md").read_text()
MAP = (D / "TRK-STAGE-A-R57-REMAINING-WORK-MAP.md").read_text()
ROW = re.compile(r"\| [A-Z]")


def trace_rows():
    out = []
    for l in TRACE.split("\n"):
        if ROW.match(l) and not l.startswith("| Row"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            out.append((c[0], c[2], c[4]))
    return out


class Map(unittest.TestCase):
    def test_every_row_appears_exactly_once_in_the_index(self):
        idx = MAP[MAP.index("## Row index"):]
        ids = re.findall(r"(?<![A-Za-z0-9-])((?:[A-Z]\d{2}|D\d{1,2}'?|A07-\d|TR-\d{2})) [A-Z][;.]", idx)
        rows = [r for r, _, _ in trace_rows()]
        self.assertEqual(len(rows), 62)
        self.assertEqual(sorted(ids), sorted(rows))

    def test_ledger_matches_the_row_dispositions(self):
        led = TRACE[TRACE.index("## Remaining-action ledger"):TRACE.index("## Source verification")]
        listed = {}
        for l in led.split("\n"):
            m = re.match(r"- ([A-Z_]+) \| .*?: (.*)$", l)
            if m:
                for r in m.group(2).split(", "): listed.setdefault(r, set()).add(m.group(1))
        for r, d, _ in trace_rows():
            if d in ("VERIFIED_AT_SCOPE", "FIXED_THIS_PASS"): self.assertNotIn(r, listed, r)
            else: self.assertEqual(listed.get(r), {d}, (r, d, listed.get(r)))
        self.assertEqual(listed["D10"], {"OPEN_SEMANTIC_GAPS_PORTS_ONLY"}); self.assertEqual(listed["B16"], {"SOURCE_DEFERRED_DECISION_REQUIRED"})


if __name__ == "__main__": unittest.main()
