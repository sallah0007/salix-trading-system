"""R56 child-process helper (run as `python -I -m tests.trk_stage_a.r56_child MODE DIR [PKGFILE]` from the repo root): each invocation is a SEPARATE OS process that rebuilds the Gateway rows/outcomes and all registries FROM SCRATCH; only the files under DIR are shared with the parent / earlier children."""
import dataclasses, json, sys
from stage_a.errors import Refusal
from stage_a.gateway import consumer_request as CR, response_issue as RI, contracts as G
from stage_a.storage.file_object_store import FileObjectStore
from . import test_boundaries as TB
from .test_r56_consumer_request import LA, MB, H, content, req
from .test_r56_response_issue import registry, manifest, CTX, K, OWNING_FORMULAS
G.SimulatedGateway.legacy_fixture_scope = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"      # BATCH 104: this child process uses the request-id fixture route (`resolve`), which holds unless explicitly scoped; the scope is labelled (the package conftest cannot reach a subprocess)
def build(d, step=3, resolve=True, register=False):
    g = TB._gw(); g.publish(TB._row(step=step))
    if resolve: b = g.resolve("q", TB._entry(), TB.I, TB.I, step, 50, TB._health(), True, consumer_id="FW")      # the genuine outcome FIRST, on a Gateway with no registry
    reg = registry(); g.request_manifests = reg                                                                    # then a NEW EMPTY registry
    if register: reg.register("q", manifest())
    iss = RI.ResponseIssuer(gateway=g, registry=reg, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=lambda e: OWNING_FORMULAS.get((e.feature_id.hex(), e.feature_version)), resolver_policy="rp", label_access_classes=LA, missingness_behaviors=MB, durable=FileObjectStore(d))
    return g, reg, iss
def main(mode, d, pf=None):
    try:
        if mode == "issue":
            g, reg, iss = build(d, register=True); p = iss.issue("q", {K: "q"}, query_asof=15); print(json.dumps({"ok": True, "pkg": dataclasses.asdict(p)}))
        elif mode in ("recover", "recover_changed_row", "recover_no_outcome"):
            g, reg, iss = build(d, step=4 if mode == "recover_changed_row" else 3, resolve=mode != "recover_no_outcome")
            if mode == "recover_no_outcome": pass
            absent = "q" not in reg._m; pkg = CR.ResponsePackage(**{k: RI._t(v) for k, v in json.load(open(pf)).items()}); r = iss.readback("q", "FW", pkg, CTX); print(json.dumps({"ok": True, "same": r == pkg, "absent_before": absent, "registered_from_durable": "q" in reg._m}))
        elif mode == "unknown":
            g, reg, iss = build(d, resolve=False); print(json.dumps({"ok": True}))
        elif mode == "retry":
            g, reg, iss = build(d, register=True); p = iss.issue("q", {K: "q"}, query_asof=15); print(json.dumps({"ok": True, "pkg": dataclasses.asdict(p)}))
        elif mode == "changed_retry":
            g, reg, iss = build(d, register=True); iss.issue("q", {K: "q"}, query_asof=16); print(json.dumps({"ok": True}))
    except Refusal as e: print(json.dumps({"ok": False, "code": e.code}))
    except Exception as e: print(json.dumps({"ok": False, "exc": type(e).__name__}))
if __name__ == "__main__": main(*sys.argv[1:])
