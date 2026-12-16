"""R99 item 10 (SIM ONLY; CODER_AUTHORED; NOT production; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; every value SYNTHETIC; no governed oracle).
WHY. R98's `sim_composite` checked the stored values only against a fixture series HASH and the program manifest, never the stored VALUE BYTES, and it SEALED whatever bytes survived: R99 reproduction on clean R98 (one hex digit of one stored value changed BEFORE the run: effects (1,1), seal, warm read and cold read all COMPLETE_VERIFIED; deleting a stored value or the accepted materializations before the run passed too; a malformed artifact raised UnboundLocalError after the effect).
WHAT THIS ADDS. `derive(images, source)` DERIVES the exact required set INDEPENDENTLY of the stored value bytes and COMPARES the bytes: (1) the ACCEPTED set = the accepted-materialization records (each must equal its own key, carry a manifest that parses, whose `hashing.manifest_hash` equals the recorded manifest hash and whose length equals the recorded byte length, and whose identity equals the recorded feature key); (2) the CORE-declared stored-value scope keys of each subject (Core journal `SCOPE_KEYS`, a record written by a different component than the stored value) must equal the observed list and the keys present; (3) the EXPECTED stored-value bytes are RECOMPUTED here from the manifest and the SUPPLIED source series by the independent reference evaluator (`sim_numeric.reference_prefix`) and compared BYTE FOR BYTE with the stored bytes (missing, duplicate/extra, swapped, malformed or altered values are each a typed problem; nothing is parsed from the stored bytes to decide). Unrelated keys outside these four namespaces are NOT touched (no blanket rejection).
LIMITS (named): the source series is SUPPLIED by the caller (the fixture series here, a SIM stand-in for the raw rows); the reference evaluator is an independent RE-IMPLEMENTATION, not a governed general oracle (`sim_numeric.GOVERNED_GENERAL_POSITIVE_ORACLE` is False); no rights or retention decision is made."""
import hashlib, json, struct
from stage_a.composer.expression import hashing as MH
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker.verification import stateful_verifier as VER
from . import sim_numeric as NUM
from .sim_fixtures.fx_r37_stored_values import SER, H
ACC, ART, OBS, SV = "SIMULATION/accepted-materialization/", "SIMULATION/artifact/", "SIMULATION/candidate/stored-values-observed/", "SIMULATION/candidate/stored-values/"
NAMESPACES = (ACC, ART, OBS, SV)
def default_source(): return {"close": list(SER)}, H(SER)

JOURNAL = "SIMULATION/journal/"
def issued_facts(rows):
    """R100 item 11: the CANONICAL_ACCEPTED issuance records of the per-feature Tracker journals (`SIMULATION/journal/<instrument>/<timeframe>/<feature>/<seq>/<hash>`): feature_key -> [body dict]. These are the INDEPENDENT accepted facts (a different role and writer from the accepted-materialization record, the artifact, the observed list and the stored values); malformed records are skipped here and surface as a missing subject."""
    out = {}
    for k, v in rows.items():
        if not k.startswith(JOURNAL): continue
        parts = k[len(JOURNAL):].split("/")
        if len(parts) != 5 or parts[0] in ("claims", "rv"): continue
        try:
            j = json.loads(v if not isinstance(v, tuple) else v[0]); 
            if j.get("kind") != "CANONICAL_ACCEPTED": continue
            b = json.loads(j["body_json"]); out.setdefault(b["feature_key"], []).append(b)
        except Exception: continue
    return out
def claimed_subjects(rows):
    """subjects the Tracker claims journal records as consumed (CLAIM_CONSUMED.identity_ref): the third independent bound on membership"""
    out = set()
    for k, v in rows.items():
        if not k.startswith(JOURNAL + "claims/"): continue
        try:
            j = json.loads(v if not isinstance(v, tuple) else v[0])
            if j.get("kind") == "CLAIM_CONSUMED":
                r = json.loads(j["body_json"]).get("identity_ref")
                if type(r) is str and r.count("/") == 3: out.add(r)
        except Exception: continue
    return out
def core_subjects(core_image):
    """subjects the Core journal knows (OWNER, COVERAGE, SCOPE_KEYS, POP records): the second independent bound on membership"""
    out = set()
    for k, v in core_image.items():
        if not k.startswith("SIMULATION/journal/rv/"): continue
        try:
            j = json.loads(v); b = json.loads(j["body_json"])
            if j.get("kind") in ("OWNER", "COVERAGE", "SCOPE_KEYS", "POP") and type(b.get("subject")) is str and "/" in b["subject"] and b["subject"].count("/") == 3: out.add(b["subject"])
        except Exception: continue
    return out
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
def validate_source(source):
    """R100 item 12: -> (series, hash, problems). The supplied source is a (series, hash) pair whose `close` series is non-empty, finite-or-missing, equal in length to every other series and whose hash is RECOMPUTED (`H(close)`), never trusted. Any other shape (e.g. `()`), a non-finite value or a hash that is not the series' own is a typed problem and nothing is derived from it. A different but self-consistent series is a legitimately DISTINCT source (kept distinct: its identity is carried in the digest)."""
    if source is None: source = default_source()
    try:
        series, h = source
        assert type(series) is dict and series and all(type(n) is str and type(v) is list and v for n, v in series.items()) and "close" in series
        assert len({len(v) for v in series.values()}) == 1 and type(h) is str
        assert all(x is None or (type(x) is float and x == x and abs(x) != float("inf")) for v in series.values() for x in v)
    except Exception: return None, None, ["source_malformed"]
    if H(series["close"]) != h: return None, None, ["source_hash_differs_from_the_series"]
    return series, h, []
