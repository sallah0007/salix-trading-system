"""R57 WS1 mutation sweep (Coder-derived local check, not independent validation): every mutant of the WS1 guards must make the R48/R57 lifecycle tests fail.
Usage: python tests/trk_stage_a/mutation_sweep_r57_ws1.py"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; C = ROOT / "tracker_component" / "claims.py"; L = ROOT / "tracker_component" / "lifecycle.py"; G = ROOT / "stage_a" / "composer" / "build_gate.py"
T = ["tests/trk_stage_a/test_r48_replica_lifecycle.py", "tests/trk_stage_a/test_r57_terminal_order_semantics.py", "tests/trk_stage_a/test_r57_ws1_lifecycle_sweep.py"]
M = [
 (C, 'if self._review_pending(c["order_id"]) is not None:', 'if False:'),
 (C, 'if pid == exclude_package or not ds or ds[0]["build_id"] not in live:', 'if pid == exclude_package or not ds:'),
 (C, 'a["order_id"] == order_id and a["state"] == "ADMITTED"}', 'a["order_id"] == order_id}'),
 (C, 'if ds[-1]["verdict"] == "REVIEW_REQUIRED" and (pid, ds[-1]["report_hash"]) not in self._p.reviews:', 'if ds[-1]["verdict"] == "REVIEW_REQUIRED":'),
 (C, 'if pid == exclude_package or', 'if False or'),
 (L, 'pending = self._review_pending(a["order_id"], exclude_package=package_id)', 'pending = None'),
 (L, 'if verdict in FINAL:\n                pending', 'if False:\n                pending'),
 (L, 'self._check_package_relation(a, order_id, claim_id, creation_request_id)\n            self._verify_order(a["order_id"], None, head.seq)\n            if self._final', 'self._verify_order(a["order_id"], None, head.seq)\n            if self._final'),
 (L, 'self._check_package_relation(a, order_id, claim_id, creation_request_id)\n            self._verify_order(a["order_id"], None, head.seq)\n            c = ', 'self._verify_order(a["order_id"], None, head.seq)\n            c = '),
 (L, 'if (order_id, claim_id, creation_request_id) != (a["order_id"], a["claim_id"], a["creation_request_id"]):', 'if (order_id, claim_id) != (a["order_id"], a["claim_id"]):'),
 (L, 'if (order_id, claim_id, creation_request_id) != (a["order_id"], a["claim_id"], a["creation_request_id"]):', 'if (order_id, creation_request_id) != (a["order_id"], a["creation_request_id"]):'),
 (L, 'if (order_id, claim_id, creation_request_id) != (a["order_id"], a["claim_id"], a["creation_request_id"]):', 'if (claim_id, creation_request_id) != (a["claim_id"], a["creation_request_id"]):'),
 (L, 'if pid != package_id and any(d["report_id"] == report_id for d in dd):', 'if False:'),
 (L, 'if pid != package_id and any(d["report_hash"] == report_hash for d in dd):', 'if False:'),
 (L, 'c = self._p.claims.get(a["claim_id"])\n            if c is None or c["state"] != "BOUND":\n                raise Refusal("CLAIM_NOT_BOUND", None if c is None else c["state"])      # R7 s5', 'c = None'),
 (L, 'raise Refusal("CLAIM_NOT_BOUND", None if c is None else c["state"])      # R7 s3/s5: a fenced', 'pass      # R7 s3/s5: a fenced'),
 (L, '            self._verify_order(a["order_id"], None, head.seq)\n            return ATTEMPT_REJECTED', '            return ATTEMPT_REJECTED'),
 (L, 'if c is None or c["state"] != "BOUND" or self._order_final(a["order_id"]):\n            return "FENCED"', 'if c is None or c["state"] != "BOUND":\n            return "FENCED"'),
 (L, 'if c is None or c["state"] != "BOUND" or self._order_final(a["order_id"]):\n            return "FENCED"', 'if c is None or self._order_final(a["order_id"]):\n            return "FENCED"'),
 (L, '        except Refusal:\n            return "FENCED"\n        return "ADMITTED"', '        except Refusal:\n            return "ADMITTED"\n        return "ADMITTED"'),
 (L, 'if a["state"] != "ADMITTED":\n            return a["state"]', 'if False:\n            return a["state"]'),
 (C, 'if self._order_closed(order_id):\n                raise Refusal("ORDER_TERMINAL_CLOSED", order_id)', 'if False:\n                raise Refusal("ORDER_TERMINAL_CLOSED", order_id)'),
 (C, 'return any(c["state"] == "RELEASED" for c in cs) and not any(c["state"] == "BOUND" for c in cs)', 'return any(c["state"] == "RELEASED" for c in cs)'),
 (C, 'return any(c["state"] == "RELEASED" for c in cs) and not any(c["state"] == "BOUND" for c in cs)', 'return not any(c["state"] == "BOUND" for c in cs)'),
 (C, 'return "CLOSED" if self._order_closed(order_id) else "OPEN"', 'return "OPEN"'),
 (C, 'if self._order_audit_only(order_id):\n            return "ACCEPTED"', 'if False:\n            return "ACCEPTED"'),
 (C, 'if order_id in self._p.revoked:\n            return "REVOKED"', 'if False:\n            return "REVOKED"'),
 (L, 'or self._order_audit_only(oid) or self._order_closed(oid) or not self._order_grant_revoked(oid, raw["issued_by"])', 'or self._order_audit_only(oid) or not self._order_grant_revoked(oid, raw["issued_by"])'),
 (G, 'if st != "OPEN": raise Refusal(order_id, code="COMPOSER_BUILD_ORDER_TERMINAL:" + str(st))', 'pass'),
 (G, 'if state is None: raise Refusal(type(claims).__name__, code="COMPOSER_BUILD_NEEDS_CLAIM_AUTHORITY")', 'if state is None: state = lambda o: "OPEN"'),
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
