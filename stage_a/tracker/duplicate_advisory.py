"""B08: ADVISORY exact canonical-definition duplicate report (R54 proposal: exact canonical-formula-hash duplicate; semantic similarity stays ABSENT).
Pure, read-only, authority-free: it groups SUPPLIED (subject_key, definition_hash) pairs and reports groups where DISTINCT subjects share one definition hash. It never refuses, merges, retires or changes any registry state, and it does not
decide whether a duplicate is allowed (that is source-owned). `SEMANTIC_SIMILARITY` is explicitly NOT IMPLEMENTED so no reader mistakes absence of a report for absence of similarity."""
from dataclasses import dataclass
from ..errors import Refusal

SEMANTIC_SIMILARITY = "NOT_IMPLEMENTED_ADVISORY_ONLY"

@dataclass(frozen=True)
class DuplicateGroup:
    definition_hash: str
    subject_keys: tuple      # sorted, distinct, len >= 2
    authoritative: bool = False

def exact_definition_duplicates(pairs):
    seen = {}
    for p in pairs:
        if not (type(p) is tuple and len(p) == 2 and all(type(x) is str and x for x in p)): raise Refusal("pair", code="DUPLICATE_ADVISORY_INPUT_MALFORMED")
        seen.setdefault(p[1], set()).add(p[0])
    return tuple(DuplicateGroup(h, tuple(sorted(ks))) for h, ks in sorted(seen.items()) if len(ks) > 1)
