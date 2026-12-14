"""R70 CANDIDATE scalar program codec (R69 3.9 / R68 3.1: stateless, window-free, single scalar output) and the candidate scalar ceiling COUNTING PROFILE.
Bytes <-> the repository's existing program dict ({inputs, nodes, output, fit_refs}); validation, evaluation and certification then run through the EXISTING Manifest/evaluator/capability code
(this module does not replace them and does not change the default counting profile in composer/expression/ceilings.py). CODER_AUTHORED; candidate only."""
import hashlib
from ..errors import Refusal
from ..schema import encoding as E
from ..composer.expression import ceilings as DC, capability as CAP
from ..composer.expression.manifest import Manifest
from ..composer.expression.schema import SCHEMA_ID
from . import profile as P, codec as C

def _bad(d, c): raise Refusal(str(d)[:80], code=c)
# D-S3A-27 numbering N1 (candidate, unadopted). Codes 16-25 are ASSIGNED to the S-3b operators and REFUSED here; 0 is reserved.
OPCODES = {1: "add", 2: "sub", 3: "mul", 4: "div", 5: "neg", 6: "abs", 7: "sqrt", 8: "min", 9: "max", 10: "lt", 11: "le", 12: "ge", 13: "gt", 14: "eq_canonical", 15: "select"}
CODE_OF = {v: k for k, v in OPCODES.items()}
ARITY = {"add": 2, "sub": 2, "mul": 2, "div": 2, "neg": 1, "abs": 1, "sqrt": 1, "min": 2, "max": 2, "lt": 2, "le": 2, "ge": 2, "gt": 2, "eq_canonical": 2, "select": 3}
KIND_OPERATOR, KIND_INPUT, KIND_CONSTANT = 1, 2, 3
DOMAIN = P.domain("SCALAR_PROGRAM")

def _node_bytes(n):
    if type(n) is not dict or "id" not in n or "op" not in n: _bad("node", "CAND_PROGRAM_NODE_SHAPE")
    op = n["op"]; out = E.version_id(n["id"])
    if op == "input":
        if set(n) != {"id", "op", "name"}: _bad(n["id"], "CAND_PROGRAM_NODE_SHAPE")
        return out + E.u8(KIND_INPUT) + b"\x00" + E.u32(0) + b"\x01" + E.version_id(n["name"]) + b"\x00"
    if op == "const":
        if set(n) != {"id", "op", "value"}: _bad(n["id"], "CAND_PROGRAM_NODE_SHAPE")
        return out + E.u8(KIND_CONSTANT) + b"\x00" + E.u32(0) + b"\x00" + b"\x01" + C.enc(C.F64, n["value"], None, "const")
    if type(op) is not str or op not in CODE_OF: _bad(str(op), "CAND_PROGRAM_OPCODE_NOT_IN_S3A")          # lag/rolling_*, CASE, any S-3b form
    if set(n) != {"id", "op", "args"} or type(n["args"]) is not list or len(n["args"]) != ARITY[op]: _bad(n["id"], "CAND_PROGRAM_ARITY")
    return out + E.u8(KIND_OPERATOR) + b"\x01" + E.u16(CODE_OF[op]) + E.u32(len(n["args"])) + b"".join(E.version_id(a) for a in n["args"]) + b"\x00" + b"\x00"

