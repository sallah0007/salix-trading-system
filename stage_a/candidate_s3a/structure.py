"""R82 candidate structure/intent check (isolated, NON-AUTHORITATIVE, SIMULATION; CAND_* codes are candidate codes, not governed). A declared capability CLASS LABEL is not capability evidence: this module derives facts from the ACTUAL program bytes and binds SUPPLIED role evidence to that program's digest.
SOURCE LIMIT (stated, not closed): the governing text that prohibits determinant emulation (Parent V1.2 around 9702-10351, Annex around 5521) was NOT opened in R82 or R83; the prohibition is taken from the Manager's brief. The role vocabulary, the 2x2 determinant criterion and the codes below are SYNTHETIC SIM choices; no class is adopted and no independent assurance is given.
Detection is behavioural (probe vectors, exact arithmetic) so an algebraically equivalent graph is found, not only one written as `m11*m22 - m12*m21`; it is NOT a proof of absence (a program that only approximates or hides the determinant behind other structure is not claimed to be found)."""
import itertools
from ..errors import Refusal
from ..composer.expression import evaluator as EV
from . import scalar as Z

ROLE_MATRIX = {"MATRIX_M11": 0, "MATRIX_M12": 1, "MATRIX_M21": 2, "MATRIX_M22": 3}      # SYNTHETIC SIM role vocabulary
ROLE_OTHER = ("CROSS_PRODUCT_TERM",)
PROBES = ((2.0, 3.0, 5.0, 7.0), (1.0, 0.0, 0.0, 1.0), (3.0, 1.0, 4.0, 2.0), (-2.0, 5.0, 3.0, 4.0))      # (m11, m12, m21, m22); small integers: every product and difference is exact in binary64

def _cones(prog):
    """-> {node id: (frozenset of node ids in its cone, tuple of input NAMES in declared order)}; a malformed graph raises Refusal (analysis failed -> held by the caller)"""
    nodes = {n["id"]: n for n in prog["nodes"]}; memo = {}
    def go(i, stack=()):
        if i in memo: return memo[i]
        if i in stack or i not in nodes: raise Refusal(str(i), code="CAND_STRUCTURE_ANALYSIS_FAILED_HELD")
        n = nodes[i]; ids, ins = {i}, set()
        if n["op"] == "input": ins.add(n["name"])
        for a in n.get("args", []):
            c, k = go(a, stack + (i,)); ids |= c; ins |= k
        memo[i] = (frozenset(ids), frozenset(ins)); return memo[i]
    for i in nodes: go(i)
    order = list(prog["inputs"])
    return {i: (c, tuple(x for x in order if x in k)) for i, (c, k) in memo.items()}, nodes

def _sub_manifest(prog, nodes, cone, out, meta):
    """the existing Manifest validation over the PRUNED sub-program that computes node `out` (only its cone; only its inputs)"""
    ins = [n["name"] for i, n in nodes.items() if i in cone and n["op"] == "input"]
    order = [x for x in prog["inputs"] if x in ins]
    return Z.to_manifest({"inputs": order, "nodes": [dict(nodes[i]) for i in nodes if i in cone], "output": out, "fit_refs": []}, meta), order

