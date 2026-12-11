"""R57 Segment D mutation sweep (Coder-derived local check, not independent validation): every mutant of the terminal-order guards must make the R48/R57 lifecycle tests fail.
Usage: python tests/trk_stage_a/mutation_sweep_r57_terminal.py"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; C = ROOT / "tracker_component" / "claims.py"; L = ROOT / "tracker_component" / "lifecycle.py"
T = ["tests/trk_stage_a/test_r48_replica_lifecycle.py", "tests/trk_stage_a/test_r57_terminal_order_semantics.py"]
M = [
 (C, 'if self._order_audit_only(order_id):\n                raise Refusal("ORDER_TERMINAL_AUDIT_ONLY"', 'if False:\n                raise Refusal("ORDER_TERMINAL_AUDIT_ONLY"'),
 (C, 'if self._order_final(c["order_id"]):\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION"', 'if False:\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION"'),
 (C, 'FINAL = frozenset({"ACCEPT_FOR_REGISTRY", "REUSE_EXISTING"})', 'FINAL = frozenset({"ACCEPT_FOR_REGISTRY"})'),
 (C, 'return any(d["verdict"] in FINAL and (self._p.attempts.get(d["build_id"]) or {}).get("order_id") == order_id', 'return any(d["verdict"] in FINAL and (self._p.attempts.get(d["build_id"]) or {}).get("order_id") is not None'),
 (C, 'return any(c["order_id"] == order_id and c["state"] == "CONSUMED" for c in self._p.claims.values())', 'return self._order_final(order_id) or any(c["order_id"] == order_id and c["state"] == "CONSUMED" for c in self._p.claims.values())'),
 (L, 'if oid in self._p.revoked or self._order_audit_only(oid)', 'if oid in self._p.revoked or self._order_terminal(oid)'),
 (L, 'if c["state"] != "BOUND" or self._order_audit_only(oid)', 'if c["state"] != "BOUND" or self._order_terminal(oid)'),
 (L, 'if st == "CONSUMED" or self._order_final(old_order):', 'if st == "CONSUMED":'),
 (L, 'if self._order_final(order_id):\n            raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", order_id)      # R7 s5', 'if False:\n            raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", order_id)      # R7 s5'),
 (L, 'if self._order_final(a["order_id"]):\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # a final effect', 'if False:\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # a final effect'),
 (L, 'if self._order_final(a["order_id"]):\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # a review', 'if False:\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # a review'),
 (L, 'if self._order_final(a["order_id"]):\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # no new report', 'if False:\n                raise Refusal("ORDER_TERMINAL_FINAL_DISPOSITION", a["order_id"])      # no new report'),
]
bad = []
for i, (f, a, b) in enumerate(M, 1):
    src = f.read_text()
    if src.count(a) != 1: print("mutant", i, "PATTERN NOT UNIQUE/PRESENT"); bad.append(i); continue
    try:
        f.write_text(src.replace(a, b, 1))
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x"] + T, cwd=ROOT, capture_output=True, text=True)
        killed = r.returncode != 0
    finally:
        f.write_text(src)
    print("mutant", i, "KILLED" if killed else "SURVIVED")
    if not killed: bad.append(i)
print("survivors/missing:", len(bad), bad)
sys.exit(1 if bad else 0)