def encode_program(prog):
    """Canonical bytes: OUTPUT_MODE 1, STATE_SCHEMA absent, inputs ascending (whole element encoding), nodes ascending by RAW node-id bytes and unique by id, output id, fit refs ascending by generation.
    Order-independent input (inputs/nodes/fit_refs are sorted here). R71: the caller's program is frozen ONCE into a plain snapshot and every later step reads only that snapshot."""
    prog = C.freeze(prog)
    if type(prog) is not dict or set(prog) != {"inputs", "nodes", "output", "fit_refs"} or any(type(prog[k]) is not list for k in ("inputs", "nodes", "fit_refs")): _bad("program", "CAND_PROGRAM_SHAPE")
    ins = sorted(E.version_id(i) for i in prog["inputs"])
    if len(set(ins)) != len(ins): _bad("inputs", "CAND_LIST_DUPLICATE")
    pairs = []
    for n in prog["nodes"]:
        nb = _node_bytes(n); pairs.append((n["id"].encode("utf-8"), nb))
    if len(pairs) < 1: _bad("nodes", "CAND_PROGRAM_NODES")
    if len({k for k, _ in pairs}) != len(pairs): _bad("nodes", "CAND_PROGRAM_DUPLICATE_NODE_ID")      # R71 (M2): key (node id) uniqueness, not whole-element
    nodes = [nb for _, nb in sorted(pairs)]
    fits = []
    for f in prog["fit_refs"]:
        if type(f) is not dict or set(f) != {"generation", "ref_hash"} or type(f["generation"]) is not int or f["generation"] < 1: _bad("fit_refs", "CAND_PROGRAM_FIT_REF")
        fits.append(E.u64(f["generation"]) + C.enc(C.H, f["ref_hash"], None, "ref_hash"))
    fits.sort()
    if len({f[:8] for f in fits}) != len(fits): _bad("fit_refs", "CAND_LIST_DUPLICATE")
    return E.u8(1) + b"\x00" + E.u32(len(ins)) + b"".join(ins) + E.u32(len(nodes)) + b"".join(nodes) + E.version_id(prog["output"]) + E.u32(len(fits)) + b"".join(fits)

def decode_program(b):
    r = C.Reader(b)
    if r.u(1) != 1: _bad("OUTPUT_MODE", "CAND_PROGRAM_OUTPUT_MODE_REFUSED")          # 2 reserved for STATE_OUTPUTS (S-3b)
    if r.u(1) != 0: _bad("STATE_SCHEMA", "CAND_PROGRAM_STATE_SCHEMA_REFUSED")
    ver = C.VER
    def lst(fn, name, keyf=None):
        n = r.u(4)
        if n > r.remaining(): _bad(name, "CAND_TRUNCATED")
        out, prev = [], None
        for _ in range(n):
            a = r.i; out.append(fn()); e = r.b[a:r.i] if keyf is None else keyf(out[-1])
            if prev is not None and e <= prev: _bad(name, "CAND_LIST_NOT_ASCENDING_OR_DUPLICATE")
            prev = e
        return out
    inputs = lst(lambda: C.dec(ver, r, None, "input"), "inputs")
    def node():
        nid = C.dec(ver, r, None, "node_id"); kind = r.u(1)
        if kind in (4, 5, 6, 7): _bad("kind %d" % kind, "CAND_PROGRAM_NODE_KIND_S3B_REFUSED")
        if kind not in (1, 2, 3): _bad("kind %d" % kind, "CAND_PROGRAM_NODE_KIND_UNKNOWN")
        po = r.u(1); code = r.u(2) if po == 1 else None
        if po not in (0, 1) or (po == 1) != (kind == KIND_OPERATOR): _bad(nid, "CAND_PROGRAM_NODE_PRESENCE")
        nargs = r.u(4)
        if nargs > r.remaining(): _bad(nid, "CAND_TRUNCATED")
        args = [C.dec(ver, r, None, "operand") for _ in range(nargs)]
        pi = r.u(1); name = C.dec(ver, r, None, "input_name") if pi == 1 else None
        if pi not in (0, 1) or (pi == 1) != (kind == KIND_INPUT): _bad(nid, "CAND_PROGRAM_NODE_PRESENCE")
        pc = r.u(1); cv = C.dec(C.F64, r, None, "const") if pc == 1 else None
        if pc not in (0, 1) or (pc == 1) != (kind == KIND_CONSTANT): _bad(nid, "CAND_PROGRAM_NODE_PRESENCE")
        if kind == KIND_OPERATOR:
            if code in range(16, 26): _bad("opcode %d" % code, "CAND_PROGRAM_OPCODE_S3B_REFUSED")
            if code not in OPCODES: _bad("opcode %s" % code, "CAND_PROGRAM_OPCODE_UNKNOWN")
            if nargs != ARITY[OPCODES[code]]: _bad(nid, "CAND_PROGRAM_ARITY")
            return {"id": nid, "op": OPCODES[code], "args": args}
        if nargs: _bad(nid, "CAND_PROGRAM_ARITY")
        return {"id": nid, "op": "input", "name": name} if kind == KIND_INPUT else {"id": nid, "op": "const", "value": cv}
    nodes = lst(node, "nodes", lambda x: x["id"].encode("utf-8"))      # raw node-id bytes, strictly ascending (=> unique ids)
    out = C.dec(ver, r, None, "output")
    fits = []; n = r.u(4); prev = None
    if n > r.remaining(): _bad("fit_refs", "CAND_TRUNCATED")
    for _ in range(n):
        g = r.u(8); h = r.take(32).hex()
        if g < 1 or (prev is not None and g <= prev): _bad("fit_refs", "CAND_PROGRAM_FIT_REF")
        prev = g; fits.append({"generation": g, "ref_hash": h})
    r.end()
    prog = {"inputs": inputs, "nodes": nodes, "output": out, "fit_refs": fits}
    if encode_program(prog) != b: _bad("program", "CAND_NOT_CANONICAL_ROUND_TRIP")
    return prog

