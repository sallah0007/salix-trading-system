"""R115 item 4 (package/ledger level; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; real authority remains HELD). FOUND on R114: (a) `ConsumerLedger.replay` of a V1-ONLY export with a `delivery_verify` that always returns True upgraded every stage to INDEPENDENTLY_VERIFIED with the seal unchanged (even with the V1 approval); (b) a delivery verifier without any id printed `INDEPENDENTLY_VERIFIED:None`; (c) `dispatch_id` was neither validated nor owned; (d) the extra-grant text (`AUTH-1`) was in no delivery binding, so `AUTH-2` or `AUTH-1 ` kept the proof. R115: the export records the delivery verifier (id, version, code) under the seal; a replay may not add or substitute one; the verifier is named and versioned and independently approved; `dispatch_id` and grants are canonical strings, owned and unique; the delivery binding carries the exact grants, value ids, parents, version, units / price, intervals, cutoff, recipient, dispatch and cadence, and its digest is recorded per evidence entry and recomputed at replay."""
import copy, unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r109_ledger import pk
from .test_r107_daily_package import six, cutoff_of, FEATS, code
P = "SIM_DAILY_"
def v1(rid, kind, ref, want, ids): return ref.startswith("RC-") and set(want) == {"dispatch_id", "effective_version", "side", "cutoff"}
SEEN = {}
def real_dv(rid, kind, ref, bind, ids):      # a stateless-in-closure verifier (module state only): the same CODE every time it is replayed
    d = D._h("B", bind)
    if ref not in SEEN: SEEN[ref] = d; return ref.startswith("RC-")
    return SEEN[ref] == d
real_dv.settings = lambda: {'policy': 'SIM-DV-1'}      # R117: declared immutable settings (bound into the verifier identity)
def make_dv(): return real_dv
BINDS = []
def rec_dv(rid, kind, ref, bind, ids): BINDS.append(bind); return True
rec_dv.settings = lambda: {'policy': 'SIM-REC'}
def approve(dv, version="dv-1"): return lambda vid: {"status": "APPROVED", "verifier": vid, "fp": D._dv_identity(dv), "version": version}
def ledger(p, ids, *, side="FW", dv=None, rid="r", dispatch="D1", extra=None, schedule="15m", dvid="DV", dvver="dv-1"):
    L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dv, **({} if dv is None else dict(delivery_verifier_id=dvid, delivery_verifier_version=dvver, delivery_verifier_authority=approve(dv, dvver))))
    L.request(side, rid, list(ids), effective_version="v1", schedule=schedule, dispatch_id=dispatch, **({"authorised_extra": dict(extra)} if extra else {}))
    want = {"dispatch_id": dispatch, "effective_version": "v1", "side": side, "cutoff": p["cutoff"]}
    for i, k in enumerate(L.ORDER): L.evidence(rid, k, list(ids), binding=dict(want), receipt_ref="RC-%d" % i)
    return L
def reseal(b, mutate_log=None):
    """an attacker who edits the log and RECOMPUTES the digests (the seal is a hash, not a signature)"""
    b = copy.deepcopy(b)
    if mutate_log: b["log"] = tuple(mutate_log(e) for e in b["log"])
    b["log_digest"] = D._h("LOG", b["log"]); b["seal"] = D._h("SEAL", b["package_digest"], b["values"], b["log_digest"], b["verifier"], b["verifier_fp"], b["delivery_verifier"], b["delivery_verifier_fp"], b["delivery_verifier_version"], b["cutoff"], b["downstream_ref"], b["strict"]); return b
def replay(p, b, **k): return D.ConsumerLedger.replay(p, b, strict=True, receipt_verify=v1, verifier_id="V1", **k)
def cr(f, *a, **k):
    try: f(*a, **k); return None
    except Exception as e: return getattr(e, "code", "CRASH:" + type(e).__name__)
def ALWAYS(*a): return True
ALWAYS.settings = lambda: {'policy': 'ALWAYS'}


