"""R56: GENERIC mechanisms for Parent V1.2 s27/s28 (read this pass; native-export anchors 'CERTIFICATION: closed-grammar typecheck; all reachable step classes have transition programs ...' and 'GENERIC PROGRAM CERTIFICATION'): step-class cover, golden-vector gate on two independent implementations, and a typed reference step that evaluates the
typed manifest's OWN classifier/transition programs through a SUPPLIED program resolver. Nothing here defines a program grammar, opcode, numeric code, step-class instance, classifier, golden vector or program body: every one is a SUPPLIED port/instance (REAL instances HELD). Python callables cannot prove 'no arbitrary
plugin/code execution' or 'no undeclared I/O' (p28): that duty is NOT discharged here and the resolver owner carries it. Candidate/SIM; clears no gate."""
import copy, struct
from ..errors import Refusal
PASS, FAIL, HELD = "PASS", "FAIL", "HELD"
def _snap(x): return copy.deepcopy(x)

def certify_step_cover(manifest, *, resolve_step_classes, transition_class_of):
    """STEP_CLASS_SET <-> TRANSITION_PROGRAM_REFS one-to-one for every reachable class. `resolve_step_classes(step_class_set_ref)` -> iterable of class ids (None = unresolved); `transition_class_of(name, ref)` -> the class id that transition serves (None = unresolved). Returns (status, reasons, {class: (name, ref)})."""
    why = []
    try: classes = resolve_step_classes(manifest.step_class_set_ref)
    except Exception as e: classes = None; why.append("resolve_step_classes:%s" % type(e).__name__)
    if classes is None: return HELD, why + ["STEP_CLASS_SET_UNRESOLVED"], {}
    try: classes = list(classes)
    except TypeError: return FAIL, ["STEP_CLASS_SET_NOT_ITERABLE"], {}
    if not classes or any(type(c) is not str or not c for c in classes) or len(set(classes)) != len(classes): return FAIL, ["STEP_CLASS_SET_MALFORMED"], {}
    cover, held = {}, False
    for name, ref in manifest.transition_program_refs:
        try: c = transition_class_of(name, ref)
        except Exception as e: c = None; why.append("transition_class_of:%s" % type(e).__name__)
        if c is None: held = True; why.append("TRANSITION_CLASS_UNRESOLVED:%s" % name); continue
        if type(c) is not str or c not in classes: return FAIL, why + ["TRANSITION_FOR_UNDECLARED_CLASS:%s" % name], {}
        if c in cover: return FAIL, why + ["CLASS_HAS_TWO_TRANSITIONS:%s" % c], {}
        cover[c] = (name, ref)
    if held: return HELD, why, {}
    missing = [c for c in classes if c not in cover]
    if missing: return FAIL, why + ["CLASS_WITHOUT_TRANSITION:" + ",".join(sorted(missing))], {}
    return PASS, why, cover

def _program(resolver, ref):
    """(identity32, callable) for `ref` or a Refusal. Same discipline as the invariant resolver: a 32-byte identity, the echoed ref must be EXACTLY the requested one (types and every field incl. target_hash), a pinned target_hash must equal the resolved identity, and a non-None echoed target_hash must too."""
    try: got = resolver(ref)
    except Exception as e: raise Refusal(type(e).__name__, code="PROGRAM_RESOLVER_RAISED")
    if not (isinstance(got, tuple) and len(got) == 3): raise Refusal("shape", code="PROGRAM_UNRESOLVED_OR_MALFORMED")
    ph, prog, echo = got
    if type(ph) is not bytes or len(ph) != 32 or not callable(prog): raise Refusal("identity", code="PROGRAM_IDENTITY_MALFORMED")
    et, ei, ev, eh = (getattr(echo, n, None) for n in ("ref_type", "target_id", "target_version", "target_hash"))           # R81 F05: each echoed attribute is read ONCE (a lying property cannot answer differently the second time)
    rt, ri, rv, rh = (getattr(ref, n, None) for n in ("ref_type", "target_id", "target_version", "target_hash"))
    for got_, want_ in ((et, rt), (ei, ri), (ev, rv), (eh, rh)):                                                               # EXACT types and values: an equal bytearray or a str/bytes subclass is not the requested ref
        if type(got_) is not type(want_) or got_ != want_: raise Refusal("echo", code="PROGRAM_RESOLVED_REF_MISMATCH")
    if rh is not None and rh != ph: raise Refusal("hash", code="PROGRAM_HASH_MISMATCH")                                      # a PINNED request must equal the resolved identity
    if eh is not None and eh != ph: raise Refusal("echo hash", code="PROGRAM_ECHO_HASH_DIFFERS_FROM_RESOLVED_IDENTITY")        # R81: a contradictory echoed identity is refused even when the request was unpinned
    return ph, prog