def program_digest(prog): return hashlib.sha256(E.byte_string(DOMAIN) + encode_program(prog)).hexdigest()      # candidate digest, never a governed program identity
def program_digest_of_bytes(b):
    """(program, digest) derived from exactly these bytes: decode verifies the canonical round trip, so the digest is over the caller's verified bytes (no second encoding of a caller object)."""
    prog = decode_program(b); return prog, hashlib.sha256(E.byte_string(DOMAIN) + b).hexdigest()

def to_manifest(prog, meta):
    """Existing Manifest validation (acyclic, reachable, typing, declared inputs == used) over the decoded program plus caller-supplied identity metadata and DERIVED declarations."""
    from ..composer.expression.capability import extract_opcodes, required_capabilities
    prog, meta = C.freeze(prog), C.freeze(meta)      # R71: one detached snapshot of both inputs
    d = {"schema": SCHEMA_ID, "feature_id": meta["feature_id"], "feature_version": meta["feature_version"], "instrument": meta["instrument"], "timeframe": meta["timeframe"],
         "inputs": list(prog["inputs"]), "nodes": [dict(n) for n in prog["nodes"]], "output": prog["output"], "fit_refs": list(prog["fit_refs"]), "declared_opcodes": [], "declared_capabilities": []}
    probe = Manifest(__import__("stage_a.composer.expression.schema", fromlist=["x"]).validate_manifest({**d}))
    ops = extract_opcodes(probe); d["declared_opcodes"], d["declared_capabilities"] = ops, required_capabilities(ops)
    return Manifest.from_dict(d)

def count_report(m):
    """Candidate profile counting (D-S3A-23..25): OPERATOR nodes only; SELECT nodes; shape/state/reduction constructs are measured ZERO because S-3a has none (a windowed or reduction op is refused earlier)."""
    nodes = m.data["nodes"]
    if any(n["op"] in ("lag", "rolling_sum", "rolling_mean") for n in nodes): _bad("windowed op", "CAND_PROGRAM_OPCODE_NOT_IN_S3A")
    return {"MAX_OPCODE_COUNT_PER_PROGRAM": sum(1 for n in nodes if n["op"] not in ("input", "const")), "MAX_BRANCH_COUNT": sum(1 for n in nodes if n["op"] == "select"),
            "MAX_VECTOR_LENGTH": 0, "MAX_MATRIX_ROWS": 0, "MAX_MATRIX_COLS": 0, "MAX_STATE_ELEMENTS": 0, "MAX_REDUCTION_LENGTH": 0}

def check_program_within_candidate(m, ceilings):
    """`ceilings` = the dict returned by the EXISTING `ceilings.check_ceilings` (all seven bound; absent refuses there; explicit zero is a legal bound). Each measured value must be <= its bound."""
    if type(ceilings) is not dict or set(ceilings) != set(DC.CEILING_KEYS): _bad("ceilings", "RESOURCE_CEILINGS_NOT_BOUND")
    rep = count_report(m)
    for k in DC.CEILING_KEYS:
        if rep[k] > ceilings[k]: _bad("%s %d>%d" % (k, rep[k], ceilings[k]), "CAND_CEILING_%s_EXCEEDED" % k)
    return rep

