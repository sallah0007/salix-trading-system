"""R53 independent verification of ONE PendingRow step: is the proposed full state tuple the DECLARED legal successor of the exact predecessor tuple under the exact inputs?
Producer/independent byte-hash equality alone does not show that; this re-derives the successor through SUPPLIED independent ports and compares bytes.
Imports only stdlib and this verifier's own modules. It shares NO code with tracker/materialization/state_rows (own shape/finite checks, own projection rule).
SUPPLIED (held when unbound; nothing defaulted or invented): `reference_step(prior_values|None, inputs)` = the independent reference implementation of the profile's declared program
(profile math is source-owned, so tests use UNADMITTED SIM instances); `decode`/`encode` = the STATE_TUPLE codec (D13 bytes unadmitted); `resolve_inputs(declared)` re-reads the actual
inputs as {"declared": [(ref, hash, value), ...]} (None => INSUFFICIENT_EVIDENCE, never PASS) and `input_symbols` = the SUPPLIED symbol -> declared-input-index mapping from which the evaluation values are derived (None = held = INSUFFICIENT_EVIDENCE; never guessed); `recompute_row_hash(row)` = the independent row hash. LIMIT: this layer cannot recompute an input VALUE's hash (the input-hash rule is
not defined here), so it binds inputs by the declared (ref, hash) pairs the resolver echoes, and states that limit in the result subject."""
import hashlib, math, struct
from .independent_typed_receipt import matches_typed_pass
from .verification_result import _issue_result, PASS, FAIL, INSUFFICIENT_EVIDENCE

SCOPE_ROW_STEP = "COMPONENT_ROW_STEP_V1"
ROW_STEP_PROFILE = frozenset(("schema_well_formed", "row_hash_recomputed", "predecessor_linkage", "predecessor_state_canonical", "inputs_reread_and_bound",
                              "successor_state_equals_reference", "projection_equals_reference", "schema_identity_registry_bound", "invariants_evaluated"))
HELD_CHECKS = frozenset(("schema_identity_registry_bound", "invariants_evaluated"))      # a False here means the evidence is UNAVAILABLE (INSUFFICIENT_EVIDENCE), not that a rule failed
INPUT_VALUE_HASH_LIMIT = "INPUT_VALUE_HASH_RULE_NOT_DEFINED_BINDING_BY_DECLARED_REF_HASH_ONLY"
def _hash_ok(h): return type(h) is str and len(h) == 64 and all(c in "0123456789abcdef" for c in h)
def _snap(x):
    """Own deep snapshot of plain data (dict/list/tuple/str/int/float/bool/bytes/None); anything else is carried by reference (rows are frozen; refs are frozen)."""
    if isinstance(x, dict): return {k: _snap(v) for k, v in x.items()}
    if isinstance(x, list): return [_snap(v) for v in x]
    if isinstance(x, tuple): return tuple(_snap(v) for v in x)
    return x
_REQ = {"COMPONENT_NAME", "COMPONENT_TYPE", "SHAPE_RANK", "SHAPE_DIMENSIONS", "PUBLISHED"}
_DIMS = {"BINARY64_SCALAR": 0, "FIXED_VECTOR_BINARY64": 1, "FIXED_MATRIX_BINARY64": 2}

def _f(x):
    if type(x) is not float or not math.isfinite(x): raise ValueError("non-finite or non-float element")
    return 0.0 if x == 0.0 else x
def _shape(c, v):
    t, d = c["COMPONENT_TYPE"], list(c["SHAPE_DIMENSIONS"])
    if t == "BINARY64_SCALAR": return _f(v)
    if t == "FIXED_VECTOR_BINARY64":
        if not isinstance(v, (list, tuple)) or len(v) != d[0]: raise ValueError("vector shape")
        return tuple(_f(x) for x in v)
    if not isinstance(v, (list, tuple)) or len(v) != d[0] or any(not isinstance(r, (list, tuple)) or len(r) != d[1] for r in v): raise ValueError("matrix shape")
    return tuple(tuple(_f(x) for x in r) for r in v)
