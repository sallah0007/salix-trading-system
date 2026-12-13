"""13 Dec 2026 dated per-file receipts for the closure map: runs the row-pointed test files ONCE and records passed/skipped/failed per file. CODER_AUTHORED_EXECUTION; a dated receipt of those files at the recorded runtime head, not a gate and not an acceptance.
Usage: python tools/r57_row_receipts.py <junit.xml> <runtime_head_sha> > tools/r57_row_receipts_13dec.json   (junit from: python -B -m pytest <files> -q -p no:cacheprovider --junitxml=<junit.xml>)"""
import collections, json, sys, xml.etree.ElementTree as ET
def parse(xml):
    out = collections.defaultdict(lambda: {"passed": 0, "skipped": 0, "failed": 0})
    for tc in ET.parse(xml).getroot().iter("testcase"):
        parts = tc.get("classname", "").split("."); k = max(i for i, p in enumerate(parts) if p.startswith("test_") or p.startswith("r5") or p.startswith("fixtures")) if any(p.startswith(("test_", "r5", "fixtures")) for p in parts) else len(parts) - 1
        f = "/".join(parts[:k + 1]) + ".py"
        kind = "failed" if tc.find("failure") is not None or tc.find("error") is not None else "skipped" if tc.find("skipped") is not None else "passed"
        out[f][kind] += 1
    return dict(sorted(out.items()))
if __name__ == "__main__":
    json.dump({"runtime_head": sys.argv[2], "date": "2026-12-13", "command": "python -B -m pytest <row-pointed test files> -q -p no:cacheprovider", "files": parse(sys.argv[1])}, sys.stdout, indent=1, sort_keys=True); print()
