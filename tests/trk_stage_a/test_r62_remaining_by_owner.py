"""R62: the remaining-by-owner document is a pure projection of the closure-map CSV and cannot drift. Control: a changed map row changes the projection (the test can fail)."""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import r62_remaining_by_owner as R
DOC = ROOT / "docs/closeout/TRK-STAGE-A-R62-REMAINING-BY-OWNER.md"
def test_the_document_is_exactly_the_projection_of_the_map():
    assert DOC.read_text() == R.render()
def test_every_map_row_is_accounted_for_and_the_projection_reacts_to_a_changed_row():
    rows = R.load(); assert len(rows) == 62 and len({r["row"] for r in rows}) == 62
    text = R.render(rows); assert all(("| %s |" % r["row"]) in text for r in rows if r["lanes_13dec"] == "NO_HOLD_RECORDED")
    changed = [dict(r) for r in rows]; changed[0]["responsible_role"] = "ZZ_CONTROL_ROLE"
    assert R.render(changed) != text and "ZZ_CONTROL_ROLE" in R.render(changed)


def test_manager_rows_include_shared_responsibility_and_keep_table_columns():
    rows = R.load()
    report = R.render(rows)
    manager = report.split("## Rows in the Manager", 1)[1].split("## Rows by responsible", 1)[0]
    expected = {r["row"] for r in rows
                if "MANAGER_ASSURANCE_OR_RECORDING" in r["lanes_13dec"].split("+")
                or r["lanes_13dec"] == "NO_HOLD_RECORDED"}
    assert {line.split("|")[1].strip() for line in manager.splitlines()
            if line.startswith("| ") and line.split("|")[1].strip() not in ("Row", "---")} == expected
    for line in report.splitlines():
        if not line.startswith("| "):
            continue
        if line.startswith("| Row |"):
            width = 5
        elif line.startswith(("| Lane |", "| Caller class at", "| Responsible role")):
            width = 3
        assert line.count("|") == width, line
