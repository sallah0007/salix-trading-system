"""R56: OPTIONAL SUPPLIED typed CERTIFICATION seam for the EXISTING Tracker intake route (Parent V1.2 s27 'CERTIFICATION' stage and s28 GENERIC PROGRAM CERTIFICATION; native-export anchors, not ordinals). It is NOT a second registration path or lifecycle object: `TrackerPipeline` calls it at its existing CERTIFICATION stage, BEFORE materialization, and a non-PASS result refuses there (no claim consumed beyond the existing reserve, no materialization, no acceptance).
It is bound to the SAME exact typed manifest the existing `TypedManifestBinding` maps/loads/re-verifies for the accepted expression manifest. Every certification input is a SUPPLIED port: schema/program compatibility, step-class resolution, transition class, classifier and projection outputs, invariant typecheck, supported operator set, refit and Health definitions, golden vectors and the two evaluator implementations.
No grammar, opcode, code table, step class, classifier, projection, vector, profile or default is defined here. A missing/unanswering port is HELD (INSUFFICIENT_EVIDENCE), a false/mismatching answer FAILs; neither is ever read as PASS. A PASS is a FUNCTION-IDENTITY result over SUPPLIED inputs: it does NOT show independent authorship of the two implementations, that the supplied inputs are the governed source instances, or 'no arbitrary code / no undeclared I/O' (Python callables cannot prove it), and `qualified` is always False. Candidate/SIM; clears no gate."""
from dataclasses import dataclass, replace
from typing import Tuple
from ..errors import Refusal
from ..storage.byte_primitives import canonical_bytes, domain_hash
from .typed_program_runtime import certify_step_cover, golden_vector_gate, PASS, FAIL, HELD
DOMAIN = "SALIX_TYPED_CERTIFICATION_CANDIDATE_V1"
BOOL_PORTS = (("state_schema_compatible", "STATE_SCHEMA_PROGRAM_STATE_TYPES"), ("parameter_schema_compatible", "PARAMETER_SCHEMA_PROGRAM_PARAMETERS"), ("input_dependencies_compatible", "INPUT_DEPENDENCIES_PROGRAM_INPUTS"),
              ("invariants_typecheck", "INVARIANT_PROGRAMS_TYPECHECK"), ("operator_set_supported", "OPERATORS_IN_SHARED_EVALUATOR_SET"), ("refit_rule_valid", "PARAMETER_GENERATION_REFIT_RULE_VALID"), ("health_definitions_valid", "HEALTH_PROFILE_METRIC_DEFINITIONS_VALID"))
LIMITS = (("IMPLEMENTATION_INDEPENDENCE", "IDENTITY_CHECK_ONLY_NOT_INDEPENDENT_AUTHORSHIP"), ("INPUTS", "SUPPLIED_NOT_SOURCE_INSTANCES"), ("NO_ARBITRARY_CODE_NO_UNDECLARED_IO", "NOT_PROVABLE_FOR_PYTHON_CALLABLES"))
@dataclass(frozen=True)
class TypedCertification:
    status: str; checks: Tuple[Tuple[str, str, str], ...]; typed_manifest_hash: str; cert_hash: str; qualified: bool = False; limits: Tuple[Tuple[str, str], ...] = LIMITS
    expression_manifest_hash: str = ""
    @property
    def reasons(self): return tuple("%s:%s:%s" % c for c in self.checks if c[1] != PASS)
def _ask(ports, name, *a):
    """-> (status, why) for a supplied boolean port: absent/raising/non-bool = HELD, exact False = FAIL, exact True = PASS."""
    f = ports.get(name)
    if not callable(f): return HELD, "PORT_MISSING"
    try: r = f(*a)
    except Exception as e: return HELD, "PORT_RAISED:" + type(e).__name__
    if r is True: return PASS, ""
    if r is False: return FAIL, "FALSE"
    return HELD, "ANSWER_NOT_BOOL"
def _ids(got):
    """R83: ONE well-formed collection of exact VERSION_ID strings per answer -> (tuple, "") or (None, why). Exact list/tuple only (a bare str, set, bytes, generator or subclass is not a collection answer); every element an exact `str` (no subclass, bytes or bytearray), strictly UTF-8 encodable and 1..128 encoded bytes (checked BEFORE any equality); duplicates are kept (the one-to-one cover check reports them). The tuple is a detached copy, so a later change to the answered object cannot move the checked population."""
    if type(got) not in (list, tuple): return None, "ANSWER_NOT_EXACT_LIST_OR_TUPLE"
    out = tuple(got)
    for x in out:
        if type(x) is not str: return None, "ELEMENT_NOT_EXACT_STR"
        try: n = len(x.encode("utf-8"))
        except UnicodeEncodeError: return None, "ELEMENT_NOT_UTF8"
        if not 1 <= n <= 128: return None, "ELEMENT_LENGTH_OUT_OF_BOUNDS"
    return out, ""
