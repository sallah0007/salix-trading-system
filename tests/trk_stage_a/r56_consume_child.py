"""R56 child: a SEPARATE OS process (`python -m tests.trk_stage_a.r56_consume_child DIR PKGFILE MODE`) that runs an ACTUAL `MLConsumerPath.consume` over registries/stores reconstructed from the files under DIR (see r56_consume_world for exactly what is reconstructed vs re-supplied). It prints one JSON line. It never writes to DIR except through the normal public durable methods (an idempotent retry writes nothing)."""
import dataclasses, json, sys
from stage_a.errors import Refusal
from stage_a.gateway import consumer_request as CR, response_issue as RI
from stage_a.ml import revocation_currentness as RC, consumption_claim as CC_
from . import r56_consume_world as W
def main(d, pkgfile, mode):
    try:
        t = W.world_obj(); X = W.assemble(t, d, False, recover_claims="noclaimrecovery" not in mode); out = {"ok": True, "evaluations": list(X["evaluations"]), "before": {"snapshot_issued": X["reg"].issued_snapshot("ml-C1") is not None, "reverse_h1_link": X["dsr"].binding_index().get("BIND-C1") == ["D1"], "issued_record_registers": "ml-C1" in X["rm"]._m}}
        pkg = None if pkgfile == "-" else CR.ResponsePackage(**{k: RI._t(v) for k, v in json.load(open(pkgfile)).items()})
        gate = obs = None
        if "gate" in mode.split(): gate = RC.RevocationCurrentnessGate(datasets=X["dsr"], generations=X["reg"], clock=W.Clock(100), policy=W.POLICY); obs = gate.observe("w", "TRAIN", "D1", "G1")      # a NEW own required-use observation over the RECOVERED ledgers
        if "evid" in mode.split(): out["evid"] = W.evidence_scenarios(t, X, pkg, gate, obs)
        if "base" in mode.split(): out["base"] = W.summ(W.consume(t, X, "B1", dsid="D2"))
        elif "noctx" in mode.split(): out["c1"] = W.summ(W.consume(t, X, package=pkg, context=False))
        else: out["c1"] = W.summ(W.consume(t, X, package=pkg, gate=gate, obs=obs, use="TRAIN" if gate else None))
        if "claims" in mode.split():
            out["claims"] = [c.claim_id for c in X["claims"].claims()]
            try: X["auth"].record_claim(CC_.ConsumptionClaim("claim-1", "BIND-C1", "D1", 100, True, "E1", CC_.FamilyLedgerRef("s", "2", "h", 5)))
            except Refusal as e: out["claim_changed"] = e.code
        out["h1_final"] = X["gw"].binding_registry.final_payload(X["h1"]["CONSUMER_BINDING_ID"]) == json.loads(json.dumps(dict(X["h1"])))
        print(json.dumps(out))
    except Refusal as e: print(json.dumps({"ok": False, "code": e.code}))
    except Exception as e: print(json.dumps({"ok": False, "exc": type(e).__name__, "msg": str(e)[:200]}))
if __name__ == "__main__": main(*sys.argv[1:4])
