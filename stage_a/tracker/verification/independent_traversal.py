"""INDEPENDENT structural traversal, operator extraction and reference evaluation. Re-declares the opcode table and
the numeric spec from the written definition; shares no code with the composer evaluator."""
import math, operator, struct
from functools import reduce
from .independent_sqrt import sqrt_binary64 as _sqrt_ref

# arity, windowed, capability  (re-declared, not imported)
_OPS = {
    "input": (0, False, "INPUT_SERIES"), "const": (0, False, "CONST_BINARY64"),
    "add": (2, False, "ARITH_BINARY64"), "sub": (2, False, "ARITH_BINARY64"), "mul": (2, False, "ARITH_BINARY64"),
    "div": (2, False, "ARITH_BINARY64"), "min": (2, False, "ARITH_BINARY64"), "max": (2, False, "ARITH_BINARY64"),
    "neg": (1, False, "ARITH_BINARY64"), "abs": (1, False, "ARITH_BINARY64"),
    "sqrt": (1, False, "ELEMENTARY_BINARY64"),
    "lt": (2, False, "COMPARE_BINARY64"), "le": (2, False, "COMPARE_BINARY64"), "gt": (2, False, "COMPARE_BINARY64"),
    "ge": (2, False, "COMPARE_BINARY64"), "eq_canonical": (2, False, "COMPARE_BINARY64"), "select": (3, False, "SELECT_BOUNDED"),
    "lag": (1, True, "WINDOW_LAG"), "rolling_sum": (1, True, "WINDOW_ROLLING"), "rolling_mean": (1, True, "WINDOW_ROLLING"),
}

# ---- STORED-STRUCTURE profile (re-declared from the written manifest definition; NOT imported from the composer, and no new grammar or policy: the same token, hex, field-set and type rules the producer's schema states).
import re
_TOKEN_PROFILE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}")        # matched with fullmatch only: no trimming, no trailing LF
_HEX16_PROFILE = re.compile(r"[0-9a-f]{16}"); _HEX64_PROFILE = re.compile(r"[0-9a-f]{64}")
_BOOL_RESULT = frozenset({"lt", "le", "gt", "ge", "eq_canonical"})
def _tok(x): return type(x) is str and _TOKEN_PROFILE.fullmatch(x) is not None

