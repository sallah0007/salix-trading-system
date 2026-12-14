"""R84 candidate SIM golden-corpus ASSURANCE gate (isolated, NON-AUTHORITATIVE; SEPARATE from the governed certificate whose bytes, checks and digest are unchanged; CAND_/SIM_ labels only).

Manager R84 finding: replacing a golden corpus with seven different cases under the SAME labels (e.g. ADD(i+1., 2.) expecting i+3) still gave the same unqualified PASS through both routes, because the gate verifies the SUPPLIED vectors against two SUPPLIED implementations and nothing binds WHICH corpus was meant or whether it can detect a wrong implementation. A passing supplied test is therefore NOT assurance. `assurance` stays HELD unless ALL of:
  1. `golden_vector_gate` PASSes (supplied implementations, all five categories) over a corpus frozen once;
  2. the corpus identity (`golden_corpus_evidence`, type-tagged, hex fallback for huge integers) is AVAILABLE and equals an EXPECTED identity supplied SEPARATELY and independently of the corpus (a caller who supplies both from the same source gets no independence: this module cannot prove it);
  3. no category's examples are shared across categories (labels are not coverage);
  4. at least one SEMANTIC MUTANT is supplied and EVERY mutant FAILS the gate against the same corpus (semantic coverage control: a corpus that a wrong implementation also passes proves nothing). A surviving mutant HOLDS the assurance and is named.
Result labels: CANDIDATE_EVIDENCE, NOT_THE_GOVERNED_CERTIFICATE; `assured` is True only when every condition holds and even then means 'this supplied corpus detected these supplied mutants', never qualification."""
from ..tracker.typed_program_runtime import golden_vector_gate, golden_corpus_evidence, PASS, FAIL

def assurance(vectors, impl_a, impl_b, *, expected_identity=None, mutants=()):
    ev = golden_corpus_evidence(vectors, impl_a, impl_b); why = []
    if ev["gate_status"] != PASS: why.append("GATE_NOT_PASS:" + ev["gate_status"])
    if ev["corpus_identity"] is None: why.append("CORPUS_IDENTITY_UNAVAILABLE")
    if type(expected_identity) is not str or not expected_identity: why.append("EXPECTED_CORPUS_IDENTITY_NOT_SUPPLIED")
    elif ev["corpus_identity"] is not None and ev["corpus_identity"] != expected_identity: why.append("CORPUS_IDENTITY_DIFFERS_FROM_EXPECTED")
    if ev["categories_sharing_one_example"]: why.append("CATEGORIES_SHARE_ONE_EXAMPLE:" + ",".join(ev["categories_sharing_one_example"]))
    ms = tuple(mutants) if type(mutants) in (list, tuple) else None
    if not ms: why.append("NO_SEMANTIC_MUTANTS_SUPPLIED")
    else:
        for i, m in enumerate(ms):
            st, _w = golden_vector_gate(vectors, m, impl_b)
            if st != FAIL: why.append("MUTANT_SURVIVED:%d:%s" % (i, st))
    return {"assured": not why, "reasons": tuple(why), "evidence": ev, "labels": ("CANDIDATE_EVIDENCE", "NOT_THE_GOVERNED_CERTIFICATE", "SUPPLIED_CORPUS_ONLY")}