class Base(unittest.TestCase):
    def setUp(self): SEEN.clear()
class Upgrade(Base):
    def test_1_a_v1_only_export_cannot_be_upgraded_by_replaying_with_an_always_true_delivery_verifier(self):
        p = pk(); b = ledger(p, ["H1_LAST"]).export_bound(); self.assertIsNone(b["delivery_verifier"]); self.assertIsNone(b["delivery_verifier_fp"])
        base = replay(p, b, verifier_authority=lambda vid: {"status": "APPROVED", "verifier": vid, "fp": b["verifier_fp"]}).account("r"); self.assertEqual({v for k, v in base["basis"].items() if k != "dispatched"}, {"V1_VERIFIED_UNBOUND_TO_THE_DELIVERY:V1"})
        for dvid, ver in (("DV", "dv-1"), ("V1", "v1"), ("EVIL", "x")):
            c = cr(replay, p, b, delivery_verify=ALWAYS, delivery_verifier_id=dvid, delivery_verifier_version=ver, delivery_verifier_authority=approve(ALWAYS, ver), verifier_authority=lambda vid: {"status": "APPROVED", "verifier": vid, "fp": b["verifier_fp"]})
            self.assertEqual(c, P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_DIFFERS_OR_NOT_IN_THE_EXPORT_HELD", (dvid, ver))
        self.assertEqual(cr(replay, p, reseal(b), delivery_verify=ALWAYS, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(ALWAYS)), P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_DIFFERS_OR_NOT_IN_THE_EXPORT_HELD", "re-sealing the unchanged export changes nothing")
    def test_2_a_delivery_verifier_needs_an_id_and_a_version_and_strict(self):
        p = pk(); dv = make_dv()
        for kw in (dict(), dict(delivery_verifier_id="DV"), dict(delivery_verifier_version="v"), dict(delivery_verifier_id="", delivery_verifier_version="v"), dict(delivery_verifier_id=" DV", delivery_verifier_version="v"), dict(delivery_verifier_id="DV", delivery_verifier_version="v\n")):
            self.assertEqual(cr(D.ConsumerLedger, p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dv, **kw), P + "CONSUMER_DELIVERY_VERIFIER_ID_AND_VERSION_REQUIRED_HELD", kw)
        self.assertEqual(cr(D.ConsumerLedger, p, strict=False, delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="v"), P + "CONSUMER_DELIVERY_VERIFIER_REQUIRES_STRICT_HELD")
        self.assertEqual(cr(D.ConsumerLedger, p, strict=True, delivery_verifier_id="DV", delivery_verifier_version="v"), P + "CONSUMER_DELIVERY_VERIFIER_ID_AND_VERSION_REQUIRED_HELD", "an id without a verifier")
        a = ledger(p, ["H1_LAST"], dv=dv).account("r"); self.assertEqual({v for k, v in a["basis"].items() if k != "dispatched"}, {"DELIVERY_VERIFIED_NO_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT:DV"}); self.assertNotIn("None", "".join(a["basis"].values()))
    def test_3_the_real_export_replays_only_with_the_same_approved_verifier_version_and_code(self):
        p = pk(); dv = make_dv(); b = ledger(p, ["H1_LAST"], dv=dv).export_bound(); self.assertEqual((b["delivery_verifier"], b["delivery_verifier_version"], b["delivery_verifier_fp"]), ("DV", "dv-1", D._dv_identity(dv)))
        dv2 = make_dv(); ok = replay(p, b, delivery_verify=dv2, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(dv2)); self.assertEqual({v for k, v in ok.account("r")["basis"].items() if k != "dispatched"}, {"DELIVERY_VERIFIED_NO_BOUND_APPROVED_SNAPSHOT_NO_INDEPENDENT_CREDIT:DV"})
        D_ = P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_DIFFERS_OR_NOT_IN_THE_EXPORT_HELD"
        self.assertEqual(cr(replay, p, b, delivery_verify=ALWAYS, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(ALWAYS)), D_, "another code under the same id")
        self.assertEqual(cr(replay, p, b, delivery_verify=dv2, delivery_verifier_id="DV", delivery_verifier_version="dv-2", delivery_verifier_authority=approve(dv2, "dv-2")), D_, "another version")
        self.assertEqual(cr(replay, p, b, delivery_verify=dv2, delivery_verifier_id="OTHER", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(dv2)), D_, "another id")
        self.assertEqual(cr(replay, p, b), D_, "an export proven by a delivery verifier is never replayed without it (it would silently downgrade)")
        self.assertEqual(cr(replay, p, b, delivery_verify=dv2, delivery_verifier_id="DV", delivery_verifier_version="dv-1"), P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_AUTHORITY_REQUIRED_HELD", "no independent approval")
        for a in ({"status": "REVOKED"}, {"status": "APPROVED", "version": "dv-0"}, {"status": "APPROVED", "fp": "x"}, None, {"status": "APPROVED", "verifier": "OTHER"}):
            auth = (lambda vid, a=a: None if a is None else dict({"status": "APPROVED", "verifier": vid, "fp": D._dv_identity(dv2), "version": "dv-1"}, **a))
            self.assertEqual(cr(replay, p, b, delivery_verify=dv2, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=auth), P + "CONSUMER_REPLAY_DELIVERY_VERIFIER_NOT_APPROVED_HELD", a)

class Dispatch(Base):
    def test_4_dispatch_id_is_a_canonical_string_required_in_strict_and_unique(self):
        p = pk()
        for bad in ("", " D1", "D1 ", "D\n1", "D1\t", 7, b"D1", ("D1",), "x" * 129):
            L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1"); self.assertEqual(cr(L.request, "FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id=bad), P + "CONSUMER_REQUEST_DISPATCH_ID_MALFORMED_HELD", repr(bad))
        L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1"); self.assertEqual(cr(L.request, "FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m"), P + "CONSUMER_REQUEST_DISPATCH_ID_REQUIRED_HELD")
        L.request("FW", "r", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"); self.assertEqual(cr(L.request, "FW", "r2", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D1"), P + "CONSUMER_REQUEST_DISPATCH_ID_REUSED_HELD")
        self.assertIsNone(cr(L.request, "FW", "r2", ["H1_LAST"], effective_version="v1", schedule="15m", dispatch_id="D2"))
    def test_5_a_forged_resealed_export_with_a_changed_dispatch_id_is_held_at_replay(self):
        p = pk(); dv = make_dv(); b = ledger(p, ["H1_LAST"], dv=dv).export_bound()
        for bad in (" D1", "D1\n", "", 5):
            f = reseal(b, lambda e, bad=bad: e[:6] + (bad,) + e[7:] if e[0] == "request" else e)
            self.assertIn(cr(replay, p, f, delivery_verify=make_dv(), delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(make_dv())), (P + "CONSUMER_REQUEST_DISPATCH_ID_MALFORMED_HELD", P + "CONSUMER_REQUEST_DISPATCH_ID_REQUIRED_HELD"), repr(bad))
        f = reseal(b, lambda e: e[:6] + ("D9",) + e[7:] if e[0] == "request" else e); self.assertIn(cr(replay, p, f, delivery_verify=make_dv(), delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(make_dv())), (P + "CONSUMER_EVIDENCE_BINDING_DIFFERS_HELD", P + "CONSUMER_REPLAY_DELIVERY_BINDING_DIFFERS_HELD"), "another dispatch: the evidence binding and the delivery identity both name D1")