def stored_structure_violations(p):
    """Typed, non-raising validation of the STORED parsed manifest BEFORE any traversal. Returns violation codes (empty = every field has its stored shape). Never raises on malformed input: a missing, null or wrongly typed field is a code, not an exception."""
    v = []
    if type(p) is not dict: return ["MANIFEST_NOT_OBJECT"]
    if p.get("schema") != "SALIX_EXPR_MANIFEST_V1": v.append("MANIFEST_SCHEMA_ID")
    for k in ("feature_id", "feature_version", "instrument", "timeframe"):
        if not _tok(p.get(k)): v.append("BAD_IDENTIFIER_TOKEN:%s" % k)
    ins = p.get("inputs")
    if type(ins) is not list or not ins or not all(_tok(i) for i in ins) or len(set(ins)) != len(ins): v.append("INPUTS_SHAPE")
    nodes = p.get("nodes")
    if type(nodes) is not list or not nodes: v.append("NODE_COUNT"); nodes = []
    ids = set()
    for n in nodes:
        if type(n) is not dict or not _tok(n.get("id")) or type(n.get("op")) is not str or n["op"] not in _OPS: v.append("NODE_SHAPE"); continue
        if n["id"] in ids: v.append("DUPLICATE_NODE_ID")
        ids.add(n["id"]); arity, win, _ = _OPS[n["op"]]
        allowed = {"id", "op"} | ({"args"} if arity else set()) | ({"value"} if n["op"] == "const" else set()) | ({"name"} if n["op"] == "input" else set()) | ({"n"} if win else set())
        if set(n) != allowed: v.append("NODE_FIELD_SET:%s" % n["id"]); continue
        if arity and not (type(n["args"]) is list and len(n["args"]) == arity and all(_tok(a) for a in n["args"])): v.append("ARGS_SHAPE:%s" % n["id"])
        if n["op"] == "const" and not (type(n["value"]) is str and _HEX16_PROFILE.fullmatch(n["value"])): v.append("CONST_NOT_BINARY64_HEX:%s" % n["id"])
        if n["op"] == "input" and not (_tok(n["name"]) and type(ins) is list and n["name"] in ins): v.append("UNDECLARED_INPUT:%s" % n["id"])
        if win and not (type(n["n"]) is int and n["n"] >= 1): v.append("WINDOW:%s" % n["id"])
    if type(ins) is list and ins and all(_tok(i) for i in ins) and ins != sorted(ins): v.append("INPUTS_NOT_CANONICAL_ORDER")          # R57 amendment 2: the stored array orders are the canonical ones (inputs and declarations sorted, nodes by id, fit_refs by generation); `args` order is semantic and is never sorted
    if type(nodes) is list and all(type(n) is dict and type(n.get("id")) is str for n in nodes) and [n["id"] for n in nodes] != sorted(n["id"] for n in nodes): v.append("NODES_NOT_CANONICAL_ORDER")
    if not _tok(p.get("output")): v.append("OUTPUT_SHAPE")
    fr = p.get("fit_refs")
    if type(fr) is not list: v.append("FIT_REFS_SHAPE")
    else:
        gens = []
        for f in fr:
            if type(f) is not dict or set(f) != {"generation", "ref_hash"}: v.append("FIT_REF_FIELD_SET"); continue
            if not (type(f["generation"]) is int and f["generation"] >= 1): v.append("FIT_REF_GENERATION")
            else: gens.append(f["generation"])
            if not (type(f["ref_hash"]) is str and _HEX64_PROFILE.fullmatch(f["ref_hash"])): v.append("FIT_REF_HASH")
        if len(set(gens)) != len(gens): v.append("DUPLICATE_FIT_GENERATION")
        elif len(gens) == len(fr) and gens != sorted(gens): v.append("FIT_REFS_NOT_CANONICAL_ORDER")
    for k in ("declared_opcodes", "declared_capabilities"):
        d = p.get(k)
        if not (type(d) is list and all(type(x) is str for x in d) and len(set(d)) == len(d)): v.append("DECLARATION_SHAPE:%s" % k)
        elif d != sorted(d): v.append("DECLARATION_NOT_CANONICAL_ORDER:%s" % k)
    return v

def type_violations(p):
    """The stored typing rule (comparisons yield BOOL; select needs BOOL,F64,F64; every other op needs F64; the output must be F64). Call ONLY on a structurally sound, acyclic manifest."""
    by = {n["id"]: n for n in p["nodes"]}; memo = {}
    for nid in _kahn(p)[0]:
        n = by[nid]; want = ["F64"] * len(n.get("args", []))
        if n["op"] == "select": want[0] = "BOOL"
        for a, w in zip(n.get("args", []), want):
            if memo[a] != w: return ["TYPE_MISMATCH:%s" % nid]
        memo[nid] = "BOOL" if n["op"] in _BOOL_RESULT else "F64"
    return [] if memo.get(p["output"]) == "F64" else ["OUTPUT_NOT_F64"]