def typed_reference_step(manifest, *, tables, resolve_step_classes, transition_class_of, program_resolver):
    """-> step(prior, inputs): the manifest's own STEP_CLASSIFIER program picks a DECLARED class, that class's TRANSITION program computes the successor state. Refuses to build unless the step cover is PASS. Plug the result in as `verify_row_step(reference_step=...)`. Returns (step, program_identities {ref-name: hex})."""
    st, why, cover = certify_step_cover(manifest, resolve_step_classes=resolve_step_classes, transition_class_of=transition_class_of)
    if st != PASS: raise Refusal(",".join(why), code="STEP_COVER_" + st)
    cls_hash, classifier = _program(program_resolver, manifest.step_classifier_ref)
    progs = {c: _program(program_resolver, ref) for c, (name, ref) in cover.items()}
    from ..schema import objects as O
    mh = O.manifest_hash(tables, manifest).hex()                                       # the program set belongs to THIS typed manifest; the verifier compares it with the manifest the row is bound to
    ids = {"classifier": cls_hash.hex(), **{c: p[0].hex() for c, p in progs.items()}}
    def _same(ref, want):                                                                # currentness: a resolver that now answers differently is refused, never silently followed
        got = _program(program_resolver, ref)[0]
        if got != want: raise Refusal(ref.target_id.hex(), code="PROGRAM_IDENTITY_CHANGED")
    def step(prior, inputs):
        _same(manifest.step_classifier_ref, cls_hash)
        c = classifier(_snap(prior), _snap(inputs))
        if type(c) is not str or c not in progs: raise Refusal(repr(c), code="STEP_CLASS_UNDECLARED")          # STEP_CLASSIFIER_REF returns only declared step classes
        _same(cover[c][1], progs[c][0])
        return _snap(progs[c][1](_snap(prior), _snap(inputs)))
    step.program_identities = ids; step.manifest_hash = mh
    return step

CATEGORIES = ("boundary", "signed_zero", "subnormal", "overflow", "domain_failure")        # Parent GLOBAL BINARY64 RULES: 'golden vectors include boundary, signed-zero, subnormal, overflow and domain-failure cases'
def _vector_copy(value):
    """Detach plain vector data without invoking supplier copy hooks."""
    if value is None or type(value) in (bool, int, float, str, bytes):
        return value
    if type(value) is dict:
        items = [(_vector_copy(k), _vector_copy(v)) for k, v in value.items()]
        items.sort(key=lambda kv: _typed_bytes(kv[0]))           # R84: a CANONICAL key order, so an implementation callback that observes dict order sees the SAME dict for the same corpus identity (identity already sorts keys)
        return dict(items)
    if type(value) is list:
        return [_vector_copy(x) for x in value]
    if type(value) is tuple:
        return tuple(_vector_copy(x) for x in value)
    raise TypeError("non-data vector member")


def golden_vector_gate(vectors, impl_a, impl_b):
    st, why, _outs = golden_vector_gate_traced(vectors, impl_a, impl_b); return st, why
def golden_vector_gate_traced(vectors, impl_a, impl_b):
    """vectors: list of {id, category, inputs, expect}; expect = ("OK", bytes) canonical bits, or ("REFUSE", code). Each implementation takes `inputs` and returns bytes or raises Refusal(code). Both must match the expectation BIT-EXACTLY. HELD unless all five categories are present and the two
    implementations are distinct function objects with distinct code objects (an IDENTITY check only: it cannot prove independent authorship). Returns (status, reasons)."""
    why = []
    if not callable(impl_a) or not callable(impl_b): return HELD, ["IMPLEMENTATION_MISSING"], ()
    ca, cb = getattr(impl_a, "__code__", None), getattr(impl_b, "__code__", None)
    if impl_a is impl_b or ca is None or cb is None or ca is cb: return HELD, ["IMPLEMENTATIONS_NOT_DISTINCT"], ()
    if vectors is None: return HELD, ["VECTORS_ABSENT"], ()
    if type(vectors) not in (list, tuple): return FAIL, ["VECTOR_MALFORMED"], ()
    try:
        vectors = _vector_copy(vectors)
    except (TypeError, RuntimeError):
        return FAIL, ["VECTOR_MALFORMED"], ()
    if not vectors: return HELD, ["VECTORS_ABSENT"], ()
    seen = set()
    for v in vectors:
        if not (isinstance(v, dict) and set(v) == {"id", "category", "inputs", "expect"}): return FAIL, ["VECTOR_MALFORMED"], ()
        if type(v["category"]) is not str or not v["category"]: return FAIL, ["VECTOR_MALFORMED"], ()
        e = v["expect"]
        if not (type(e) is tuple and len(e) == 2 and type(e[0]) is str and ((e[0] == "OK" and type(e[1]) is bytes) or (e[0] == "REFUSE" and type(e[1]) is str))): return FAIL, ["VECTOR_EXPECTATION_MALFORMED:%s" % (_idtext(v["id"]),)], ()
        seen.add(v["category"])
    if not set(CATEGORIES) <= seen: return HELD, ["CATEGORIES_MISSING:" + ",".join(c for c in CATEGORIES if c not in seen)], ()
    outs = []
    for tag, impl in (("A", impl_a), ("B", impl_b)):
        for v in vectors:
            try: got = ("OK", impl(_snap(v["inputs"])))
            except Refusal as r: got = ("REFUSE", r.code)
            except Exception as ex: got = ("RAISED", type(ex).__name__)
            outs.append((tag, v["id"], got))
            if type(got[1]) is not type(v["expect"][1]) or got != v["expect"]: why.append("%s_MISMATCH:%s" % (tag, _idtext(v["id"])))
    return (FAIL, why, tuple(outs)) if why else (PASS, [], tuple(outs))

