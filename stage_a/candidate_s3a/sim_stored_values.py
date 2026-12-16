"""R99 item 10 (SIM ONLY; CODER_AUTHORED; NOT production; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every value SYNTHETIC; no governed oracle).
WHY. R98's `sim_composite` checked the stored values only against a fixture series HASH and the program manifest, never the stored VALUE BYTES, and it SEALED whatever bytes survived: R99 reproduction on clean R98 (one hex digit of one stored value changed BEFORE the run: effects (1,1), seal, warm read and cold read all COMPLETE_VERIFIED; deleting a stored value or the accepted materializations before the run passed too; a malformed artifact raised UnboundLocalError after the effect).
WHAT THIS ADDS. `derive(images, source)` DERIVES the exact required set INDEPENDENTLY of the stored value bytes and COMPARES the bytes: (1) the ACCEPTED set = the accepted-materialization records (each must equal its own key, carry a manifest that parses, whose `hashing.manifest_hash` equals the recorded manifest hash and whose length equals the recorded byte length, and whose identity equals the recorded feature key); (2) the CORE-declared stored-value scope keys of each subject (Core journal `SCOPE_KEYS`, a record written by a different component than the stored value) must equal the observed list and the keys present; (3) the EXPECTED stored-value bytes are RECOMPUTED here from the manifest and the SUPPLIED source series by the independent reference evaluator (`sim_numeric.reference_prefix`) and compared BYTE FOR BYTE with the stored bytes (missing, duplicate/extra, swapped, malformed or altered values are each a typed problem; nothing is parsed from the stored bytes to decide). Unrelated keys outside these four namespaces are NOT touched (no blanket rejection).
LIMITS (named): the source series is SUPPLIED by the caller (the fixture series here, a SIM stand-in for the raw rows); the reference evaluator is an independent RE-IMPLEMENTATION, not a governed general oracle (`sim_numeric.GOVERNED_GENERAL_POSITIVE_ORACLE` is False); no rights or retention decision is made."""
import hashlib, json, struct
from stage_a.composer.expression import hashing as MH
from stage_a.composer.expression.manifest import Manifest
from . import sim_numeric as NUM
from .sim_fixtures.fx_r37_stored_values import SER, H
ACC, ART, OBS, SV = "SIMULATION/accepted-materialization/", "SIMULATION/artifact/", "SIMULATION/candidate/stored-values-observed/", "SIMULATION/candidate/stored-values/"
NAMESPACES = (ACC, ART, OBS, SV)
def default_source(): return {"close": list(SER)}, H(SER)
def _hexd(x): return None if x is None else struct.pack(">d", x).hex()
def core_scope_keys(core_image):
    """subject -> sorted list of declared stored-value keys, read from the Core journal SCOPE_KEYS records. Malformed entries are skipped here and surface as a mismatch with the observed list."""
    out = {}
    for k, v in core_image.items():
        if not k.startswith("SIMULATION/journal/rv/"): continue
        try:
            j = json.loads(v)
            if j.get("kind") != "SCOPE_KEYS": continue
            b = json.loads(j["body_json"]); out.setdefault(b["subject"], set()).update(b["keys"])
        except Exception: continue
    return {s: sorted(v) for s, v in out.items()}
def _expected_bytes(rec, mh, segment, mf, series, series_hash):
    want, k, fail = NUM.reference_prefix(mf, series)
    if fail is not None or k != len(series[next(iter(series))]): raise ValueError("series not fully evaluable")
    o = {"bindings": {"close": {"hash": series_hash, "ref": "SRC/close"}}, "feature_key": rec["feature_key"], "feature_version": rec["feature_version"], "materialization_hash": mh, "segment_id": segment, "values": [_hexd(x) for x in want]}
    return json.dumps(o, sort_keys=True, separators=(",", ":")).encode("utf-8")
