"""R63: the decision packet is consistent with the closure map and the committed view equals the generated one. Controls prove the checker can fail."""
import copy, pathlib, subprocess, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import r63_decision_packet as P
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R63-DECISION-PACKET.md"
class T(unittest.TestCase):
    def test_packet_consistent_with_map(self): self.assertEqual(P.check(), [])
    def test_committed_doc_equals_generated(self): self.assertEqual(DOC.read_text(), P.render())
    def test_every_row_accounted_exactly(self):
        rows = {r["row"] for r in P.load()}; got = {x for g in P.GROUPS for x in g["rows"]} | set(P.NO_INPUT)
        self.assertEqual(rows, got)
    def test_missing_row_is_detected(self):
        g = tuple(dict(x, rows=tuple(r for r in x["rows"] if r != "B05")) for x in P.GROUPS)
        self.assertEqual(P.check(groups=g), [])  # B05 is NO_INPUT, not grouped: removal must not matter
        g2 = tuple(dict(x, rows=tuple(r for r in x["rows"] if r != "D8")) for x in P.GROUPS)
        self.assertIn("ROW_NOT_ACCOUNTED D8", P.check(groups=g2))
    def test_unknown_row_and_wrong_kind_detected(self):
        g = (dict(P.GROUPS[0], rows=P.GROUPS[0]["rows"] + ("ZZ9",)),) + P.GROUPS[1:]
        self.assertTrue(any(p.startswith("UNKNOWN_ROW ZZ9") for p in P.check(groups=g)))
        g = tuple(dict(x, kind="MANAGER") if x["id"] == "DG-16" else x for x in P.GROUPS)
        self.assertTrue(any(p.startswith("LANE_NOT_COVERED B22") for p in P.check(groups=g)))
    def test_no_input_row_grouped_is_detected(self):
        g = (dict(P.GROUPS[0], rows=P.GROUPS[0]["rows"] + ("B05",)),) + P.GROUPS[1:]
        self.assertIn("NO_INPUT_ROW_ALSO_GROUPED B05", P.check(groups=g))
class NoHold(unittest.TestCase):
    def test_evidence_files_exist(self): self.assertEqual(P.check_no_hold_evidence(), [])
    def test_missing_file_row_set_and_text_are_detected(self):
        e = dict(P.NO_HOLD_EVIDENCE); e["D9"] = dict(e["D9"], tests=("tests/nope.py",)); self.assertTrue(any(p.startswith("MISSING_FILE D9") for p in P.check_no_hold_evidence(evidence=e)))
        e = dict(P.NO_HOLD_EVIDENCE); e.pop("B05"); self.assertTrue(any(p.startswith("NO_HOLD_EVIDENCE_ROWS_DIFFER") for p in P.check_no_hold_evidence(evidence=e)))
        e = dict(P.NO_HOLD_EVIDENCE); e["D12"] = dict(e["D12"], finding=""); self.assertIn("EVIDENCE_TEXT_MISSING D12", P.check_no_hold_evidence(evidence=e))
class Mutations(unittest.TestCase):
    """R64: the Manager's reproduced false negatives, plus the rest of the checker's contract. Each mutation must be DETECTED."""
    def has(self, prefix, **kw): self.assertTrue(any(p.startswith(prefix) for p in P.check(**kw)), (prefix, P.check(**kw)[:3]))
    def test_duplicate_map_row(self): rows = P.load(); self.has("MAP_DUPLICATE_ROWS", rows=rows + rows[:1])
    def test_duplicate_group(self): self.has("GROUP_IDS_NOT_UNIQUE_STRINGS", groups=P.GROUPS + P.GROUPS[:1])
    def test_b05_lane_flipped_to_owner(self):
        rows = [dict(r, lanes_13dec="OWNER_POLICY_OR_APPOINTMENT") if r["row"] == "B05" else r for r in P.load()]
        self.has("NO_INPUT_SET_DIFFERS_FROM_MAP", rows=rows); self.has("NO_INPUT_ROW_ALSO_GROUPED", rows=rows, groups=tuple(dict(g, rows=g["rows"] + ("B05",)) if g["kind"] == "OWNER" else g for g in P.GROUPS))
    def test_map_not_equal_to_queue(self):
        self.has("MAP_NOT_THE_QUEUE", rows=P.load()[:-1]); self.has("MAP_NOT_THE_QUEUE", rows=P.load() + [dict(P.load()[0], row="ZZ-1")])
        q = P.queue_ids(); self.assertEqual(len(q), 62); self.assertNotIn("Link", q); self.assertEqual(set(q), {r["row"] for r in P.load()})
    def test_malformed_rows_and_types(self):
        self.assertEqual(P.check(rows=[{"row": 1, "lanes_13dec": "x"}]), ["MAP_ROWS_MALFORMED"]); self.assertEqual(P.check(rows="x"), ["MAP_ROWS_MALFORMED"])
        self.has("NO_INPUT_MALFORMED", no_input=list(P.NO_INPUT)); self.has("NO_INPUT_MALFORMED", no_input=P.NO_INPUT + (P.NO_INPUT[0],))
    def test_group_duplicate_row_and_wrong_type(self):
        g0 = P.GROUPS[0]; self.has("GROUP_DUPLICATE_ROWS", groups=(dict(g0, rows=g0["rows"] + g0["rows"][:1]),) + P.GROUPS[1:]); self.has("GROUP_ROWS_MALFORMED", groups=(dict(g0, rows=list(g0["rows"])),) + P.GROUPS[1:])
    def test_unjustified_overlap_is_detected(self):
        self.has("UNJUSTIFIED_MEMBERSHIP", groups=tuple(dict(g, rows=g["rows"] + ("B06",)) if g["id"] == "DG-16" else g for g in P.GROUPS))      # B06 has no owner lane
    def test_missing_owner_parts_and_fields(self):
        for k, v in (("owner", ""), ("owner", None), ("parts", ()), ("parts", ("a", "a")), ("question", ""), ("kind", "NOPE")):
            g = tuple(dict(x, **{k: v}) if x["id"] == "DG-01" else x for x in P.GROUPS); self.assertTrue(P.check(groups=g), (k, v))
    def test_a_lane_nobody_covers_is_detected(self):
        self.has("LANE_NOT_COVERED", groups=tuple(dict(g, rows=tuple(x for x in g["rows"] if x != "D1")) if g["id"] == "DG-16" else g for g in P.GROUPS))
    def test_unknown_lane_is_detected(self): self.has("LANE_UNKNOWN", rows=[dict(r, lanes_13dec=r["lanes_13dec"] + "+BOGUS") if r["row"] == "B01" else r for r in P.load()])
    def test_kind_counts_and_parts_are_what_the_document_says(self):
        import collections; c = collections.Counter(g["kind"] for g in P.GROUPS); self.assertEqual((c["SPEC"], c["MANAGER"], c["OWNER"], c["EXTERNAL"]), (14, 2, 1, 1)); self.assertEqual(len(P.GROUPS), 18)
        t = P.render(); self.assertIn("| SPEC | 14 |", t); self.assertIn("| MANAGER | 2 |", t); self.assertIn("does NOT close a row", t); self.assertIn("whole-Drive currentness is not claimed", t)
if __name__ == "__main__": unittest.main()
