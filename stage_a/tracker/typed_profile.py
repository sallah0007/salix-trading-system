"""R55: the generic ASSEMBLY of the `typed_manifest_check` port that a row profile supplies to the independent row verifier / re-verification (`verify_row_step(typed_manifest_check=...)`).
It composes ONLY existing pieces: the persisted typed-manifest store, the SUPPLIED expression<->typed mapping port and a SUPPLIED `expression_hash_of(row)` port (which accepted expression manifest this row belongs to). Nothing is defaulted: a missing port refuses with a HELD code; no
mapping, program, table or codec instance is provided here. Candidate/SIM; typed hashes PROVISIONAL (see D13 reconciliation)."""
from ..errors import Refusal
from .typed_manifest_store import TypedManifestStore, TypedManifestBinding
def typed_manifest_check_port(*, obj_store, tables, mapping, expression_hash_of):
    if obj_store is None or tables is None or not callable(expression_hash_of): raise Refusal("ports", code="TYPED_PROFILE_PORT_MISSING_HELD")
    binding = TypedManifestBinding(TypedManifestStore(obj_store, tables), mapping)
    def _eh(row):
        try: eh = expression_hash_of(row)
        except Refusal: raise
        except Exception as e: raise Refusal(type(e).__name__, code="TYPED_PROFILE_EXPRESSION_HASH_UNAVAILABLE")
        if type(eh) is not str or not eh: raise Refusal("expression hash", code="TYPED_PROFILE_EXPRESSION_HASH_UNAVAILABLE")
        return eh
    def check(row): return binding.check_row(row, _eh(row))
    def declared_invariants(row): return binding.check_row_declared(row, _eh(row))           # (typed hash, declared invariant refs) from one load: the verifier compares the hash with check(row)'s
    def _exact(eh):
        if type(eh) is not str or not eh: raise Refusal("expression hash", code="TYPED_PROFILE_EXPRESSION_HASH_UNAVAILABLE")
        return eh
    check.declared_invariants = declared_invariants
    check.check_expression = lambda row, eh: binding.check_row(row, _exact(eh))                  # R74: the SAME single expression the verifier read ONCE (no second read of the supplied port), bound to this row's typed identity
    check.declared_for_expression = lambda row, eh: binding.check_row_declared(row, _exact(eh))
    check.relation = binding.typed_hash_for                                  # (expression hash) -> (typed hash hex, persisted + re-verified typed manifest); refuses UNBOUND/ABSENT/NOT_PERSISTED/corrupt
    check.expression_of = expression_hash_of                                 # (row) -> the accepted EXPRESSION manifest hash the supplied port says the row belongs to; maintenance compares it to the REQUESTED feature's accepted manifest
    return check