def _element_problem(why): return why.startswith("ELEMENT_")
def _subset(ports, name, label, declared, *a):
    f = ports.get(name)
    if not callable(f): return HELD, "PORT_MISSING"
    try: got = f(*a)
    except Exception as e: return HELD, "PORT_RAISED:" + type(e).__name__
    if got is None: return HELD, "UNRESOLVED"
    got, why = _ids(got)
    if got is None: return (FAIL if _element_problem(why) else HELD), why
    if declared is None: return HELD, "DECLARED_SET_UNRESOLVED"
    bad = [x for x in got if x not in declared]
    return (FAIL, "UNDECLARED_" + label + ":" + ",".join(sorted(bad))) if bad else (PASS, "")
def certify_typed_manifest(typed_hash, manifest, ports):
    ck = []
    def put(n, st, why=""): ck.append((n, st, why))
    for port, n in BOOL_PORTS: put(n, *_ask(ports, port, manifest))
    # ONE resolution of STEP_CLASS_SET per certification attempt, detached and then used for BOTH coverage and classifier-output membership (a port that answers differently on a second call can never give the two checks different populations).
    rsc, unresolved = ports.get("resolve_step_classes"), None
    if not callable(rsc): raw, unresolved = None, "PORT_MISSING"
    else:
        try: raw = rsc(manifest.step_class_set_ref)
        except Exception as e: raw, unresolved = None, "PORT_RAISED:" + type(e).__name__
    classes, bad_classes = None, False
    if raw is not None:
        # R83: the answer is read ONCE into a detached tuple (an iterable object is iterated once, as before) and every element must be an exact, UTF-8, 1..128-byte `str`; a bare str/bytes, a non-iterable or a bad element is a FAIL with an EMPTY population (never a positive, never char-iterated)
        if isinstance(raw, (str, bytes, bytearray, set, frozenset, dict)): classes, bad_classes, unresolved = (), True, "CLASS_SET_ANSWER_NOT_A_COLLECTION"
        else:
            try: seq = tuple(raw)
            except TypeError: seq = None
            except Exception as e: raw, unresolved = None, "PORT_RAISED:" + type(e).__name__
            if raw is not None:
                classes, why = _ids(seq) if seq is not None else (None, "CLASS_SET_ANSWER_NOT_ITERABLE")
                if classes is None: classes, bad_classes, unresolved = (), True, why
    if bad_classes: put("STEP_CLASS_SET_TRANSITION_PROGRAM_REFS_ONE_TO_ONE", FAIL, unresolved)
    elif callable(ports.get("transition_class_of")) and (raw is not None or unresolved is None):
        st, why, _ = certify_step_cover(manifest, resolve_step_classes=lambda ref: classes, transition_class_of=ports["transition_class_of"]); put("STEP_CLASS_SET_TRANSITION_PROGRAM_REFS_ONE_TO_ONE", st, ";".join(why))
    else: put("STEP_CLASS_SET_TRANSITION_PROGRAM_REFS_ONE_TO_ONE", HELD, unresolved or "PORT_MISSING")
    put("STEP_CLASSIFIER_RETURNS_ONLY_DECLARED_CLASSES", *_subset(ports, "classifier_outputs", "CLASSES", classes, manifest.step_classifier_ref))
    proj = ports.get("declared_projections")
    try: declared_p = None if not callable(proj) else proj(manifest.published_projection_set_ref)
    except Exception: declared_p = None
    declared_p = None if declared_p is None else _ids(declared_p)[0]
    if declared_p is not None and not declared_p: declared_p = None                       # R83: an empty declared set is HELD, never assumed to mean "nothing is declared, so anything passes"
    st, why = HELD, "PORT_MISSING"
    if callable(ports.get("projection_outputs")):
        sts = [_subset(ports, "projection_outputs", "PROJECTIONS", declared_p, n, r) for n, r in manifest.projection_program_refs]
        st, why = (FAIL if any(s == FAIL for s, _ in sts) else HELD if any(s == HELD for s, _ in sts) else PASS), ";".join(w for _, w in sts if w)
        if not sts: st, why = HELD, "NO_PROJECTION_PROGRAMS_DECLARED_NOT_ASSUMED_EMPTY_OK"
    put("PROJECTION_PROGRAMS_EMIT_ONLY_DECLARED_PROJECTIONS", st, why)
    g = ports.get("golden_vectors"); a, b = ports.get("impl_a"), ports.get("impl_b")
    if not callable(g): put("GOLDEN_VECTORS_TWO_IMPLEMENTATIONS_BIT_EXACT", HELD, "PORT_MISSING")
    else:
        try: vec = g(manifest.golden_vector_set_ref)
        except Exception as e: vec = None; put("GOLDEN_VECTORS_TWO_IMPLEMENTATIONS_BIT_EXACT", HELD, "PORT_RAISED:" + type(e).__name__)
        else:
            bound = [getattr(x, "manifest_hash", None) for x in (a, b)]
            if any(x is None for x in bound): put("GOLDEN_VECTORS_TWO_IMPLEMENTATIONS_BIT_EXACT", HELD, "IMPLEMENTATION_NOT_DECLARED_BOUND_TO_A_MANIFEST_HASH")
            elif any(type(x) is not str or x != typed_hash for x in bound): put("GOLDEN_VECTORS_TWO_IMPLEMENTATIONS_BIT_EXACT", FAIL, "IMPLEMENTATION_BOUND_TO_ANOTHER_MANIFEST")        # 'same frozen manifest/programs/inputs'
            else:
                ca, cb = getattr(a, "__code__", None), getattr(b, "__code__", None); moved = []
                if not callable(a) or not callable(b) or a is b or ca is None or cb is None or ca is cb: s, w = golden_vector_gate(vec, a, b)      # the gate's own HELD for non-distinct / missing implementations, unchanged
                else:
                    def _still():      # R85: the binding is checked at EVERY actual invocation (before and after), never only once at the start: an implementation whose binding is changed by the other (or by itself) while the gate runs is not bound to this manifest
                        for x in (a, b):
                            if type(getattr(x, "manifest_hash", None)) is not str or x.manifest_hash != typed_hash: moved.append(1)
                    def ga(i):
                        _still(); r = a(i); _still(); return r
                    def gb(i):
                        _still(); r = b(i); _still(); return r
                    s, w = golden_vector_gate(vec, ga, gb)
                    if moved: s, w = FAIL, list(w) + ["IMPLEMENTATION_BINDING_CHANGED_DURING_CALLS"]
                    _still()
                    if moved and s != FAIL: s, w = FAIL, list(w) + ["IMPLEMENTATION_BINDING_CHANGED_DURING_CALLS"]
                put("GOLDEN_VECTORS_TWO_IMPLEMENTATIONS_BIT_EXACT", s, ";".join(w))
    status = FAIL if any(c[1] == FAIL for c in ck) else HELD if any(c[1] == HELD for c in ck) else PASS
    h = domain_hash(DOMAIN, canonical_bytes({"typed_manifest_hash": typed_hash, "status": status, "checks": [list(c) for c in ck]}))
    return TypedCertification(status, tuple(ck), typed_hash, h)
