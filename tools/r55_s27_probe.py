"""R55 item 8: functional probe of Composer V9 s27 33 groups through the ACTUAL admit() intake path. For every group: a positive package, then meaningful negatives (absent / empty / tampered / unresolved). Prints a markdown table of OBSERVED outcomes.
Usage: PYTHONPATH=. python tools/r55_s27_probe.py > docs/closeout/TRK-STAGE-A-R55-S27-FUNCTIONAL-TABLE.md  (SIM fixtures only; nothing here is a source instance or a gate)."""
import copy, dataclasses
from tests.trk_stage_a.fixtures import SIM_CONF, package, momentum_manifest, build_output_for
from stage_a.tracker.quant_intake_adapter import admit, build_safe_intake_report
from stage_a.tracker import build_output_check as B
from stage_a.clocks import FixedClock
P = package()
def A(p=None, **kw): return admit(p or P, conformance=SIM_CONF, accepted_fit_generations=kw.pop("fits", {}), **kw)
def failed(a): return ",".join("%s:%s" % f for f in a.failed) or "no failure"
def bo(**ch):
    d = dict(P.build_output)
    for k, v in ch.items():
        if v is None: d.pop(k, None)
        else: d[k] = v
    return dataclasses.replace(P, build_output=d)
def man(f):
    m = copy.deepcopy(P.manifest); f(m); return dataclasses.replace(P, manifest=m)
def omissions(p):
    a = A(p); r = build_safe_intake_report(p, a, clock=FixedClock(), verdict="REVIEW_REQUIRED", identity_decision="REVIEW_REQUIRED", registry_ref=None); return r["OMISSIONS_EXCLUSIONS_REASONS"]
rows = []
base = A(); assert not base.failed
def key_row(n, name, keys):
    cells = []
    for k in keys:
        if k == "CLAIM_ID": cells.append("CLAIM_ID: optional by design (claim may not exist pre-intake)"); continue
        present = k in P.build_output
        ab = A(bo(**{k: None})); em = A(bo(**{k: ""}))
        om = [o for o in omissions(bo(**{k: None})) if o.startswith("S27_GROUP_%d_" % n)]
        cells.append("%s: in fixture=%s; absent -> %s%s; empty -> %s" % (k, present, failed(ab), (" + report omission `%s`" % om[0]) if om else "", failed(em)))
    return "; ".join(cells)
G = {g[0]: g for g in B.SECTION27_GROUPS}
def man_neg(n):
    if n == 14: return "declared_graph_hash tampered -> " + failed(A(dataclasses.replace(P, declared_graph_hash="0" * 64)))
    if n == 15: return "inputs unresolved via supplied resolver -> " + failed(A(input_resolver=lambda x: False)) + "; resolved -> " + failed(A(input_resolver=lambda x: True)) + "; input leaf renamed to its own external input name + resolver False (reviewer collision repro) -> " + failed(A(package(__import__("json").loads(__import__("json").dumps(P.manifest).replace('"a"', '"close"')), order_id=P.order_id), input_resolver=lambda x: False)) + "; manifest input list emptied -> " + failed(A(man(lambda m: m.__setitem__("inputs", []))))
    if n == 16: return "identity field feature_version differs from manifest -> " + failed(A(man(lambda m: m.__setitem__("feature_version", "9"))))
    if n == 17: return "node arg names an unknown node -> " + failed(A(man(lambda m: m["nodes"][1].__setitem__("args", ["zz"]))))
    if n == 19: return "declared opcode set short by one -> " + failed(A(man(lambda m: m["declared_opcodes"].pop())))
    if n == 20: return "node parameter n changed, declared hashes kept -> " + failed(A(man(lambda m: m["nodes"][1].__setitem__("n", 2))))
    if n == 24: return "node op replaced, hashes kept -> " + failed(A(man(lambda m: m["nodes"][2].__setitem__("op", "add"))))
    if n == 25: return "fit_refs naming a generation not accepted -> " + failed(A(man(lambda m: m.__setitem__("fit_refs", [{"generation": 7, "ref_hash": "c" * 64}]))))
    if n == 29: return "declared_manifest_hash tampered -> " + failed(A(dataclasses.replace(P, declared_manifest_hash="0" * 64)))
