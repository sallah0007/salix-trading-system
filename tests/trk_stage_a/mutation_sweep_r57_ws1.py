"""R57 WS1 mutation sweep (Coder-derived local check, not independent validation): every mutant of the WS1 guards must make the R48/R57 lifecycle tests fail.
Usage: python tests/trk_stage_a/mutation_sweep_r57_ws1.py"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; C = ROOT / "tracker_component" / "claims.py"; L = ROOT / "tracker_component" / "lifecycle.py"; G = ROOT / "stage_a" / "composer" / "build_gate.py"; CB = ROOT / "stage_a" / "tracker" / "construction_binding.py"
T = ["tests/trk_stage_a/test_r48_replica_lifecycle.py", "tests/trk_stage_a/test_r57_terminal_order_semantics.py", "tests/trk_stage_a/test_r57_ws1_lifecycle_sweep.py"]
M = [
 (C, 'if self._review_pending(c["order_id"]) is not None:', 'if False:'),
 (C, 'if pid == exclude_package or not ds or ds[0]["build_id"] not in live:', 'if pid == exclude_package or not ds:'),
 (C, 'a["order_id"] == order_id and self._attempt_live(a)}', 'a["order_id"] == order_id}'),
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
 (L, 'if not self._attempt_live(a) or self._order_final(a["order_id"]):\n            return "FENCED"', 'if not self._attempt_live(a):\n            return "FENCED"'),
 (L, 'if not self._attempt_live(a) or self._order_final(a["order_id"]):\n            return "FENCED"', 'if self._order_final(a["order_id"]):\n            return "FENCED"'),
 (L, '        except Refusal:\n            return "FENCED"\n        return "ADMITTED"', '        except Refusal:\n            return "ADMITTED"\n        return "ADMITTED"'),
 (L, 'if a["state"] != "ADMITTED":\n            return a["state"]', 'if False:\n            return a["state"]'),
 (C, 'if self._order_audit_only(order_id):\n            return "ACCEPTED"', 'if False:\n            return "ACCEPTED"'),
 (C, 'return a["state"] == "ADMITTED" and c is not None and c["state"] == "BOUND"', 'return a["state"] == "ADMITTED"'),
 (C, 'return a["state"] == "ADMITTED" and c is not None and c["state"] == "BOUND"', 'return c is not None and c["state"] == "BOUND"'),
 (L, 'if any(self._attempt_live(a) for a in mine):', 'if any(a["state"] == "ADMITTED" for a in mine):'),
 (C, 'if self._order_state_at(c["order_id"], head.seq)[0] != "OPEN":\n                return False', 'if False:\n                return False'),
 (C, 'if self._order_state_at(c["order_id"], head.seq)[0] != "OPEN":', 'if self._order_state_at(c["order_id"], head.seq)[0] == "ACCEPTED":'),
 (C, 'st, _ = self._order_state_at(order_id, head.seq)\n        if st != "OPEN":', 'st, _ = self._order_state_at(order_id, head.seq)\n        if st == "ACCEPTED":'),
 (C, 'order = self._verify_order(order_id, None, head.seq)\n        st, _ = self._order_state_at', 'order = self._verify_order(order_id, None, self._basis().seq)\n        st, _ = self._order_state_at'),
 (C, 'return self._order_state_at(order_id, self._basis().seq)[0]', 'self._basis(); return self._order_state_at(order_id, self._basis().seq)[0]'),
 (C, 'if e.code in ("ORDER_REVOKED", "ORDER_REVOKED_BY_GRANT"): return "REVOKED", None', 'if e.code == "ORDER_REVOKED": return "REVOKED", None'),
 (C, 'return ("REVIEW_PENDING" if self._review_pending(order_id) is not None else "OPEN"), order', 'return "OPEN", order'),
 (L, 'head = self._basis()\n        a = self._p.attempts.get(build_id)\n        return None if a is None else self._effective_attempt_state(a, head.seq)', 'self._p.sync(self._j); a = self._p.attempts.get(build_id)\n        return None if a is None else self._effective_attempt_state(a, self._basis().seq)'),
 (L, 'self._verify_order(a["order_id"], None, head_seq)\n        except Refusal:\n            return "FENCED"', 'self._verify_order(a["order_id"], None, 10**9)\n        except Refusal:\n            return "FENCED"'),
 (C, 'if e.code == "ORDER_EXPIRED": return "EXPIRED", None', 'if False: return "EXPIRED", None'),
 (G, 'try: o = claims.verified_open_order(order_id)', 'try: o = claims.verified_order(order_id)'), 
 (CB, 'if snap.get("order_state") != "OPEN": return RELATION_UNKNOWN', 'if False: return RELATION_UNKNOWN'),
 (CB, 'snap.pop("order_state", None)', 'pass'),
 (CB, 'self._svc.claim_order_snapshot_state(key, rid)', 'self._svc.claim_order_snapshot(key, rid)'),
 (C, 'snap = self.claim_order_snapshot_state(subject_key, request_id); snap.pop("order_state"); return snap', 'return self.claim_order_snapshot_state(subject_key, request_id)'),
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
