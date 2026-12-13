"""Static SYMBOL trace for the closure map (13 Dec 2026, R58). For each executable symbol defined in an owning module (top-level class/function and the public methods of those classes) it records, by NAME MATCH over the AST of the tracked files:
  nontest_caller_files   non-test files (other than the defining one) with a Call whose callee name or attribute equals the symbol
  same_file_call         the defining file itself calls it
  test_files             test files that reference the name at all (import, call or attribute)
  unbound_ports          constructor parameters whose default is None and which no non-test Call of that class ever passes by keyword
A name match OVER-approximates callers (a method called `run` matches every `.run(`), so ZERO non-test callers is a firm negative about direct static call sites and a positive count is only 'a call of that name exists'. It cannot see a call through reflection, `getattr`, a string
dispatch or a runtime-composed object, and a call site is not an invocation. It does not decide wiring, ownership or acceptance."""
import ast, collections, pathlib
SKIP = ("__init__",)
def _src(root, f): return ast.parse((pathlib.Path(root) / f).read_text())
def build(files, root):
    """-> dict with defs [(file, qualname, kind, lineno)], called_in {name: {file: bool is_test}}, refs {name: {test files}}, ctor_kwargs {class: set(kw)}, ctor_calls {class: n}, ctor_optional {class: [param]}"""
    py = [f for f in files if f.endswith(".py")]
    nontest = [f for f in py if not f.startswith("tests/") and f.startswith(("stage_a/", "tracker_component/", "tools/")) and not f.startswith("tools/evidence/")]      # evidence scripts are not callers
    tests = [f for f in py if f.startswith("tests/")]
    defs, called, refs = [], collections.defaultdict(set), collections.defaultdict(set)
    ctor_kw, ctor_n, ctor_opt = collections.defaultdict(set), collections.Counter(), {}
    for f in nontest + tests:
        try: t = _src(root, f)
        except SyntaxError: continue
        istest = f.startswith("tests/")
        for n in ast.walk(t):
            if isinstance(n, ast.Call):
                nm = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else None
                if nm:
                    if not istest: called[nm].add(f)
                    if not istest: ctor_n[nm] += 1; ctor_kw[nm].update(k.arg for k in n.keywords if k.arg)
            if istest:
                if isinstance(n, ast.Name): refs[n.id].add(f)
                elif isinstance(n, ast.Attribute): refs[n.attr].add(f)
                elif isinstance(n, (ast.ImportFrom, ast.Import)):
                    for a in n.names: refs[a.name.split(".")[-1]].add(f)
        if not istest and f.startswith(("stage_a/", "tracker_component/")):
            for n in t.body:
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("_"): defs.append((f, n.name, "function", n.lineno))
                elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
                    defs.append((f, n.name, "class", n.lineno))
                    for m in n.body:
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            if m.name == "__init__":
                                a = m.args; pos = a.args[1:]; dflt = [None] * (len(pos) - len(a.defaults)) + list(a.defaults)
                                opt = [p.arg for p, d in zip(pos, dflt) if isinstance(d, ast.Constant) and d.value is None] + [p.arg for p, d in zip(a.kwonlyargs, a.kw_defaults) if isinstance(d, ast.Constant) and d.value is None]
                                ctor_opt[n.name] = opt
                            elif not m.name.startswith("_"): defs.append((f, n.name + "." + m.name, "method", m.lineno))
    return dict(defs=defs, called=called, refs=refs, ctor_kw=ctor_kw, ctor_n=ctor_n, ctor_opt=ctor_opt)
def trace(idx, f, qual):
    nm = qual.split(".")[-1]
    callers = sorted(c for c in idx["called"].get(nm, ()) if c != f); same = f in idx["called"].get(nm, ())
    tests = sorted(idx["refs"].get(nm, ()))
    cls = qual.split(".")[0]
    unbound = [p for p in idx["ctor_opt"].get(cls, []) if p not in idx["ctor_kw"].get(cls, set())] if "." not in qual else []
    return dict(file=f, symbol=qual, nontest_caller_files=callers, same_file_call=same, test_files=tests, unbound_ports=unbound)
def rows(files, root, only_files=None):
    idx = build(files, root); out = []
    for f, q, k, ln in idx["defs"]:
        if only_files is not None and f not in only_files: continue
        r = trace(idx, f, q); r.update(kind=k, line=ln); out.append(r)
    return out
def summary(trs):
    """one-line honest summary for a set of symbol traces."""
    if not trs: return "NO_SYMBOLS_INDEXED"
    nocaller = [t["symbol"] for t in trs if not t["nontest_caller_files"] and not t["same_file_call"]]
    called = [t for t in trs if t["nontest_caller_files"]]
    ub = sorted({"%s.%s" % (t["symbol"], p) for t in trs if t["kind"] == "class" for p in t["unbound_ports"]})
    return "%d public symbols: %d with a non-test caller of that name in another file, %d with none (%s); unbound optional ports: %s" % (len(trs), len(called), len(nocaller), ", ".join(nocaller[:8]) + (" and %d more (full list in the symbol-trace CSV)" % (len(nocaller) - 8) if len(nocaller) > 8 else "") if nocaller else "-", (", ".join(ub[:6]) + (" and %d more (full list in the symbol-trace CSV)" % (len(ub) - 6) if len(ub) > 6 else "")) if ub else "none")