def strict_observed(raw, mh):
    """R102 (B03 B14 B21 TR-07/13/14/15): the observed-keys ledger bytes read with EXACTLY the semantics of `stored_scope.read_ledger` plus the canonical-byte requirement of its writer (`note_known`): `strict_load` (no duplicate member names, no lenient numbers), a dict whose key set is exactly {"keys"}, a LIST of str, every key under this materialization's stored prefix, sorted and without duplicates, and the raw bytes equal to `canonical_bytes({"keys": keys})` (so a trailing LF, a UTF-16 re-encoding, a reordered or re-spaced body and a dict / extra-key / prefix-spliced form are each a malformed ledger). -> the list of keys, or None when the ledger is absent or malformed. A pure read: it never repairs and never writes."""
    from ..tracker.reverification import strict_load
    from ..tracker.stored_scope import STORED_PREFIX
    from ..storage.byte_primitives import canonical_bytes
    if not isinstance(raw, (bytes, bytearray)): return None
    try: v = strict_load(bytes(raw))
    except Exception: return None
    pre = "%s%s/" % (STORED_PREFIX, mh)
    if not (type(v) is dict and set(v) == {"keys"} and type(v["keys"]) is list and all(type(k) is str and k.startswith(pre) for k in v["keys"])): return None
    ks = v["keys"]
    if ks != sorted(set(ks)) or bytes(raw) != canonical_bytes({"keys": ks}): return None
    return ks
def derive(images, source=None):
    """-> (plan, problems). plan = {mh: {"artifact": key, "manifest": dict, "stored": {key: expected bytes}, "observed": key}}. Pure reads; never raises."""
    series, shash, sp = validate_source(source); rows = images.get("rows", {}); core = images.get("core", {}); P = list(sp); plan = {}
    if sp: return {}, sorted(set(P))
    try:
        acc = sorted(k for k in rows if k.startswith(ACC))
        if not acc: return {}, ["NO_ACCEPTED_MATERIALIZATION"]
        scope = core_scope_keys(core); seen_subject = {}; issued = issued_facts(rows); subjects = set(issued) | core_subjects(core) | claimed_subjects(rows)
        have_subj = set()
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
            subj = rec["feature_key"]; have_subj.add(subj)
            body = next((b for b in issued.get(subj, []) if b.get("materialization_hash") == mh), None)
            if body is None: P.append("accepted_not_issued:" + mh[:12]); continue
            try:
                vres = VER.verify_materialization(store_get=lambda k, _r=rows: ((_r.get("SIMULATION/" + k) if not isinstance(_r.get("SIMULATION/" + k), tuple) else _r["SIMULATION/" + k][0])), record=rec, declared={x: body.get(x) for x in ("manifest_hash", "graph_hash", "program_hash")}, expect_scope_key=subj)
                if vres.status != "PASS": P.append("materialization_not_verified:%s:%s" % (mh[:12], ",".join(vres.reasons)[:80])); continue
                if any(rec.get(x) != body.get(x) for x in ("feature_key", "feature_version", "manifest_hash", "graph_hash", "program_hash", "materialization_hash")): P.append("accepted_differs_from_issuance:" + mh[:12]); continue
            except Exception as e: P.append("materialization_verify_raised:%s:%s" % (mh[:12], type(e).__name__)); continue
            if subj in seen_subject: P.append("duplicate_subject:" + subj); continue
            seen_subject[subj] = mh; declared = scope.get(subj)
            if not declared: P.append("core_scope_keys_absent:" + subj); continue
            okey = OBS + mh + ".json"
            obs = strict_observed(rows.get(okey), mh)      # R102: the Tracker's OWN strict reader semantics (see `strict_observed`), never a lenient `json.loads(...)["keys"]`
            if obs is None: P.append("observed_absent_or_malformed:" + mh[:12])
            elif obs != declared: P.append("observed_differs_from_core:" + mh[:12])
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
        for subj in sorted(subjects - have_subj): P.append("subject_lost:" + subj)      # R100: a subject the Core journal or the Tracker issuance knows but the accepted set no longer holds (whole sets that vanish together are still bounded)
        known = set(plan)
        for k in rows:      # keys inside the four namespaces that belong to no accepted identity (a stored value of a non-accepted materialization is neither required nor tolerated)
            for ns, tail in ((SV, lambda x: x[len(SV):].split("/")[0]), (OBS, lambda x: x[len(OBS):].rsplit(".json", 1)[0])):
                if k.startswith(ns) and tail(k) not in known and tail(k) not in {a[len(ACC):] for a in acc}: P.append("unexpected_unaccepted:" + k[-24:])
    except Exception as e: P.append("derive_raised:" + type(e).__name__)
    return plan, sorted(set(P))
def digest(plan): return hashlib.sha256(json.dumps({mh: {"a": p["artifact"], "o": p["observed"], "s": {k: hashlib.sha256(v).hexdigest() for k, v in sorted(p["stored"].items())}} for mh, p in sorted(plan.items())}, sort_keys=True).encode()).hexdigest()
