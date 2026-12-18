"""R107 item 12 (SIM; CODER_AUTHORED; `qualified` False; imports nothing from fw/ml/tests/gateway): the FINAL ML row actually returned by `MLConsumerPath.consume` is compared, field by field and type by type, with an INDEPENDENT expectation BEFORE any adoption, write or receipt. R106 compared the delivered object only on the route; `_row_digest` read `self.entry`, so a row whose id, generation ref or bindings changed AFTER the first route completed 6/6 with identical stored bytes. Named limit: the expectation is built from the world's own supplied inputs (the row label, the generation ref, the supplied binding), not from a governed source."""
from ..errors import Refusal
from ..storage.byte_primitives import domain_hash
FIELDS = ("row_id", "generation_binding_ref", "row_eligibility_reason", "row_exclusion_reason", "bindings", "absence_applied")
def problems(row, expected: dict):
    """-> list of field names whose ACTUAL value is not the expected one (equality AND identical repr, so 1 vs True or tuple vs list cannot pass); a row of another shape is one problem."""
    if row is None or any(not hasattr(row, f) for f in FIELDS): return ["row_shape"]
    if set(expected) != set(FIELDS): return ["expectation_incomplete"]
    return [f for f in FIELDS if getattr(row, f) != expected[f] or repr(getattr(row, f)) != repr(expected[f])]
def require(row, expected: dict, code):
    bad = problems(row, expected)
    if bad: raise Refusal(",".join(bad), code=code + ":" + ",".join(bad))
def digest(row):
    return domain_hash("SIM_ML_FINAL_ROW_V1", repr(tuple(repr(getattr(row, f)) for f in FIELDS)).encode())