def wire_operator_codes(b):
    """R76 INDEPENDENT canonical-byte extraction: the ascending unique set of OPERATOR opcodes (UINT16) that EXACTLY these bytes carry. Own walk of the record layout (it does not call `decode_program`, the manifest or the evaluator); INPUT and CONSTANT nodes carry no operator code and contribute nothing (R68 3.1 / R69 3.9). Anything outside the S-3a layout refuses; trailing bytes refuse."""
    r = C.Reader(b)
    if r.u(1) != 1: _bad("OUTPUT_MODE", "CAND_PROGRAM_OUTPUT_MODE_REFUSED")
    if r.u(1) != 0: _bad("STATE_SCHEMA", "CAND_PROGRAM_STATE_SCHEMA_REFUSED")
    for _ in range(_count(r, "inputs")): C.dec(C.VER, r, None, "input")
    codes = []
    for _ in range(_count(r, "nodes")):
        C.dec(C.VER, r, None, "node_id"); kind = r.u(1); po = r.u(1); code = r.u(2) if po == 1 else None
        if kind not in (KIND_OPERATOR, KIND_INPUT, KIND_CONSTANT) or po not in (0, 1) or (po == 1) != (kind == KIND_OPERATOR): _bad(kind, "CAND_PROGRAM_NODE_KIND_UNKNOWN")
        for _a in range(_count(r, "args")): C.dec(C.VER, r, None, "operand")
        pi = r.u(1)
        if pi == 1: C.dec(C.VER, r, None, "input_name")
        pc = r.u(1)
        if pc == 1: C.dec(C.F64, r, None, "const")
        if pi not in (0, 1) or pc not in (0, 1) or (pi == 1) != (kind == KIND_INPUT) or (pc == 1) != (kind == KIND_CONSTANT): _bad(kind, "CAND_PROGRAM_NODE_PRESENCE")
        if kind == KIND_OPERATOR: codes.append(code)
    C.dec(C.VER, r, None, "output")
    for _ in range(_count(r, "fit_refs")): r.take(8); r.take(32)
    r.end()
    return sorted(set(codes))
def _count(r, name):
    n = r.u(4)
    if n > r.remaining(): _bad(name, "CAND_TRUNCATED")
    return n

def bind_manifest_to_bytes(m, program_bytes):
    """R78: the manifest every measurement and the evaluation read must be the program of EXACTLY these canonical bytes. The manifest's program parts are re-encoded with the candidate encoder and compared with the supplied bytes byte for byte (inputs, every node with its operands/constants, output, fit refs): same operator set or same count is not enough. A supplied manifest of another program refuses."""
    try: d = m.data; re = encode_program({"inputs": list(d["inputs"]), "nodes": [dict(n) for n in d["nodes"]], "output": d["output"], "fit_refs": [dict(f) for f in d["fit_refs"]]})
    except Refusal: _bad("manifest", "CAND_MANIFEST_PROGRAM_DIFFERS_FROM_BYTES")
    except Exception: _bad("manifest", "CAND_MANIFEST_PROGRAM_DIFFERS_FROM_BYTES")
    if type(program_bytes) is not bytes or re != program_bytes: _bad("manifest", "CAND_MANIFEST_PROGRAM_DIFFERS_FROM_BYTES")