def _schema_ok(schema):
    if not isinstance(schema, (list, tuple)) or not schema: return False
    names = set()
    for c in schema:
        try:
            if not isinstance(c, dict) or not _REQ <= set(c) or not set(c) <= _REQ | {"INVARIANT_REF"}: return False          # SHAPE_RANK is MANDATORY (Annex STATE_COMPONENTS); unknown fields refused
            n, t, d, rk = c["COMPONENT_NAME"], c["COMPONENT_TYPE"], c["SHAPE_DIMENSIONS"], c["SHAPE_RANK"]
            if type(rk) is not int or not 0 <= rk <= 255 or t not in _DIMS or rk != _DIMS[t]: return False                  # rank: integer (not bool), coherent with the component type
            if not (isinstance(n, str) and n) or n in names or t not in _DIMS or not isinstance(c["PUBLISHED"], bool): return False
            if not isinstance(d, (list, tuple)) or len(d) != rk or any(type(x) is not int or x < 1 or x >= 2 ** 32 for x in d): return False
            names.add(n)
        except Exception: return False
    return True
def _state(schema, values):
    if not isinstance(values, dict) or set(values) != {c["COMPONENT_NAME"] for c in schema}: raise ValueError("state name set")
    return {c["COMPONENT_NAME"]: _shape(c, values[c["COMPONENT_NAME"]]) for c in schema}
def _ordered(schema, st): return {c["COMPONENT_NAME"]: st[c["COMPONENT_NAME"]] for c in schema}