def structure_violations(p):
    """Returns a list of violation codes (empty = structurally sound). Kahn ordering + reverse reachability."""
    v = []
    nodes = p["nodes"]
    ids = [n["id"] for n in nodes]
    if len(set(ids)) != len(ids):
        v.append("DUPLICATE_NODE_ID")
    by = {n["id"]: n for n in nodes}
    indeg = {i: 0 for i in by}
    children = {i: [] for i in by}
    used_inputs = set()
    for n in nodes:
        if n["op"] not in _OPS:
            v.append("UNKNOWN_OPCODE:%s" % n["op"]); continue
        arity, win, _ = _OPS[n["op"]]
        args = n.get("args", [])
        if len(args) != arity:
            v.append("ARITY:%s" % n["id"])
        for a in args:
            if a not in by:
                v.append("DANGLING:%s" % n["id"]); continue
            indeg[n["id"]] += 1
            children[a].append(n["id"])
        if win and not (isinstance(n.get("n"), int) and n["n"] >= 1):
            v.append("WINDOW:%s" % n["id"])
        if n["op"] == "input":
            used_inputs.add(n.get("name"))
    if used_inputs != set(p["inputs"]):
        v.append("INPUTS_NOT_EQUAL_USED")
    queue = sorted(i for i, d in indeg.items() if d == 0)
    seen = 0
    while queue:
        cur = queue.pop(0)
        seen += 1
        for c in sorted(children[cur]):
            indeg[c] -= 1
            if indeg[c] == 0:
                queue.append(c)
    if seen != len(by):
        v.append("CYCLE")
    if p["output"] not in by:
        v.append("OUTPUT_MISSING")
    else:
        parents = {i: [a for a in by[i].get("args", []) if a in by] for i in by}
        reach, frontier = {p["output"]}, [p["output"]]
        while frontier:
            x = frontier.pop()
            for a in parents[x]:
                if a not in reach:
                    reach.add(a); frontier.append(a)
        if reach != set(by):
            v.append("UNREACHABLE_NODE")
    return v

def extracted_ops(p):
    return sorted(set(n["op"] for n in p["nodes"]))

def extracted_caps(p):
    return sorted(set(_OPS[o][2] for o in extracted_ops(p)))

def _kahn(p):
    by = {n["id"]: n for n in p["nodes"]}
    indeg = {i: len(by[i].get("args", [])) for i in by}
    kids = {i: [] for i in by}
    for i in by:
        for a in by[i].get("args", []):
            kids[a].append(i)
    q = sorted(i for i, d in indeg.items() if d == 0)
    out = []
    while q:
        c = q.pop(0); out.append(c)
        for k in sorted(kids[c]):
            indeg[k] -= 1
            if indeg[k] == 0:
                q.append(k)
    return out, by

class RefEvalError(Exception):
    pass

def _z(x):
    """Signed-zero canonicalisation by arithmetic (-0.0 + 0.0 == +0.0 under round-to-nearest); independent of the composer's comparison form."""
    return None if x is None else x + 0.0

def _fin(x):
    if x is not None and not math.isfinite(x):
        raise RefEvalError("NON_FINITE")
    return _z(x)

class _Fail:
    """A DEFERRED failure (lazy select semantics) carrying its CLASS ("NON_FINITE" / "DOMAIN_FAILURE"): the class is never erased into another one, and it surfaces only if the failing row is actually selected into the output."""
    __slots__ = ("code",)
    def __init__(self, code): self.code = code

def _first_fail(xs):
    """The first deferred failure in ascending/argument order (the order in which the evaluators demand their inputs), else None."""
    return next((x for x in xs if isinstance(x, _Fail)), None)

def _one(op, row):
    if op == "add": return _fin(row[0] + row[1])
    if op == "sub": return _fin(row[0] - row[1])
    if op == "mul": return _fin(row[0] * row[1])
    if op == "div":
        if row[1] == 0.0: raise RefEvalError("DOMAIN_FAILURE")
        return _fin(row[0] / row[1])
    if op == "min": return _fin(min(row[0], row[1]) if row[0] != row[1] else row[0])
    if op == "max": return _fin(max(row[0], row[1]) if row[0] != row[1] else row[0])
    if op == "neg": return _fin(-row[0])
    if op == "abs": return _fin(math.fabs(row[0]))
    if op == "sqrt":
        if row[0] < 0.0: raise RefEvalError("DOMAIN_FAILURE")
        return _fin(_sqrt_ref(row[0]))     # R97: integer-only verifier-side reference; no math.sqrt, no composer code
    raise RefEvalError("UNKNOWN_OPCODE")