class Binding(Base):
    def test_6_the_delivery_verifier_sees_the_whole_delivery_and_a_changed_grant_or_a_space_is_held(self):
        s = six(); p = D.build(s, FEATS, cutoff_of(s), demand={"FW": ["H1_LAST"]}); BINDS.clear(); seen = BINDS; dv = rec_dv
        L = ledger(p, ["H1_LAST", "MN1_MEAN12"], dv=dv, extra={"MN1_MEAN12": "AUTH-1"}); b = L.export_bound(); bd = seen[0]
        self.assertEqual(bd.get("authorised_extra"), (("MN1_MEAN12", "AUTH-1"),)); self.assertEqual((bd["side"], bd["dispatch_id"], bd["schedule"], bd["cutoff"], bd["effective_version"]), ("FW", "D1", "15m", p["cutoff"], "v1")); self.assertEqual((bd["delivery_verifier"], bd["delivery_verifier_version"]), ("DV", "dv-1"))
        rows = {x[0]: x for x in bd["values"]}; self.assertEqual(sorted(rows), ["H1_LAST", "MN1_MEAN12"]); f = {x["variable_definition_id"]: x for x in p["features"]}
        for i, r in rows.items(): self.assertEqual((r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[10]), (f[i]["value_id"], f[i]["parents_digest"], f[i]["version"], f[i]["units"], f[i]["input_interval"], f[i]["output_interval"], f[i]["lookback"], f[i]["formula"], f[i]["cutoff"]))
        self.assertEqual(rows["H1_LAST"][9], repr(f["H1_LAST"]["value"]), "the value (the price) is in the binding"); self.assertTrue(bd["snapshots"] and bd["package_digest"] == L.package_digest())
        kw = dict(delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(dv)); self.assertIsNone(cr(replay, p, b, **kw), "the unchanged export replays")
        for g in ("AUTH-2", "AUTH-1 ", " AUTH-1", "auth-1", "AUTH-1\n", ""):
            f2 = reseal(b, lambda e, g=g: e[:7] + ({"MN1_MEAN12": g},) if e[0] == "request" else e)
            self.assertIn(cr(replay, p, f2, **kw), (P + "CONSUMER_REQUEST_EXTRA_AUTHORITY_MALFORMED_HELD", P + "CONSUMER_REPLAY_DELIVERY_BINDING_DIFFERS_HELD"), repr(g))
        self.assertEqual(cr(replay, p, f2, **kw) is not None, True)
    def test_7_a_changed_value_version_units_or_cadence_in_a_resealed_export_cannot_keep_the_recorded_proof(self):
        p = pk(); dv = make_dv(); b = ledger(p, ["H1_LAST"], dv=dv).export_bound(); kw = dict(delivery_verify=make_dv(), delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(make_dv()))
        f = reseal(b, lambda e: e[:5] + ("30m",) + e[6:] if e[0] == "request" else e); self.assertEqual(cr(replay, p, f, **kw), P + "CONSUMER_REPLAY_DELIVERY_BINDING_DIFFERS_HELD", "another cadence under the same refs")
        f = reseal(b, lambda e: e[:4] + ("v2",) + e[5:] if e[0] == "request" else e); self.assertIn(cr(replay, p, f, **kw), (P + "CONSUMER_EVIDENCE_BINDING_DIFFERS_HELD", P + "CONSUMER_REPLAY_DELIVERY_BINDING_DIFFERS_HELD"), "another version")
        for field, val in (("value_id", "x"), ("units", "other"), ("parents_digest", "y"), ("version", "9")):
            q = copy.deepcopy(p); q["features"][0][field] = val
            self.assertIsNotNone(cr(replay, q, b, **kw), field)      # a changed package under the same export is held (package digest / values)
    def test_8_the_recorded_delivery_digest_is_part_of_the_sealed_log(self):
        p = pk(); dv = make_dv(); b = ledger(p, ["H1_LAST"], dv=dv).export_bound(); ev = [e for e in b["log"] if e[0] == "evidence" and e[2] != "dispatched"]; self.assertTrue(all(len(e) == 8 and type(e[6]) is str and len(e[6]) == 64 for e in ev)); self.assertTrue(all(e[6] is None for e in b["log"] if e[0] == "evidence" and e[2] == "dispatched"))
        t = copy.deepcopy(b); t["log"] = tuple(e[:6] + ("0" * 64,) + e[7:] if (e[0] == "evidence" and e[2] != "dispatched") else e for e in t["log"])
        self.assertEqual(cr(replay, p, t, delivery_verify=make_dv(), delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(make_dv())), P + "CONSUMER_REPLAY_LOG_DIGEST_DIFFERS_HELD")
        t2 = reseal(b, lambda e: e[:6] + ("0" * 64,) + e[7:] if (e[0] == "evidence" and e[2] != "dispatched") else e); self.assertEqual(cr(replay, p, t2, delivery_verify=make_dv(), delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(make_dv())), P + "CONSUMER_REPLAY_DELIVERY_BINDING_DIFFERS_HELD")