def _norm(x):
    if isinstance(x, dict): return {k: _norm(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [_norm(v) for v in x]
    return x
_IDENT = ("feature_id", "feature_version", "quant_manifest_hash", "instrument_id", "timeframe_id", "materialization_version", "state_schema_version",
          "logical_encoding_version", "arithmetic_contract_version")

def verify_row_step(*, row, predecessor, schema, reference_step, decode, encode, resolve_inputs, input_symbols, recompute_row_hash, expect_row_hash, schema_registry=None, invariant_resolver=None, typed_manifest_check=None, typed_certification=None, typed_projection=None, gate_dependency_check=None, requested_expression=None):
    schema = _snap(schema); input_symbols = _snap(input_symbols)      # R53: snapshot what is validated; a supplied port can never change it afterwards
    checks, reasons = [], []
    subject = {"row_content_hash": str(expect_row_hash), "state_tuple_sha256": hashlib.sha256(getattr(row, "state_tuple", b"") if isinstance(getattr(row, "state_tuple", b""), bytes) else b"").hexdigest(),
               "predecessor_row_hash": "" if getattr(row, "predecessor_row_hash", None) is None else row.predecessor_row_hash.hex(), "input_binding_limit": INPUT_VALUE_HASH_LIMIT,
               "published_projection_bits": (lambda v: v.hex() if type(v) is bytes else "")(getattr(row, "published_projection_bits", None)), "step_index": (lambda v: str(v) if type(v) is int else "")(getattr(row, "step_index", None))}      # R74: the result also names the row's projection bits and step index so a consumer can bind it to the STORED row
    def chk(name, ok, why=""):
        checks.append((name, bool(ok)))
        if not ok: reasons.append("%s%s" % (name, (":" + why) if why else ""))
        return bool(ok)
    held = set()
    def done(status):
        if status == PASS and held: status = INSUFFICIENT_EVIDENCE            # an unavailable binding/stage is never an automatic satisfaction
        return _issue_result(status, SCOPE_ROW_STEP, subject, checks, reasons)
    def pad(): [checks.append((n, False)) for n in sorted(ROW_STEP_PROFILE) if n not in dict(checks)]
    if not chk("schema_well_formed", _schema_ok(schema)): pad(); return done(FAIL)
    # the declared schema must be the one the governed registry reads back for THIS row's state_schema_version (not a caller's version string)
    reg_ok = False
    if schema_registry is None: subject["schema_identity"] = "UNBOUND_HELD"; held.add("schema_identity_registry_bound")
    else:
        try: got = schema_registry(row.state_schema_version)
        except Exception as e: got = False; reasons.append("schema_registry:%s" % type(e).__name__)
        if got is None: subject["schema_identity"] = "NOT_REGISTERED_HELD"; held.add("schema_identity_registry_bound")        # nothing to compare against: unavailable, not a failed rule
        elif got is False: subject["schema_identity"] = "REGISTRY_READBACK_FAILED"
        elif not _schema_ok(got): subject["schema_identity"] = "REGISTRY_READBACK_MALFORMED"; reasons.append("schema_registry:READBACK_NOT_A_WELL_FORMED_SCHEMA")      # the readback must itself be a well-formed schema (bool is not an int rank/dimension, 1.0 is not an int, integer 1 is not PUBLISHED, which is BOOL; True itself is a valid BOOL) before any comparison can grant a binding
        else: reg_ok = _norm(got) == _norm(schema); subject["schema_identity"] = "REGISTRY_BOUND" if reg_ok else "REGISTRY_MISMATCH"
    chk("schema_identity_registry_bound", reg_ok)
    try: rh = recompute_row_hash(row)
    except Exception as e: rh = None; reasons.append("row_hash_port:%s" % type(e).__name__)
    if not chk("row_hash_recomputed", _hash_ok(rh) and _hash_ok(expect_row_hash) and rh == expect_row_hash): pad(); return done(FAIL)          # R74: exact lowercase 64-hex str on both sides (a bool/bytes/subclass or a constant from a misconfigured port is not a recomputed hash)
    typed_decl = None; th_a = None; one_expr = None
    if typed_manifest_check is not None:                                  # R55: OPTIONAL supplied typed-manifest binding (mapped + persisted + independently re-verified typed manifest agrees with the row identity). Absent = the legacy SIM route, unchanged and NOT a typed binding; present = an extra check that must pass (never a default mapping)
        typed_decl = None
        eo0 = getattr(typed_manifest_check, "expression_of", None); ce = getattr(typed_manifest_check, "check_expression", None); de = getattr(typed_manifest_check, "declared_for_expression", None)
        if callable(eo0) and callable(ce) and callable(de):                # R74: ONE immutable expression for this row step: read ONCE from the supplied port, compared with the REQUESTED accepted expression (when supplied), then used for the typed binding, the declared invariants and the certification below; never re-read per stage
            try: one_expr = eo0(row)
            except Exception as e: one_expr = None; reasons.append("typed_expression:%s" % type(e).__name__)
            if type(one_expr) is not str or not one_expr: tm_ok, tm_why, one_expr = False, "TYPED_ROW_EXPRESSION_UNAVAILABLE", None
            elif requested_expression is not None and (type(requested_expression) is not str or one_expr != requested_expression): tm_ok, tm_why = False, "TYPED_ROW_EXPRESSION_NOT_THE_REQUESTED_ACCEPTED_MANIFEST"
            else:
                try: th_a = ce(row, one_expr); tm_ok, tm_why = True, ""
                except Exception as e: tm_ok, tm_why = False, getattr(e, "code", type(e).__name__)
            if tm_ok:
                try: got_d = de(row, one_expr)
                except Exception as e: got_d = None; reasons.append("typed_declared_invariants:%s" % type(e).__name__)
                if type(got_d) is tuple and len(got_d) == 2 and type(got_d[0]) is str and got_d[0] == th_a and type(got_d[1]) is tuple: typed_decl = got_d[1]
                else: held.add("typed_invariant_declarations_enumerated"); subject["typed_invariant_declarations"] = "NOT_ENUMERABLE_HELD"
        else:                                                              # legacy supplied check without the single-expression surface: unchanged behaviour
            try: th_a = typed_manifest_check(row); tm_ok, tm_why = True, ""
            except Exception as e: tm_ok, tm_why = False, getattr(e, "code", type(e).__name__)
            if tm_ok:                                                          # the typed manifest's own DECLARED invariant refs (Annex p112 INVARIANT_PROGRAM_REFS) must not vanish: enumerate them from the same bound manifest, or HOLD
                dfn = getattr(typed_manifest_check, "declared_invariants", None)
                try: got_d = dfn(row) if callable(dfn) else None
                except Exception as e: got_d = None; reasons.append("typed_declared_invariants:%s" % type(e).__name__)
                if type(got_d) is tuple and len(got_d) == 2 and type(got_d[0]) is str and got_d[0] == th_a and type(got_d[1]) is tuple: typed_decl = got_d[1]
                else: held.add("typed_invariant_declarations_enumerated"); subject["typed_invariant_declarations"] = "NOT_ENUMERABLE_HELD"
        chk("typed_manifest_bound", tm_ok, tm_why); subject["typed_manifest_binding"] = "BOUND" if tm_ok else "REFUSED_OR_HELD"
    if typed_certification is not None:                                  # R56: OPTIONAL supplied s27 typed certification of the row's OWN typed manifest (step cover, golden vectors, ...) via the SAME expression->typed relation; absent = legacy route, not typed-certified
        tcs, tcw = "HELD", "NOT_EVALUATED"
        eo = getattr(typed_manifest_check, "expression_of", None)
        if typed_manifest_check is None or not callable(eo): tcw = "NO_TYPED_MANIFEST_BINDING_TO_CERTIFY_AGAINST"
        elif one_expr is None and getattr(typed_manifest_check, "check_expression", None) is not None and getattr(typed_manifest_check, "declared_for_expression", None) is not None: tcw = "TYPED_ROW_EXPRESSION_NOT_BOUND"      # R74: the single-expression route failed to bind one: nothing is certified against a re-read
        else:
            try:
                expression = one_expr if one_expr is not None else eo(row)
                r = typed_certification(expression)
                tcs, tcw = getattr(r, "status", None), ";".join(getattr(r, "reasons", ()))[:200]
            except Exception as e: tcs, tcw = "HELD", "typed_certification:%s" % type(e).__name__
            if type(tcs) is not str or tcs not in ("PASS", "FAIL", "HELD"): tcs, tcw = "HELD", "RESULT_NOT_A_CERTIFICATION_STATUS"
            if tcs == "PASS" and not matches_typed_pass(r, expression, th_a):
                tcs, tcw = "FAIL", "CERTIFICATION_NOT_FOR_THIS_ROWS_TYPED_MANIFEST"
        if tcs == "HELD": held.add("typed_certification_passed"); subject["typed_certification"] = "HELD"
        else: subject["typed_certification"] = tcs
        chk("typed_certification_passed", tcs == "PASS", tcw)
    if one_expr is not None:                                              # R74: a supplied expression port that answers differently on a second read is unstable evidence: refused (the single bound value is never silently preferred)
        try: again = eo0(row)
        except Exception: again = None
        chk("typed_expression_stable", type(again) is str and again == one_expr, "supplied expression port answered differently on a second read")
    ok = (predecessor is None) == (row.predecessor_row_hash is None) and (predecessor is None) != (row.state_origin_ref is None)
    prior = None
    if ok and predecessor is not None:
        try: ph_re = recompute_row_hash(predecessor); ok = _hash_ok(ph_re) and ph_re == row.predecessor_row_hash.hex() and row.step_index == predecessor.step_index + 1 and all(getattr(row, k) == getattr(predecessor, k) for k in _IDENT)
        except Exception: ok = False
    chk("predecessor_linkage", ok)
    gated = getattr(row, "speculation_mode", None) == "GATED_ONE_STEP"; gh = getattr(row, "gate_dependency_hash", None)          # R56 (Typed Annex p357-358 / p415-416: GATE_DEPENDENCY_HASH required IFF gated). Presence is checked here directly; the VALUE relation is source-owned and only a SUPPLIED port can decide it - no hash equality is invented.
    if gated != (gh is not None) or (gated and (type(gh) is not bytes or len(gh) != 32)): chk("gate_presence_consistent", False, "gate hash must be present (32 bytes) iff GATED_ONE_STEP"); subject["gate_dependency"] = "PRESENCE_INCONSISTENT"
    elif gated:
        if gate_dependency_check is None: held.add("gate_dependency_verified"); chk("gate_dependency_verified", False, "no supplied gate dependency relation"); subject["gate_dependency"] = "RELATION_NOT_SUPPLIED_HELD"      # a gated row never PASSes independent verification on presence alone
        else:
            try: gok = gate_dependency_check(row)
            except Exception as e: gok = False; reasons.append("gate_dependency_check:%s" % type(e).__name__)
            if gok is None: held.add("gate_dependency_verified"); chk("gate_dependency_verified", False, "relation port returned no verdict"); subject["gate_dependency"] = "RELATION_PORT_NO_VERDICT_HELD"
            else: chk("gate_dependency_verified", gok is True, "" if gok is True else "relation not verified"); subject["gate_dependency"] = "RELATION_VERIFIED_SUPPLIED" if gok is True else "RELATION_NOT_VERIFIED"
    pc = True
    if predecessor is not None and ok:
        try:
            prior = _state(schema, decode(predecessor.state_tuple)); pc = encode(_ordered(schema, prior)) == predecessor.state_tuple
        except Exception as e: pc = False; reasons.append("predecessor_decode:%s" % type(e).__name__)
    chk("predecessor_state_canonical", pc and ok)
    try: res = resolve_inputs(tuple(row.input_refs_and_hashes))
    except Exception as e: res = None; reasons.append("input_port:%s" % type(e).__name__)
    if res is None:
        chk("inputs_reread_and_bound", False, "inputs could not be re-read"); pad(); return done(INSUFFICIENT_EVIDENCE)
    vals = None
    try:
        decl = _snap(list(res["declared"]))
        bound = tuple((r, h) for r, h, _ in decl) == tuple(row.input_refs_and_hashes)
        if input_symbols is None: bound = False; reasons.append("input_symbol_mapping_not_supplied_held")
        elif bound:                                              # evaluation values are DERIVED from the bound re-read payloads through the SUPPLIED symbol -> declared-input mapping; no second value carrier exists
            if not isinstance(input_symbols, dict) or not input_symbols or any(not isinstance(k, str) or type(i) is not int or not 0 <= i < len(decl) for k, i in input_symbols.items()): bound = False; reasons.append("input_symbol_mapping_invalid")
            else: vals = {k: decl[i][2] for k, i in input_symbols.items()}
    except Exception: bound = False
    if input_symbols is None and res is not None:
        chk("inputs_reread_and_bound", False, "symbol mapping held"); pad(); return done(INSUFFICIENT_EVIDENCE)
    chk("inputs_reread_and_bound", bound and vals is not None)
    mh = getattr(reference_step, "manifest_hash", None)                    # R56: a reference step built from a typed manifest's OWN programs declares that manifest's hash; it must be the manifest this row is bound to (Parent p622 exact QUANT_MANIFEST_HASH). A plain callable declares nothing: the legacy SIM route is unchanged.
    if mh is not None:
        pid = getattr(reference_step, "program_identities", None)
        chk("reference_programs_bound_to_row_manifest", type(mh) is str and mh == row.quant_manifest_hash.hex() and (typed_manifest_check is None or mh == th_a), "program manifest %s" % (mh if type(mh) is str else "?")[:16])
        subject["reference_program_manifest_hash"] = str(mh); subject["reference_program_identities"] = ",".join("%s=%s" % kv for kv in sorted(pid.items())) if isinstance(pid, dict) else "NOT_DECLARED"
    exp, ok_state, ok_proj = None, False, False
    if bound and vals is not None and pc and ok:
        try:
            exp = _state(schema, reference_step(None if prior is None else _snap(prior), _snap(vals)))
            ok_state = encode(_ordered(schema, exp)) == row.state_tuple
            pub = [c for c in schema if c["PUBLISHED"]]
            ok_proj = len(pub) == 1 and pub[0]["COMPONENT_TYPE"] == "BINARY64_SCALAR" and row.published_projection_name == pub[0]["COMPONENT_NAME"] and row.published_projection_bits == struct.pack(">d", exp[pub[0]["COMPONENT_NAME"]])
            if typed_projection is not None:                                  # R56: OPTIONAL supplied typed PROJECTION evaluator (an independent implementation of the manifest's declared projection program, bound to the row's typed manifest). It must reproduce the row's EXISTING single name/bits (and replaces the schema single-scalar name rule, since PROJECTION_NAME is manifest-declared). Absent = legacy rule only.
                mhp = getattr(typed_projection, "manifest_hash", None)
                if type(mhp) is not str: held.update(("typed_projection_bound_to_row_manifest", "projection_equals_reference")); chk("typed_projection_bound_to_row_manifest", False, "evaluator declares no manifest hash"); ok_proj = False
                else:
                    chk("typed_projection_bound_to_row_manifest", mhp == row.quant_manifest_hash.hex() and (typed_manifest_check is None or mhp == th_a), "projection manifest %s" % mhp[:16])
                    try: got = typed_projection(_snap(exp))
                    except Exception as e: got = None; reasons.append("typed_projection:%s" % type(e).__name__)
                    if got is None: held.update(("typed_projection_equals_row", "projection_equals_reference")); tp_ok = False
                    else: tp_ok = isinstance(got, tuple) and len(got) == 2 and type(got[0]) is str and type(got[1]) is bytes and got[0] == row.published_projection_name and got[1] == row.published_projection_bits
                    chk("typed_projection_equals_row", tp_ok); ok_proj = tp_ok and ("typed_projection_bound_to_row_manifest", True) in checks            # the typed route replaces the schema-name rule: PROJECTION_NAME (Annex p111) is a manifest-declared name, not the state component name
        except Exception as e: reasons.append("reference_step:%s" % type(e).__name__)
    chk("successor_state_equals_reference", ok_state); chk("projection_equals_reference", ok_proj)
    # declared INVARIANT checks (Parent generic runtime: after independent verification, before canonical acceptance). An applicable declared rule that cannot be resolved is HELD, never satisfied.
    refs = []
    for c in schema:
        r = c.get("INVARIANT_REF")
        if r is not None and r not in refs: refs.append(r)
    for _n, r in (typed_decl or ()):
        if r not in refs: refs.append(r)                                    # declared by the typed manifest: evaluated through the SAME supplied resolver, never skipped
    if typed_decl: subject["typed_declared_invariant_count"] = len(typed_decl)
    inv_ok = True
    if not refs: subject["invariants"] = "NONE_DECLARED"
    elif exp is None: inv_ok = False; subject["invariants"] = "NOT_EVALUATED_NO_VERIFIED_STATE"
    else:
        hashes = []
        for r in refs:
            try: got = None if invariant_resolver is None else invariant_resolver(r)
            except Exception as e: got = None; reasons.append("invariant_resolver:%s" % type(e).__name__)
            if got is not None and not (isinstance(got, tuple) and len(got) in (2, 3)): got = False                                          # malformed response: refuse (not held)
            if got is None or (got is not False and got[0] is None): inv_ok = False; held.add("invariants_evaluated"); subject["invariants"] = "UNRESOLVED_HELD"; reasons.append("invariant_identity_absent" if got is not None else "invariant_unresolved"); break
            if got is False: inv_ok = False; subject["invariants"] = "INVARIANT_RESOLVER_RESPONSE_MALFORMED"; reasons.append("invariant_response_malformed"); break
            ph, prog = got[0], got[1]
            if type(ph) is not bytes or len(ph) != 32 or not callable(prog): inv_ok = False; subject["invariants"] = "INVARIANT_IDENTITY_MALFORMED"; reasons.append("invariant_identity_malformed"); break      # a label that is not a 32-byte hash is never an identity
            if len(got) == 3:                                                                                                                  # the resolver echoes WHAT it resolved: it must be the requested ref's type/id/version
                e = got[2]
                if (getattr(e, "ref_type", None), getattr(e, "target_id", None), getattr(e, "target_version", None)) != (r.ref_type, r.target_id, r.target_version): inv_ok = False; subject["invariants"] = "INVARIANT_RESOLVED_REF_MISMATCH"; reasons.append("invariant_resolved_ref_mismatch"); break
            if getattr(r, "target_hash", None) not in (None, ph): inv_ok = False; subject["invariants"] = "PROGRAM_HASH_MISMATCH"; reasons.append("invariant_program_hash_mismatch"); break
            try: v = prog(_snap(exp), None if prior is None else _snap(prior), _snap(vals))
            except Exception as e: v = None; reasons.append("invariant_program:%s" % type(e).__name__)
            if v is not True: inv_ok = False; subject["invariants"] = "RULE_FAILED" if v is False else "RULE_NOT_BOOLEAN"; break
            hashes.append(ph.hex() + (":PINNED" if getattr(r, "target_hash", None) == ph else ":RESOLVER_REPORTED_UNPINNED"))
        else: subject["invariants"] = "EVALUATED_PASS"; subject["invariant_program_hashes"] = ",".join(hashes)
    chk("invariants_evaluated", inv_ok)
    if held: pad_fail = [n for n, v in checks if not v and n not in held]; return done(FAIL if pad_fail else INSUFFICIENT_EVIDENCE)
    return done(PASS if all(v for _, v in checks) and ROW_STEP_PROFILE <= set(dict(checks)) else FAIL)