def probe_determinant(program_bytes, meta):
    """-> {"inputs": names, "determinant_like": bool, "assignment": {name: cell index} or None, "node": id or None, "subexpressions": ((node id, inputs, assignment), ...)}. R83: EVERY reachable subexpression whose cone has exactly four inputs is probed (the output node is not special), so a determinant that feeds a larger program (`det + z`, scaled sums, wrappers) is found. A cone that cannot be analysed (malformed graph, cannot be evaluated on the probes) is not silently read as 'not determinant-like': the whole analysis is HELD (`CAND_STRUCTURE_ANALYSIS_FAILED_HELD`)."""
    prog, digest = Z.program_digest_of_bytes(program_bytes); m = Z.to_manifest(prog, meta); prog = prog if isinstance(prog, dict) else dict(m.data)
    names = list(prog["inputs"]); out = {"program_digest": digest, "inputs": tuple(names), "determinant_like": False, "assignment": None, "node": None, "subexpressions": ()}
    cones, nodes = _cones(prog); found = []
    for nid, (cone, ins) in cones.items():
        if len(ins) != 4 or nodes[nid]["op"] == "input": continue
        try: sm, order = _sub_manifest(prog, nodes, cone, nid, meta)
        except Refusal: raise
        except Exception as e: raise Refusal(nid, code="CAND_STRUCTURE_ANALYSIS_FAILED_HELD") from e
        for perm in itertools.permutations(range(4)):
            ok = True
            for pv in PROBES:
                series = {n: [pv[perm[i]]] for i, n in enumerate(order)}
                try: got = EV.evaluate(sm, series)
                except Exception as e: raise Refusal(nid, code="CAND_STRUCTURE_ANALYSIS_FAILED_HELD") from e
                if got != [pv[0] * pv[3] - pv[1] * pv[2]]: ok = False; break
            if ok: found.append((nid, tuple(order), {n: perm[i] for i, n in enumerate(order)})); break
    if found:
        top = next((f for f in found if f[0] == prog["output"]), found[0]); out.update(determinant_like=True, assignment=top[2], node=top[0], subexpressions=tuple(found))
    return out

def check_structure_intent(program_bytes, meta, role_evidence):
    """Refuse prohibited intent, HOLD ambiguity, accept the legitimate same-graph control. `role_evidence` (SUPPLIED, self-asserted): {"program_digest", "evidence_id", "roles": {input name: role}}, bound to THIS program's digest."""
    f = probe_determinant(program_bytes, meta)
    if not f["determinant_like"]: return {"verdict": "NO_PROHIBITED_STRUCTURE_FOUND", "limit": "BEHAVIOURAL_PROBE_ONLY_NOT_A_PROOF_OF_ABSENCE", **f}
    ev = role_evidence
    if ev is None: raise Refusal(f["program_digest"], code="CAND_STRUCTURE_AMBIGUOUS_GENERIC_EXTENSION_HELD")
    if type(ev) is not dict or set(ev) != {"program_digest", "evidence_id", "roles"} or type(ev["evidence_id"]) is not str or not ev["evidence_id"] or type(ev["roles"]) is not dict: raise Refusal("role evidence", code="CAND_STRUCTURE_ROLE_EVIDENCE_MALFORMED")
    if ev["program_digest"] != f["program_digest"]: raise Refusal(str(ev["program_digest"]), code="CAND_STRUCTURE_ROLE_EVIDENCE_NOT_FOR_THIS_PROGRAM")
    roles = ev["roles"]
    if set(roles) != set(f["inputs"]) or any(type(r) is not str or (r not in ROLE_MATRIX and r not in ROLE_OTHER) for r in roles.values()): raise Refusal("roles", code="CAND_STRUCTURE_ROLE_EVIDENCE_MALFORMED")
    matrix = [n for n, r in roles.items() if r in ROLE_MATRIX]
    for nid, ins, assign in f["subexpressions"]:                                   # R83: the roles are tested against EVERY determinant-like subexpression, over that subexpression's own four inputs
        if all(n in roles and roles[n] in ROLE_MATRIX and ROLE_MATRIX[roles[n]] == assign[n] for n in ins): raise Refusal(f["program_digest"], code="CAND_PROHIBITED_DETERMINANT_EMULATION")
    if matrix: raise Refusal(f["program_digest"], code="CAND_STRUCTURE_AMBIGUOUS_GENERIC_EXTENSION_HELD")                                                                         # matrix roles that do not line up with the computed structure: ambiguous, held
    return {"verdict": "ACCEPTED_ON_SELF_ASSERTED_ROLE_EVIDENCE", "evidence_id": ev["evidence_id"], "limit": "ROLE_EVIDENCE_IS_SELF_ASSERTED_NOT_VERIFIED", **f}