def _idtext(x):
    """R86: a SAFE, setting-independent diagnostic text for a vector id (a huge integer id must not raise ValueError from str() under the interpreter's digit limit, nor print differently under another limit)"""
    if type(x) is int and x.bit_length() > 2000: return "BIGINT:%d:%s" % (x.bit_length(), __import__("hashlib").sha256(format(x, "x").encode("ascii")).hexdigest()[:16])
    try: return str(x)
    except Exception: return "UNPRINTABLE:" + type(x).__name__
def _typed_bytes(x):
    """deterministic TYPE-TAGGED encoding of plain vector data (R82): a different type with the same repr (1 vs 1.0 vs True vs '1' vs b'1') or a different container shape never collides; dict keys sorted by their own encoding"""
    if x is None: return b"N"
    t = type(x)
    if t is bool: return b"B1" if x else b"B0"
    if t is int:
        # R86: the encoding must NOT depend on sys.get_int_max_str_digits(): up to 2000 bits (602 decimal digits, below the smallest permitted limit of 640) the historical decimal form is kept byte-for-byte; larger integers ALWAYS use the hex form
        if x.bit_length() <= 2000: return b"I%d;" % x
        return b"IX" + format(x, "x").encode("ascii") + b";"
    if t is float: return b"F" + __import__("struct").pack(">d", x)
    if t is str: e = x.encode("utf-8", "surrogatepass"); return b"S%d:" % len(e) + e
    if t is bytes: return b"Y%d:" % len(x) + x
    if t is list or t is tuple: return (b"L" if t is list else b"T") + b"%d[" % len(x) + b"".join(_typed_bytes(i) for i in x) + b"]"
    if t is dict: items = sorted((_typed_bytes(k), _typed_bytes(v)) for k, v in x.items()); return b"D%d{" % len(items) + b"".join(k + v for k, v in items) + b"}"
    raise TypeError("non-data vector member")

def _const_bytes(x, seen, depth):
    """R96: a constant of a code object; a NESTED code object is hashed by CONTENT (never by repr, which carries a memory address)"""
    if type(x) is type((lambda: 0).__code__): return b"C" + _code_bytes(x, seen, depth)
    if type(x) in (tuple, list): return b"T%d[" % len(x) + b"".join(_const_bytes(i, seen, depth) for i in x) + b"]"
    try: return _typed_bytes(x)
    except TypeError: return b"R" + repr(x).encode("utf-8", "replace")      # frozenset / complex / Ellipsis: repr is stable for these
def _code_bytes(c, seen, depth, g=None):
    """R96: EVERYTHING in a code object that changes what it does: opcodes, the NAMES the opcodes index (co_names: a `clean(x)` and an `other(x)` call share identical opcodes), locals, cell/free variables, arity, flags, constants (nested code by content). Before R96 the fingerprint omitted co_names, so two different callees gave one fingerprint."""
    parts = [bytes(c.co_code), repr(c.co_names).encode(), repr(c.co_varnames).encode(), repr(c.co_freevars).encode(), repr(c.co_cellvars).encode(), b"%d:%d:%d:%d" % (c.co_argcount, c.co_kwonlyargcount, c.co_flags, getattr(c, "co_posonlyargcount", 0))]
    parts += [_const_bytes(k, seen, depth) for k in c.co_consts]
    if g is not None and depth > 0:
        for n in sorted(set(c.co_names)):      # a referenced module-level PYTHON function is part of what ran (its own code, bounded depth, cycle-safe); builtins, C functions, methods and attribute targets are NOT covered (stated limit)
            t = g.get(n)
            if type(t) is type(_code_bytes) and id(t) not in seen:
                seen.add(id(t)); parts.append(b"G" + n.encode() + b"=" + _fn_bytes(t, seen, depth - 1))
    return __import__("hashlib").sha256(b"\x00".join(parts)).digest()