def typed_certification_port(binding, ports):
    """-> `cert(expression_manifest_hash)`: the SUPPLIED mapping + persisted/re-verified typed manifest (the SAME `TypedManifestBinding` the row route uses), then `certify_typed_manifest`. Unbound/absent/unpersisted mapping is HELD; a corrupt/foreign typed manifest FAILs."""
    if binding is None or not isinstance(ports, dict): raise Refusal("ports", code="TYPED_CERTIFICATION_PORT_MISSING")
    ports = dict(ports)
    def cert(expression_manifest_hash):
        try: th, m = binding.typed_hash_for(expression_manifest_hash)
        except Refusal as e:
            held = e.code.endswith("_HELD") or e.code == "TYPED_MANIFEST_NOT_PERSISTED"
            return TypedCertification(HELD if held else FAIL, (("TYPED_MANIFEST_MAPPED_PERSISTED_REVERIFIED", HELD if held else FAIL, e.code),), "", domain_hash(DOMAIN, canonical_bytes({"e": str(e.code)})))
        result = certify_typed_manifest(th, m, ports)
        body = dict(expression_manifest_hash=expression_manifest_hash, typed_manifest_hash=th,
                    status=result.status, checks=result.checks)
        return replace(result, expression_manifest_hash=expression_manifest_hash,
                       cert_hash=domain_hash(DOMAIN, canonical_bytes(body)))
    return cert
