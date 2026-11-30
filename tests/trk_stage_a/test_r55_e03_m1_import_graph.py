"""R55 E03-M1 / R4 module-ownership (Build Plan 'E03-M1' + 'MODULE OWNERSHIP CLARIFICATION'): an ACTUAL transitive import-GRAPH test over the repository tree (not a basename or name census).
Every module under stage_a/tracker/verification is parsed with `ast`; relative imports are resolved against the package layout; the closure is walked through every stage_a module reached. The closure must reach NO composer/*, tracker/materialization/*,
storage/byte_primitives or any other stage_a module outside {tracker.verification.*, errors}; dynamic imports (importlib / __import__ / exec / eval of imports) are refused in the verifier; and stage_a/storage/byte_primitives is pinned to its
low-level reach (stdlib only, no stage_a import). Limits: static AST only; whether sorted-key JSON in byte_primitives.canonical_bytes counts as 'semantic field-order policy' is a Manager reading (finding recorded in the closeout), not decided here."""
import ast, pathlib, pytest
ROOT = pathlib.Path(__file__).resolve().parents[2]
SA = ROOT / "stage_a"
def modname(p): return ".".join(p.relative_to(ROOT).with_suffix("").parts).replace(".__init__", "")
def imports(path, graph_root=ROOT):
    """(module names imported, dynamic-import call sites) for one file; relative imports resolved to absolute dotted names."""
    pkg = modname(path).split(".")[:-1] if path.name != "__init__.py" else modname(path).split(".")
    out, dyn = set(), []
    for n in ast.walk(ast.parse(path.read_text())):
        if isinstance(n, ast.Import): out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            base = ".".join(pkg[:len(pkg) - (n.level - 1)]) if n.level else ""
            full = (base + "." if base and n.module else base) + (n.module or "")
            out.add(full)
            for a in n.names: out.add(full + "." + a.name)                       # `from pkg import sub` may import a submodule
        elif isinstance(n, ast.Call):
            f = n.func; nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
            if nm in ("__import__", "import_module", "exec", "eval"): dyn.append((path.name, n.lineno, nm))
    return out, dyn
def file_of(mod):
    p = ROOT.joinpath(*mod.split("."))
    for c in (p.with_suffix(".py"), p / "__init__.py"):
        if c.exists(): return c
def closure(start_files, root_pkg="stage_a"):
    seen, todo, dyn = set(), list(start_files), []
    while todo:
        f = todo.pop(); m = modname(f)
        if m in seen: continue
        seen.add(m); imps, d = imports(f); dyn += d
        for i in imps:
            if i.split(".")[0] != root_pkg: continue
            g = file_of(i)
            if g is not None: todo.append(g)
            parent = ".".join(i.split(".")[:-1]); gp = file_of(parent) if parent else None   # importing a.b.c also executes a/__init__ and a.b
            if gp is not None and gp != f and modname(gp) not in seen and gp.name != "__init__.py": todo.append(gp)
    return seen, dyn
VER = sorted((SA / "tracker" / "verification").glob("*.py"))
ALLOWED_PREFIX = ("stage_a.tracker.verification", "stage_a.errors", "stage_a.tracker", "stage_a")      # package __init__ files only (checked below to be empty of imports)
def test_the_verifier_closure_reaches_only_verifier_modules_and_errors():
    seen, dyn = closure([f for f in VER]); assert dyn == [], dyn
    names = {s for s in seen}
    stray = {s for s in names if not (s.startswith("stage_a.tracker.verification") or s in ("stage_a.errors", "stage_a.tracker", "stage_a"))}
    assert stray == set(), stray
    banned = {"stage_a.composer.expression.evaluator", "stage_a.composer.expression.canonical_encoding", "stage_a.composer.expression.hashing", "stage_a.storage.byte_primitives"}
    assert not (banned & names) and not any(n.startswith(("stage_a.composer", "stage_a.tracker.materialization")) for n in names)
    assert len([n for n in names if n.startswith("stage_a.tracker.verification")]) >= 6                    # the walk really covered the package (not an empty pass)
    for init in (SA / "__init__.py", SA / "tracker" / "__init__.py", SA / "tracker" / "verification" / "__init__.py"):
        if init.exists(): assert imports(init)[0] <= set(), (init, imports(init)[0])                           # package __init__ files execute on import: they must import nothing
def test_the_walker_sees_a_forbidden_edge_when_one_is_planted():
    """the test can fail: a synthetic verifier module with a relative composer import, a dynamic import, and a clean sibling import"""
    v = SA / "tracker" / "verification"; syn = v / "_zz_planted.py"
    try:
        syn.write_text("from ...composer.expression import hashing\n"); seen, _ = closure([syn]); assert "stage_a.composer.expression.hashing" in seen
        syn.write_text("import importlib\nimportlib.import_module('stage_a.composer.expression.hashing')\n"); d = closure([syn])[1]; assert d and d[0][2] == "import_module"
        syn.write_text("from . import independent_hashing\n"); seen, d = closure([syn]); assert "stage_a.composer.expression.hashing" not in seen and not d      # the clean sibling edge is clean
    finally: syn.unlink()
def test_byte_primitives_reaches_no_tracker_or_composer_semantics():
    """In-scope restriction only (Build Plan p991 says 'such as' raw SHA/byte writers; it is not an exhaustive function whitelist and no name/keyword census is made): the module imports nothing from stage_a (so it cannot call manifest/model/acceptance code) and uses no dynamic import.
    Its two functions take generic trees / an opaque supplied domain and payload; whether sorted-key JSON is 'semantic field-order policy' is NOT inferred here."""
    p = SA / "storage" / "byte_primitives.py"; imps, dyn = imports(p); assert dyn == []
    assert {i.split(".")[0] for i in imps} <= {"hashlib", "json"}, imps