class Grants(Base):
    def test_10_a_grant_is_a_canonical_string_at_the_request_and_is_part_of_the_delivery_identity(self):
        s = six(); p = D.build(s, FEATS, cutoff_of(s), demand={"FW": ["H1_LAST"]})
        for g in (" AUTH-1", "AUTH-1 ", "AUTH-1\n", "AU\tTH", "x" * 129, "", None, 7):
            self.assertEqual(cr(ledger, p, ["H1_LAST", "MN1_MEAN12"], extra={"MN1_MEAN12": g}) if g else "skip", "skip" if not g else P + "CONSUMER_REQUEST_EXTRA_AUTHORITY_MALFORMED_HELD", repr(g))
            if not g: self.assertTrue(cr(lambda: D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1").request("FW", "r", ["H1_LAST", "MN1_MEAN12"], effective_version="v1", schedule="15m", dispatch_id="D1", authorised_extra={"MN1_MEAN12": g})), repr(g))
        a = ledger(p, ["H1_LAST", "MN1_MEAN12"], extra={"MN1_MEAN12": "AUTH-1"}); b = ledger(p, ["H1_LAST", "MN1_MEAN12"], extra={"MN1_MEAN12": "AUTH-2"})
        self.assertNotEqual(a._delivery_id("r"), b._delivery_id("r"), "the exact grants are part of the delivery identity")
        p2 = D.build(s, FEATS, cutoff_of(s), demand={"FW": ["H1_LAST", "MN1_MEAN12"]}); c = ledger(p2, ["H1_LAST"]); d = ledger(p2, ["H1_LAST", "MN1_MEAN12"])
        self.assertNotEqual(c._delivery_id("r"), d._delivery_id("r"), "the requested ids alone (same demand, no grants) are part of the delivery identity")
class Mutation(Base):
    def test_9_a_caller_list_or_dict_changed_after_use_cannot_move_the_verified_delivery(self):
        p = pk(); dv = make_dv(); ids = ["H1_LAST"]; ex = {"MN1_MEAN12": "AUTH-1"}; ids2 = ["H1_LAST", "MN1_MEAN12"]
        L = D.ConsumerLedger(p, strict=True, receipt_verify=v1, verifier_id="V1", delivery_verify=dv, delivery_verifier_id="DV", delivery_verifier_version="dv-1", delivery_verifier_authority=approve(dv)); L.request("FW", "r", ids2, effective_version="v1", schedule="15m", dispatch_id="D1", authorised_extra=ex)
        want = {"dispatch_id": "D1", "effective_version": "v1", "side": "FW", "cutoff": p["cutoff"]}
        for i, k in enumerate(L.ORDER): L.evidence("r", k, ids2, binding=want, receipt_ref="RC-%d" % i)
        a0 = L.account("r"); e0 = L.export_bound(); ids2[:] = ["H1_LAST"]; ex["MN1_MEAN12"] = "AUTH-2"; ex["H1_LAST"] = "AUTH-3"; want["dispatch_id"] = "D2"; ids[:] = ["MN1_MEAN12"]
        self.assertEqual(L.account("r"), a0); self.assertEqual(L.export_bound(), e0); self.assertEqual(L.account("r")["requested"], ("H1_LAST", "MN1_MEAN12"))
