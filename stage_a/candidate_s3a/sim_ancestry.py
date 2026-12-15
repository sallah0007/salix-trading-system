"""R92 B (SIM ONLY; CODER_AUTHORED; no real ancestry resolver, completeness witness, policy or authority is appointed, and none is inferred from this fixture). An independently PINNED synthetic ancestry graph (model, generation, issuance, accepted feature, causal parents, FW results) classified for the ML consumer as STANDALONE / FW_AUGMENTED / WITHHELD. Three independent derivations must AGREE or the answer is WITHHELD (fail closed): (1) `closure.derive` on a ClosureRecord built from the graph, (2) a separate reachability ORACLE written here, (3) the pinned digest carried separately (`Pin`). WITHHELD cases: unknown edge class, undeclared FW ancestry, declared-but-absent FW ancestry, cycle, wrong node version, contradictory edges, missing/unresolved edges, a model/generation with NO issuance (a self-asserted id), a generation that is not an ancestor of the subject, unpinned/changed graph. LIMITS: no one is named as the witness that the edge set is the whole union (the source names none); a PASS is a SIM candidate, `qualified` stays False."""
import hashlib, json
from ..errors import Refusal
from ..ml import closure as CL
STANDALONE, AUGMENTED, WITHHELD = "STANDALONE", "FW_AUGMENTED", "WITHHELD"
class Graph:
    def __init__(self, subject, nodes, edges, *, declared="ML_STANDALONE", issuances=(), versions=None, missing=(), unresolved=(), model_generation=None):
        self.subject, self.nodes, self.edges, self.declared, self.issuances = subject, dict(nodes), [tuple(e) for e in edges], declared, tuple(tuple(i) for i in issuances); self.versions = dict(versions or {}); self.missing, self.unresolved = tuple(missing), tuple(unresolved); self.mg = tuple(model_generation) if model_generation else None
    def as_obj(self): return {"subject": self.subject, "nodes": {k: list(v) for k, v in sorted(self.nodes.items())}, "edges": sorted(map(list, self.edges)), "declared": self.declared, "issuances": sorted(map(list, self.issuances)), "versions": self.versions, "missing": list(self.missing), "unresolved": list(self.unresolved), "mg": list(self.mg) if self.mg else None}
    def digest(self): return hashlib.sha256(json.dumps(self.as_obj(), sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
class Pin:
    """the INDEPENDENT carried expectation: the graph digest, the subject, and the exact node versions. Never derived from the graph being classified."""
    def __init__(self, digest, subject, versions): self.digest, self.subject, self.versions = digest, subject, dict(versions)
    @classmethod
    def of(cls, g): return cls(g.digest(), g.subject, g.versions)
def oracle(g):
    """independent reachability: (ancestors, fw_taint, cycle). child -> parent walk over CONTENT edges only; written separately from closure.derive"""
    par = {}
    for p, c, cls, content in g.edges:
        if cls == "ADMINISTRATIVE_NON_CONTENT_EDGE" or not content: continue
        par.setdefault(c, set()).add(p)
    seen, order, cyc = set(), [g.subject], False
    def walk(n, path):
        nonlocal cyc
        for p in par.get(n, ()):
            if p in path: cyc = True; continue
            if p not in seen: seen.add(p); walk(p, path | {p})
    walk(g.subject, {g.subject})
    fw = any(g.nodes.get(a, ("", ""))[0] in ("FW_RESULT", "FW_MODEL") for a in seen) or any(cls == "FW_PREDICTIVE_EDGE" and (c == g.subject or c in seen) for p, c, cls, content in g.edges if content)
    return seen, fw, cyc
def _record(g, taint_declared):
    nodes = tuple(CL.ClosureNode(k, v[0], v[1], "SYN:" + k) for k, v in sorted(g.nodes.items()))
    edges = tuple(CL.ClosureEdge(p, c, cls, "SYN-EVIDENCE", bool(content)) for p, c, cls, content in g.edges)
    return CL.ClosureRecord("CL-SYN", g.subject, "FEATURE", g.nodes[g.subject][1], "POL-SYN", "1", "h" * 8, nodes, edges, tuple(g.unresolved), tuple(), tuple(g.missing), not (g.missing or g.unresolved), taint_declared, ("SYN-FW",) if taint_declared else (), taint_declared, "PASS" if not taint_declared else "FAIL_CLOSED", (), 0, "R", "1", "h" * 8, "f" * 8)
def classify(g, pin):
    """-> (class, reasons, evidence). Every doubt is WITHHELD."""
    R = []
    if pin is None or type(pin) is not Pin: return WITHHELD, ["NO_INDEPENDENT_PIN"], None
    if g.digest() != pin.digest: R.append("GRAPH_DIFFERS_FROM_THE_PINNED_DIGEST")
    if g.subject != pin.subject or g.subject not in g.nodes: R.append("SUBJECT_NOT_THE_PINNED_ONE")
    if g.versions != pin.versions or any(g.nodes.get(k, (None, None))[1] != v for k, v in pin.versions.items()): R.append("NODE_VERSION_NOT_THE_PINNED_ONE")
    if g.declared not in ("ML_STANDALONE", "ML_FW_AUGMENTED"): R.append("DECLARED_CLASS_UNKNOWN")
    keys = {}
    for p, c, cls, content in g.edges:
        if cls not in CL.EDGE_CLASSES or cls == "UNKNOWN": R.append("UNKNOWN_EDGE_CLASS")
        if (p, c) in keys and keys[(p, c)] != (cls, content): R.append("CONTRADICTORY_EDGES")
        keys[(p, c)] = (cls, content)
        if p not in g.nodes or c not in g.nodes: R.append("EDGE_ENDPOINT_NOT_A_NODE")
    if g.missing: R.append("MISSING_EDGES")
    if g.unresolved: R.append("UNRESOLVED_EDGES")
    seen, fw, cyc = oracle(g)
    if cyc: R.append("CYCLE")
    if g.mg is not None:
        m, ge = g.mg
        if ge not in seen: R.append("GENERATION_NOT_AN_ANCESTOR_OF_THE_SUBJECT")
        if m not in seen: R.append("MODEL_NOT_AN_ANCESTOR_OF_THE_SUBJECT")
        if (m, ge) not in g.issuances: R.append("NO_ISSUANCE_FOR_THE_MODEL_GENERATION_PAIR")      # a self-asserted model id
    declared_aug = g.declared == "ML_FW_AUGMENTED"
    if fw and not declared_aug: R.append("FW_ANCESTRY_UNDECLARED")
    if declared_aug and not fw: R.append("AUGMENTED_DECLARED_BUT_NO_FW_ANCESTRY")
    try: v = CL.derive(_record(g, declared_aug and fw))
    except Refusal as e: v = None; R.append("CLOSURE_RECORD_REFUSED:" + e.code)
    if v is not None:
        want = {"FW_TAINT_REACHED", "FW_TAINT_DECLARED", "ML_FW_AUGMENTED_ANCESTRY_DECLARED"} if (declared_aug and fw) else set()
        if set(v.reasons) != want and not R: R.append("CLOSURE_DERIVATION_DISAGREES_WITH_THE_ORACLE:" + ",".join(sorted(set(v.reasons) ^ want))[:100])
        if v.derived_fw_taint != fw and not cyc: R.append("TAINT_DISAGREEMENT")
    cls = WITHHELD if R else (AUGMENTED if declared_aug else STANDALONE)
    return cls, sorted(set(R)), {"graph": g.digest(), "ancestors": sorted(seen), "fw": fw, "declared": g.declared, "qualified": False}
