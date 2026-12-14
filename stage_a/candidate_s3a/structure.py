"""R82 candidate structure/intent check (isolated, NON-AUTHORITATIVE, SIMULATION; CAND_* codes are candidate codes, not governed). A declared capability CLASS LABEL is not capability evidence: this module derives facts from the ACTUAL program bytes and binds SUPPLIED role evidence to that program's digest.
SOURCE LIMIT (stated, not closed): the governing text that prohibits determinant emulation (Parent V1.2 around 9702-10351, Annex around 5521) was NOT opened in R82; the prohibition is taken from the Manager's brief. The role vocabulary, the 2x2 determinant criterion and the codes below are SYNTHETIC SIM choices; no class is adopted and no independent assurance is given.
Detection is behavioural (probe vectors, exact arithmetic) so an algebraically equivalent graph is found, not only one written as `m11*m22 - m12*m21`; it is NOT a proof of absence (a program that only approximates or hides the determinant behind other structure is not claimed to be found)."""
import itertools
from ..errors import Refusal
from ..composer.expression import evaluator as EV
from . import scalar as Z

ROLE_MATRIX = {"MATRIX_M11": 0, "MATRIX_M12": 1, "MATRIX_M21": 2, "MATRIX_M22": 3}      # SYNTHETIC SIM role vocabulary
ROLE_OTHER = ("CROSS_PRODUCT_TERM",)
PROBES = ((2.0, 3.0, 5.0, 7.0), (1.0, 0.0, 0.0, 1.0), (3.0, 1.0, 4.0, 2.0), (-2.0, 5.0, 3.0, 4.0))      # (m11, m12, m21, m22); small integers: every product and difference is exact in binary64

def probe_determinant(program_bytes, meta):
    """-> {"inputs": names, "determinant_like": bool, "assignment": {name: cell index} or None}. A program with other than four inputs, or that cannot be evaluated on the probes, is NOT determinant-like (never an exception to the caller)."""
    prog, digest = Z.program_digest_of_bytes(program_bytes); m = Z.to_manifest(prog, meta); names = list(prog["inputs"]) if isinstance(prog, dict) else list(m.data["inputs"])
    out = {"program_digest": digest, "inputs": tuple(names), "determinant_like": False, "assignment": None}
    if len(names) != 4: return out
    for perm in itertools.permutations(range(4)):
        ok = True
        for pv in PROBES:
            series = {n: [pv[perm[i]]] for i, n in enumerate(names)}
            try: got = EV.evaluate(m, series)
            except Exception: return out
            if got != [pv[0] * pv[3] - pv[1] * pv[2]]: ok = False; break
        if ok: out["determinant_like"] = True; out["assignment"] = {n: perm[i] for i, n in enumerate(names)}; return out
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
    if len(matrix) == 4 and all(ROLE_MATRIX[roles[n]] == f["assignment"][n] for n in matrix): raise Refusal(f["program_digest"], code="CAND_PROHIBITED_DETERMINANT_EMULATION")      # the supplied roles say these are the four cells of one 2x2 matrix and the graph computes its determinant
    if matrix: raise Refusal(f["program_digest"], code="CAND_STRUCTURE_AMBIGUOUS_GENERIC_EXTENSION_HELD")                                                                         # matrix roles that do not line up with the computed structure: ambiguous, held
    return {"verdict": "ACCEPTED_ON_SELF_ASSERTED_ROLE_EVIDENCE", "evidence_id": ev["evidence_id"], "limit": "ROLE_EVIDENCE_IS_SELF_ASSERTED_NOT_VERIFIED", **f}