def reference_evaluate(p, series):
    """Column-wise reference evaluator. Returns list of float|None."""
    n_rows = len(next(iter(series.values())))
    order, by = _kahn(p)
    col = {}
    lazy = any(nd["op"] == "select" for nd in by.values())   # R45: with select, a failing row is a deferred FAIL marker; only a SELECTED failure surfaces
    def _guard(f):
        try: return f()
        except RefEvalError as e:
            if not lazy: raise
            return _Fail(str(e))
    for nid in order:
        nd = by[nid]; op = nd["op"]
        if op == "input":
            col[nid] = [_fin(x) for x in series[nd["name"]]]      # p90: an input must be finite BEFORE evaluation (defence in depth; verify_source_values also checks)
        elif op == "const":
            c = struct.unpack(">d", bytes.fromhex(nd["value"]))[0]
            if not math.isfinite(c):
                raise RefEvalError("NON_FINITE_CONST")
            col[nid] = [_z(c)] * n_rows
        elif op in ("lag",):
            src, k = col[nd["args"][0]], nd["n"]
            col[nid] = [None] * min(k, n_rows) + src[:max(n_rows - k, 0)]
        elif op in ("rolling_sum", "rolling_mean"):
            src, k = col[nd["args"][0]], nd["n"]
            res = []
            for t in range(n_rows):
                w = src[t - k + 1:t + 1] if t - k + 1 >= 0 else None
                if w is None:
                    res.append(None); continue
                # ONE ascending pass that reads and accumulates INTERLEAVED, exactly as the demand order does: the first undefined element, the first deferred failure, or the first
                # non-finite partial sum decides, whichever comes FIRST in ascending order (a later missing element never masks an earlier overflow, an earlier missing one always wins)
                acc, out = 0.0, None
                for x in w:
                    if x is None: out = None; break
                    if isinstance(x, _Fail): out = x; break
                    nxt = _guard(lambda acc=acc, x=x: _fin(acc + _z(x)))
                    if isinstance(nxt, _Fail): out = nxt; break
                    acc = nxt
                else:
                    out = acc if op == "rolling_sum" else _guard(lambda acc=acc: _fin(acc / float(k)))
                res.append(out)
            col[nid] = res
        else:
            cols = [col[a] for a in nd["args"]]
            res = []
            for row in zip(*cols):
                if op == "select":
                    c = row[0]
                    if c is None: res.append(None)
                    elif isinstance(c, _Fail): res.append(c)
                    else:
                        v = row[1] if c is True else row[2]
                        res.append(v if v is None or isinstance(v, _Fail) else _z(v))
                    continue
                ff = _first_fail(row)
                if ff is not None:
                    res.append(ff); continue
                if any(x is None for x in row):
                    res.append(None); continue
                row = tuple(_z(x) for x in row)
                if op in ("lt", "le", "gt", "ge", "eq_canonical"):
                    res.append({"lt": row[0] < row[1], "le": row[0] <= row[1], "gt": row[0] > row[1], "ge": row[0] >= row[1], "eq_canonical": row[0] == row[1]}[op])
                    continue
                res.append(_guard(lambda row=row, op=op: _one(op, row)))
            col[nid] = res
            continue
    out = col[p["output"]]
    fails = [x for x in out if isinstance(x, _Fail)]
    if fails:
        classes = {x.code for x in fails}
        if len(classes) != 1: raise RefEvalError("MIXED_FAILURE_CLASSES")      # different failure classes in different selected rows: the order between them is not pinned here, so the verifier fails CLOSED (a recorded single category cannot equal this)
        raise RefEvalError(classes.pop())
    return out

def bits(x):
    """Bit-exact comparable form of a value."""
    return None if x is None else struct.pack(">d", x).hex()

def make_probe(inputs, length=48):
    """Verifier-authored deterministic probe series (edge cases included). Values are exact binary64 floats."""
    series = {}
    for idx, name in enumerate(sorted(inputs)):
        state = (0x9E3779B97F4A7C15 ^ (idx + 1) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
        col = []
        for t in range(length):
            state = (state * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
            x = ((state >> 11) / float(1 << 53)) * 10.0 - 5.0
            if t % 11 == 3: x = 0.0
            if t % 13 == 5: x = -0.0
            if t % 17 == 7: x = None
            col.append(x)
        series[name] = col
    return series