def check_wire_declaration(program_bytes, wire_declared, opcode_mapping=None, manifest=None):
    """R76 candidate WIRE declaration check, DISTINCT from the Composer-internal `check_declared`/`check_capability_declaration` (those compare enum NAMES that include `input`/`const`; this compares the operator CODES the canonical bytes carry, which exclude INPUT/CONSTANT).
    `wire_declared` must be a list of plain ints (bool refused), strictly ascending, unique, each a code of the SUPPLIED mapping, and EQUAL to the set extracted from the bytes. The mapping is the one supplied (default: this module's N1); it must agree with the decoder's own table on every used code, and when `manifest` is given its FULL canonical program (inputs, nodes, output, fit refs) must equal the bytes (R78). A leaf-only program refuses certification whatever the declaration (R77: the retained cardinality is [1..N]; extraction still returns []). No governed code is invented: refusals are candidate (CAND_WIRE_*) codes."""
    mp = dict(OPCODES) if opcode_mapping is None else opcode_mapping
    if type(mp) is not dict or not mp or any(type(k) is not int or type(v) is not str for k, v in mp.items()) or len(set(mp.values())) != len(mp): _bad("mapping", "CAND_WIRE_MAPPING_INVALID")
    mp = dict(mp)                                                                                  # one detached snapshot, read only below
    if type(wire_declared) is not list or any(type(x) is not int for x in wire_declared): _bad(type(wire_declared).__name__, "CAND_WIRE_DECLARATION_NOT_INT_LIST")
    got = wire_operator_codes(program_bytes)
    if any(c not in OPCODES for c in got): _bad("code", "CAND_PROGRAM_OPCODE_UNKNOWN")           # the evaluating path has no such operator
    if any(mp.get(c) != OPCODES[c] for c in got): _bad("mapping", "CAND_WIRE_MAPPING_DISAGREES_WITH_DECODER")
    if any(x not in mp for x in wire_declared): _bad("unsupported", "CAND_WIRE_DECLARED_CODE_UNSUPPORTED")
    if len(set(wire_declared)) != len(wire_declared): _bad("duplicate", "CAND_WIRE_DECLARATION_DUPLICATE")
    if wire_declared != sorted(wire_declared): _bad("order", "CAND_WIRE_DECLARATION_NOT_ASCENDING")
    if manifest is not None: bind_manifest_to_bytes(manifest, program_bytes)
    if not got: _bad("leaf-only", "CAND_WIRE_LEAF_ONLY_CERTIFICATION_REFUSED_SOURCE_AMENDMENT_REQUIRED")      # R77-M1: extraction of a leaf-only graph succeeds (wire_operator_codes returns []) but the retained OPCODE_SET_USED cardinality is [1..N]; no INPUT/CONSTANT code is invented and no cardinality is silently changed, so certification refuses until a source amendment settles it
    if not wire_declared: _bad("operators", "CAND_WIRE_DECLARATION_EMPTY_FOR_OPERATORS")
    if wire_declared != got: _bad("declared=%s bytes=%s" % (wire_declared, got), "CAND_WIRE_DECLARATION_MISSING_OR_EXTRA")
    return got

def certify_candidate_strict(m, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, program_bytes, opcode_mapping):
    """R77-M2 STRICT candidate certification: every argument is REQUIRED and none may be None (the declaration cannot be omitted, defaulted or derived from the bytes; the mapping is supplied, never the module default). The Composer-internal name checks, the independent wire check (same `program_bytes` object) and the compatibility gate all run; the older `certify_candidate` route is unchanged and is NOT this contract."""
    if wire_declared is None: _bad("wire_declared", "CAND_STRICT_WIRE_DECLARATION_REQUIRED")
    if opcode_mapping is None: _bad("opcode_mapping", "CAND_STRICT_MAPPING_REQUIRED")
    if type(program_bytes) is not bytes: _bad(type(program_bytes).__name__, "CAND_INPUT_NOT_BYTES")
    bind_manifest_to_bytes(m, program_bytes)                                                       # R78: FIRST, so ceilings, counts and every later check measure the program of these bytes
    return certify_candidate(m, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, program_bytes, opcode_mapping)

def certify_candidate(m, decl, ceiling_ref, ceiling_values, class_compat_accepted=None, wire_declared=None, program_bytes=None, opcode_mapping=None):
    """Candidate certification: bound ceilings (existing check), candidate counting, EXISTING capability declaration checks, then the class-compatibility gate. The compatibility of a stateless scalar graph
    with any declared class is UNSETTLED in the sources read: unless the caller supplies an explicit (synthetic-fixture or governed) acceptance set naming the declared class, certification REFUSES."""
    ceil = DC.check_ceilings(ceiling_ref, ceiling_values)
    rep = check_program_within_candidate(m, ceil)
    DC.check_capability_declaration(decl, m, ceiling_ref)
    CAP.check_declared(m)
    if wire_declared is not None:                                                                  # R76: the SECOND, independent check (default behaviour unchanged when not supplied)
        if program_bytes is None: _bad("program_bytes", "CAND_WIRE_PROGRAM_BYTES_REQUIRED")
        check_wire_declaration(program_bytes, wire_declared, opcode_mapping, m)
    if not class_compat_accepted or decl.get("PROGRAM_CAPABILITY_CLASS") not in class_compat_accepted: _bad(str(decl.get("PROGRAM_CAPABILITY_CLASS")), "CAPABILITY_CLASS_COMPATIBILITY_UNSETTLED")
    return rep
