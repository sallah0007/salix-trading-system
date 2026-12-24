"""R84 candidate SIM golden-corpus ASSURANCE gate (isolated, NON-AUTHORITATIVE; SEPARATE from the governed certificate whose bytes, checks and digest are unchanged; CAND_/SIM_ labels only).

Manager R84 finding: replacing a golden corpus with seven different cases under the SAME labels (e.g. ADD(i+1., 2.) expecting i+3) still gave the same unqualified PASS through both routes, because the gate verifies the SUPPLIED vectors against two SUPPLIED implementations and nothing binds WHICH corpus was meant or whether it can detect a wrong implementation. A passing supplied test is therefore NOT assurance. `assurance` stays HELD unless ALL of:
  1. `golden_vector_gate` PASSes (supplied implementations, all five categories) over a corpus frozen once;
  2. the corpus identity (`golden_corpus_evidence`, type-tagged, hex fallback for huge integers) is AVAILABLE and equals an EXPECTED identity supplied SEPARATELY and independently of the corpus (a caller who supplies both from the same source gets no independence: this module cannot prove it);
  3. no category's examples are shared across categories (labels are not coverage);
  4. at least one SEMANTIC MUTANT is supplied and EVERY mutant FAILS the gate against the same corpus (semantic coverage control: a corpus that a wrong implementation also passes proves nothing). A surviving mutant HOLDS the assurance and is named.
Result labels: CANDIDATE_EVIDENCE, NOT_THE_GOVERNED_CERTIFICATE; `assured` is True only when every condition holds and even then means 'this supplied corpus detected these supplied mutants', never qualification."""
from ..errors import Refusal
from ..tracker.typed_program_runtime import golden_vector_gate, golden_corpus_evidence, PASS, FAIL, HELD, CATEGORIES, _vector_copy, _snap, _typed_bytes

def _identity(vs):
    from ..storage.byte_primitives import domain_hash
    return domain_hash("TRK/GOLDEN_CORPUS_V2", _typed_bytes([(v["id"], v["category"], v["inputs"], v["expect"]) for v in vs]))

def _attempt(frozen, impl):
    """R85: evaluate ONE implementation over the SAME frozen corpus and classify every attempt: MATCH; MISMATCH (the implementation ANSWERED, as bytes or as a Refusal code, and the answer differs from the expectation = SEMANTIC evidence); ERROR (a non-Refusal exception, a non-bytes answer or a malformed refusal = NOT semantic evidence). -> (matches, mismatches, errors)"""
    m = x = e = 0
    for v in frozen:
        try: got = ("OK", impl(_snap(v["inputs"])))
        except Refusal as r: got = ("REFUSE", r.code)
        except Exception: e += 1; continue
        if got[0] == "OK" and type(got[1]) is not bytes: e += 1; continue
        if got[0] == "REFUSE" and type(got[1]) is not str: e += 1; continue
        if type(got[1]) is not type(v["expect"][1]) or got != v["expect"]: x += 1
        else: m += 1
    return m, x, e

def assurance(vectors, impl_a, impl_b, *, expected_identity=None, mutants=()):
    """R85: the corpus is FROZEN ONCE (a deep, typed copy) and its identity recorded; the SAME frozen corpus is used for the normal pair AND every mutant; the supplied object is re-identified at the end (an evaluator that edits the supplied corpus while it runs is held: `CORPUS_MUTATED_DURING_ASSURANCE`); the evaluator pair is bound throughout (same objects and code); a mutant is KILLED only by SEMANTIC mismatch evidence - an exception, malformed answer or indeterminate attempt HOLDS (`MUTANT_ERRORED`) and an evaluator that errors in the normal pair holds."""
    why = []
    try: frozen = _vector_copy(vectors) if type(vectors) in (list, tuple) else None
    except (TypeError, RuntimeError): frozen = None
    if not frozen: return {"assured": False, "reasons": ("CORPUS_ABSENT_OR_MALFORMED",), "evidence": None, "labels": ("CANDIDATE_EVIDENCE", "NOT_THE_GOVERNED_CERTIFICATE", "SUPPLIED_CORPUS_ONLY")}
    try: ident = _identity(frozen)
    except Exception: ident = None
    pair = (impl_a, impl_b, getattr(impl_a, "__code__", None), getattr(impl_b, "__code__", None))
    ev = golden_corpus_evidence(frozen, impl_a, impl_b)                                       # a snapshot: every later call uses `frozen`, never the supplied object
    if ev["gate_status"] != PASS: why.append("GATE_NOT_PASS:" + ev["gate_status"])
    if ident is None or ev["corpus_identity"] is None: why.append("CORPUS_IDENTITY_UNAVAILABLE")
    if type(expected_identity) is not str or not expected_identity: why.append("EXPECTED_CORPUS_IDENTITY_NOT_SUPPLIED")
    elif ident is not None and ident != expected_identity: why.append("CORPUS_IDENTITY_DIFFERS_FROM_EXPECTED")
    if ev["categories_sharing_one_example"]: why.append("CATEGORIES_SHARE_ONE_EXAMPLE:" + ",".join(ev["categories_sharing_one_example"]))
    ms = tuple(mutants) if type(mutants) in (list, tuple) else None
    if not ms: why.append("NO_SEMANTIC_MUTANTS_SUPPLIED")
    else:
        for i, m in enumerate(ms):
            if not callable(m): why.append("MUTANT_NOT_CALLABLE:%d" % i); continue
            ok, bad, err = _attempt(frozen, m)
            if err: why.append("MUTANT_ERRORED:%d:%d" % (i, err))                              # error / malformed / indeterminate attempts are not kills
            elif bad == 0: why.append("MUTANT_SURVIVED:%d:%s" % (i, PASS))
    if (impl_a, impl_b, getattr(impl_a, "__code__", None), getattr(impl_b, "__code__", None)) != pair: why.append("EVALUATOR_PAIR_CHANGED")
    try: now = _identity(_vector_copy(vectors))
    except Exception: now = None
    if now != ident: why.append("CORPUS_MUTATED_DURING_ASSURANCE")
    return {"assured": not why, "reasons": tuple(why), "evidence": ev, "labels": ("CANDIDATE_EVIDENCE", "NOT_THE_GOVERNED_CERTIFICATE", "SUPPLIED_CORPUS_ONLY")}