out = ["# R55 Composer V9 s27 - fresh 33-group FUNCTIONAL table (observed through the actual `admit` intake path; SIM fixtures; NOT a gate; nothing adopted)", "",
       "DERIVATION_CLASS = INDEPENDENTLY_DERIVED: every cell below is the outcome of running `quant_intake_adapter.admit` (the same function `TrackerPipeline.run` calls) on a package built by `tests/trk_stage_a/fixtures` with the single stated change; regenerate with `tools/r55_s27_probe.py`. EXACT_INPUTS: Composer V9 Drive 1aMYAmh5i7ogdQ0vIInPKki3lCSV4Nwotx48zllZhfVw s27 (33 semicolon groups, 'where applicable' for the whole list) and s28; code at this commit. REPRODUCIBLE_BY_MANAGER = YES.", "",
       "Applicability: the source defines NO applicability predicate for the s27 list. Absent TOKEN groups are therefore not refused (a refusal would invent a rule); they are named in the report omissions (`S27_GROUP_n_ABSENT_TOKEN`). PROSE groups have no source key, so none is invented (`S27_PROSE_GROUPS_NO_SOURCE_KEY_NOT_ASSESSED`). A supplied-port applicability check is NOT added: with no source predicate it would be an invented rule.", "",
       "Positive baseline: valid package -> " + failed(base), "", "| # | Group | Class | Observed functional behaviour (positive baseline above; negatives as listed) | Remaining source-owner INSTANCE / rule limit |", "|---|---|---|---|---|"]
LIM = {1: "none generic (order/request authority is the Tracker's own journal)", 22: "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT has no verifiable contract reference form; governed-before-build declaration binding unverified (request record is supplied inside the package)", 26: "ancestry closure resolver/provider and node-id mapping are source-owned (ml/closure held slots)", 15: "the real Tracker identity source behind `input_resolver` is source-owned; a supplied resolver is not Tracker-originated duty evidence", 29: "hash derivation domain (D13) candidate only"}
for n, name, kind, keys in B.SECTION27_GROUPS:
    if kind == "TOKEN" and n not in (22, 26): beh = key_row(n, name, keys)
    elif n == 22:
        beh = key_row(n, name, keys) + "; declaration differs from request record -> " + failed(A(bo(OUTCOME_INFORMATION_ACCESS="PERMITTED_UNDER_DECLARED_FITTING_CONTRACT"))) + "; no conformance evidence -> " + failed(admit(P, conformance=None, accepted_fit_generations={}))
    elif n == 26:
        la = A(bo(UPSTREAM_MODEL_ID="m1")); beh = "non-learned build carrying UPSTREAM_MODEL_ID -> " + failed(la) + "; learned-derived (fit_refs) build lacking all three -> " + failed(A(man(lambda m: m.__setitem__("fit_refs", [{"generation": 2, "ref_hash": "b" * 64}])), fits={2: "b" * 64}))
    elif kind == "MANIFEST": beh = man_neg(n)
    else: beh = "no source key; positive/negative undefined; report lists it under `S27_PROSE_GROUPS_NO_SOURCE_KEY_NOT_ASSESSED=` (present in omissions: %s)" % ("yes" if any(o.startswith("S27_PROSE_GROUPS") and str(n) in o.split("=")[1].split(",") for o in omissions(P)) else "NO")
    out.append("| %d | %s | %s | %s | %s |" % (n, name, kind, beh.replace("|", "/"), LIM.get(n, "source names no key/instance grammar" if kind == "PROSE" else "value/semantics of the field are Composer/Tracker-owner instances (SIM here)")))
print("\n".join(out))
