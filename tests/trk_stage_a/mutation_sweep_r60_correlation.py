"""R60 scoped mutation sweep (run ALONE, serially, in an isolated clean copy; mutates source files in place and restores them byte for byte). SIMULATION; synthetic fixtures.
Each mutant removes ONE R60 rule (single role per request id, durable parent ownership at issue / recovery / readback, the store-serialized check, exact-type ingress); the R60 tests must kill it by an exact assertion."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r60_request_correlation.py"]
CRQ, RI, OD, RBS, RPO = "stage_a/gateway/consumer_request.py", "stage_a/gateway/response_issue.py", "stage_a/fw/outcome_desk.py", "stage_a/gateway/request_basis.py", "stage_a/gateway/resolver_policy.py"
M = [
    (CRQ, 'if request_id in self._parent: raise Refusal(request_id, code="CONSUMER_REQUEST_ID_IS_A_BOUND_SUB_REQUEST")', 'if False: pass'),
    (RI, " or (sid == request_id and request_id in par): raise Refusal(str(sid), code=\"RESPONSE_ISSUE_SUB_REQUEST_NOT_BOUND_TO_PARENT\")", ": raise Refusal(str(sid), code=\"RESPONSE_ISSUE_SUB_REQUEST_NOT_BOUND_TO_PARENT\")"),
    (RI, "self._check_subs(request_id, sub_ids.values()); self._check_ownership(request_id, sub_ids.values())", "self._check_subs(request_id, sub_ids.values())"),
    (RI, "        self._check_ownership(request_id, subs.values(), recovering=True)      # R60:", "        pass      # R60:"),
    (RI, 'if isinstance(request_id, str) and request_id in self._r._m and request_id in getattr(self._r, "_parent", {}): raise Refusal', 'if False: raise Refusal'),
    (RI, "if sub_of is None and self._owners({request_id})[request_id] - {request_id}: raise Refusal", "if False: raise Refusal"),
    (RI, "        if len(allp) > 1: raise Refusal(sub_id", "        if len(found) > 1: raise Refusal(sub_id"),
    (RI, "if par is not None and allp and par not in allp: raise Refusal", "if False: raise Refusal"),
    (RI, "            for pid, subs in self._durable_membership(recovering).items(): add(pid, subs)", "            pass"),
    (RI, "                if sid in self._r._parent:", "                if False:"),
    (RI, "        except Exception as e: raise Refusal(type(e).__name__, code=\"RESPONSE_ISSUE_DURABLE_MEMBERSHIP_UNAVAILABLE_HELD\") from e\n        for k in ks:", "        except Exception: ks = []\n        for k in ks:"),
    (RI, "    def _guard(self): return _store_lock(self._dur) if self._dur is not None else _contextlib.nullcontext()", "    def _guard(self): return _contextlib.nullcontext()"),
    (RI, "            if ps - {request_id}: raise Refusal(str(x)", "            if ps: raise Refusal(str(x)"),
    (RBS, "if type(b.mode) is not str or b.mode not in MODES:", "if b.mode not in MODES:"),
    (RBS, "elif type(b.causal_origin) is not str or b.causal_origin not in CAUSAL_ORIGINS:", "elif b.causal_origin not in CAUSAL_ORIGINS:"),
    (RPO, "or type(x.ref.ref_type) is not str or type(x.ref.target_id) is not bytes or type(x.ref.target_version) is not bytes for x in got", "for x in got"),
    (OD, "all(type(x) is str and x for x in (rec.consumer_binding_id", "all(isinstance(x, str) and x for x in (rec.consumer_binding_id"),
]
def main(): return SH.sweep(M, T, label="r60-correlation")
if __name__ == "__main__": sys.exit(main())
