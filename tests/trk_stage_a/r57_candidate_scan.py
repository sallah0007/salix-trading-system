"""The ONE scanner that decides whether production code references the R57 Registry candidate package (used by the isolation test on the real tree and, in the same test module, on planted temporary trees)."""
import os
SKIP_TOP = (".git", "tests", "tools", "docs", "__pycache__", ".pytest_cache", "node_modules")

def find_references(root, pkg, own_dir=None):
    """Return the relative paths of every non-test, non-tool, non-doc .py file under `root` whose text names `pkg`. `own_dir` (relative) is the package's own directory and is skipped."""
    offenders = []
    for base, dirs, files in os.walk(root):
        rel = os.path.relpath(base, root)
        if rel != "." and rel.split(os.sep)[0] in SKIP_TOP or (own_dir and (rel == own_dir or rel.startswith(own_dir.rstrip(os.sep) + os.sep))): dirs[:] = []; continue
        dirs[:] = [d for d in dirs if d not in ("__pycache__",) and (rel != "." or d not in SKIP_TOP)]
        for f in files:
            if f.endswith(".py") and pkg in open(os.path.join(base, f), encoding="utf-8", errors="replace").read(): offenders.append(os.path.normpath(os.path.join(rel, f)))
    return sorted(offenders)
