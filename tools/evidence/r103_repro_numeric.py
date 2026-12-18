"""R103 repro (Manager): numeric credit from the REJECTED suffix, and a window wider than the varied challenge."""
import tests.trk_stage_a.conftest
from stage_a.candidate_s3a import sim_numeric as N
from tests.trk_stage_a.fixtures import momentum_manifest
m = momentum_manifest()
for name, ser in (("uniform_prefix_only", {"close": [3., 3.]}), ("uniform_prefix_then_5", {"close": [3., 3., 5.]})):
    r = N.check(m, ser); print(name, r["status"], r.get("varied"), r.get("varied_prefix"), r.get("prefix"), r.get("refusal_only"))
for w in (29, 30, 31, 32, 40):
    mf = momentum_manifest(window=w); r = N.check(mf, {"close": [float(i) for i in range(max(36, w + 6))]}); print("linear window", w, r["status"], r.get("varied"), r.get("varied_prefix"))
# domain-failing manifest: div(close, close-ref); close [5,5,6] ref [4,4,6]: index 2 divides by zero (rejected suffix), accepted prefix [5,5] is uniform
mf = {"schema": "SALIX_EXPR_MANIFEST_V1", "feature_id": "dv", "feature_version": "1", "instrument": "XAUUSD", "timeframe": "H4", "inputs": ["close", "ref"],
      "nodes": [{"id": "a", "op": "input", "name": "close"}, {"id": "b", "op": "input", "name": "ref"}, {"id": "c", "op": "sub", "args": ["a", "b"]}, {"id": "d", "op": "div", "args": ["a", "c"]}], "output": "d", "fit_refs": [],
      "declared_opcodes": ["div", "input", "sub"], "declared_capabilities": ["ARITH_BINARY64", "INPUT_SERIES"]}
r = N.check(mf, {"close": [5., 5., 6.], "ref": [4., 4., 6.]}); print("domain_suffix", r["status"], r.get("varied"), r.get("varied_prefix"), r.get("prefix"), r.get("refusal_only"))