def derive(images, source=None):
    """-> (plan, problems). plan = {mh: {"artifact": key, "manifest": dict, "stored": {key: expected bytes}, "observed": key}}. Pure reads; never raises."""
    series, shash = source or default_source(); rows = images.get("rows", {}); core = images.get("core", {}); P = []; plan = {}
    try:
        acc = sorted(k for k in rows if k.startswith(ACC))
        if not acc: return {}, ["NO_ACCEPTED_MATERIALIZATION"]
        scope = core_scope_keys(core); seen_subject = {}
        for ak in acc:
            mh = ak[len(ACC):]
            try: rec = json.loads(rows[ak]); assert type(rec) is dict and rec["materialization_hash"] == mh
            except Exception: P.append("accepted_malformed:" + mh[:12]); continue
            try:
                akey = ART + rec["manifest_hash"]; ab = rows.get(akey)
                if ab is None: P.append("lost:artifact:" + rec["manifest_hash"][:12]); continue
                mf = json.loads(ab); M = Manifest.from_dict(json.loads(ab))
                if MH.manifest_hash(M) != rec["manifest_hash"]: P.append("artifact_hash_differs:" + rec["manifest_hash"][:12]); continue
                if len(ab) != rec["byte_length"]: P.append("artifact_length_differs:" + mh[:12]); continue
                if "%s/%s/%s/%s" % (M.instrument, M.timeframe, M.feature_id, M.feature_version) != rec["feature_key"]: P.append("artifact_identity_differs:" + mh[:12]); continue
            except Exception as e: P.append("artifact_unusable:%s:%s" % (mh[:12], type(e).__name__)); continue
            subj = rec["feature_key"]
            if subj in seen_subject: P.append("duplicate_subject:" + subj); continue
            seen_subject[subj] = mh; declared = scope.get(subj)
            if not declared: P.append("core_scope_keys_absent:" + subj); continue
            okey = OBS + mh + ".json"
            try: obs = json.loads(rows[okey])["keys"] if okey in rows else None
            except Exception: obs = None
            if obs is None: P.append("observed_absent_or_malformed:" + mh[:12])
            elif sorted(obs) != declared: P.append("observed_differs_from_core:" + mh[:12])
            exp = {}
            for dk in declared:
                pre = "candidate/stored-values/" + mh + "/"
                if not dk.startswith(pre) or not dk.endswith(".json"): P.append("core_key_not_for_this_materialization:" + dk[-24:]); continue
                try: exp[("SIMULATION/" + dk)] = _expected_bytes(rec, mh, dk[len(pre):-5], mf, series, shash)
                except Exception as e: P.append("recompute_failed:%s:%s" % (mh[:12], type(e).__name__))
            have = sorted(k for k in rows if k.startswith(SV + mh + "/"))
            for k in sorted(exp):
                if k not in rows: P.append("lost:stored_value:" + k[-24:])
                elif rows[k] != exp[k]: P.append("stored_value_bytes_differ:" + k[-24:])
            for k in have:
                if k not in exp: P.append("unexpected_stored_value:" + k[-24:])
            plan[mh] = {"artifact": akey, "manifest": mf, "stored": exp, "observed": okey, "subject": subj}
        known = set(plan)
        for k in rows:      # keys inside the four namespaces that belong to no accepted identity (a stored value of a non-accepted materialization is neither required nor tolerated)
            for ns, tail in ((SV, lambda x: x[len(SV):].split("/")[0]), (OBS, lambda x: x[len(OBS):].rsplit(".json", 1)[0])):
                if k.startswith(ns) and tail(k) not in known and tail(k) not in {a[len(ACC):] for a in acc}: P.append("unexpected_unaccepted:" + k[-24:])
    except Exception as e: P.append("derive_raised:" + type(e).__name__)
    return plan, sorted(set(P))
def digest(plan): return hashlib.sha256(json.dumps({mh: {"a": p["artifact"], "o": p["observed"], "s": {k: hashlib.sha256(v).hexdigest() for k, v in sorted(p["stored"].items())}} for mh, p in sorted(plan.items())}, sort_keys=True).encode()).hexdigest()