def _fn_bytes(f, seen, depth):
    c = getattr(f, "__code__", None)
    cells = []
    for cell in (getattr(f, "__closure__", None) or ()):
        try: v = cell.cell_contents
        except ValueError: cells.append(b"EMPTY"); continue
        if type(v) is type(_code_bytes) and id(v) not in seen: seen.add(id(v)); cells.append(b"F" + _fn_bytes(v, seen, depth - 1))
        else:
            try: cells.append(_typed_bytes(v))
            except TypeError: cells.append(b"OPAQUE:" + type(v).__name__.encode())
    return _typed_bytes([getattr(f, "__module__", None) or "", getattr(f, "__qualname__", None) or "", _code_bytes(c, seen, depth, getattr(f, "__globals__", None)) if c is not None else b"", repr(getattr(f, "__defaults__", None)), repr(getattr(f, "__kwdefaults__", None)), b"".join(cells)])
def _impl_fingerprint(f):
    """R89/R96: a SUPPLIED-ONLY fingerprint of one implementation callback; it identifies what was RUN, it does not certify it and is NOT evidence of independence. R96 adds co_names/locals/flags, nested code by content, bound closure data and the code of referenced module-level Python functions (depth 3). NOT covered: builtins and C functions, attribute targets (`mod.f`), opaque closure objects, global DATA, and the interpreter itself."""
    if not callable(f): return None
    try: return __import__("hashlib").sha256(_fn_bytes(f, {id(f)}, 3)).hexdigest()
    except Exception: return None

def golden_corpus_evidence(vectors, impl_a, impl_b):
    """R81/R82 SEPARATE CANDIDATE EVIDENCE (not the governed certificate, whose bytes and digest are unchanged). The corpus is FROZEN ONCE, before any implementation callback runs; the gate verdict, the identity and every count are computed over that SAME frozen content, so an implementation that mutates the caller's vectors while it runs cannot make the verdict and the identity describe different corpora (R81 defect: verdict over a copy, identity over the later-mutated original). `corpus_identity` is a domain hash of a deterministic TYPE-TAGGED encoding (R81 used repr). An unfreezable corpus keeps the gate's own refusal and has no identity."""
    from ..storage.byte_primitives import domain_hash
    try: frozen = _vector_copy(vectors)
    except (TypeError, RuntimeError): frozen = None
    status, why, outs = golden_vector_gate_traced(vectors if frozen is None else frozen, impl_a, impl_b)
    ev = {"gate_status": status, "gate_reasons": tuple(why), "labels": ("CANDIDATE_EVIDENCE", "NOT_THE_GOVERNED_CERTIFICATE", "NO_ASSURANCE_AWARDED")}
    ev["run_binding"] = None      # R89: set below only when the corpus and BOTH implementation fingerprints exist; `corpus_identity` alone describes the supplied vectors, NOT what ran against them
    vs = frozen
    if type(vs) not in (list, tuple) or not vs:
        ev.update(corpus_identity=None, vector_count=0, distinct_input_expect_pairs=0, categories_sharing_one_example=()); return ev
    try: ident = domain_hash("TRK/GOLDEN_CORPUS_V2", _typed_bytes([(v["id"], v["category"], v["inputs"], v["expect"]) for v in vs]))
    except Exception: ident = None
    pairs, cats = {}, {}
    for v in vs:
        try: k = _typed_bytes((v["inputs"], v["expect"])); pairs.setdefault(k, set()).add(v["category"]); cats.setdefault(v["category"], set()).add(k)
        except Exception: continue
    shared = tuple(sorted(c for c, ex in cats.items() if all(len(pairs[e]) > 1 for e in ex)))
    fa, fb = _impl_fingerprint(impl_a), _impl_fingerprint(impl_b)
    ev.update(corpus_identity=ident, vector_count=len(vs), distinct_input_expect_pairs=len(pairs), categories_sharing_one_example=shared, impl_fingerprints=(fa, fb), executed_results=None if not outs else domain_hash("TRK/GOLDEN_EXECUTED_V1", _typed_bytes([[t, _idtext(i), g[0], g[1]] for t, i, g in outs])), evidence_version="golden-evidence-2", run_binding=None if ident is None or fa is None or fb is None else domain_hash("TRK/GOLDEN_RUN_V2", _typed_bytes([ident, fa, fb, status, tuple(why), tuple((t, _idtext(i), g[0], g[1]) for t, i, g in outs)])))
    return ev
