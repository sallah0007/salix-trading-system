"""Official candidate interfaces. They ALWAYS refuse: I-ATOM-1 (one conditional effect across C, N and O), I-PROOF-1 and I-AUTH-1 are HELD.

No default allow and no test switch exist on these interfaces. A synthetic positive branch lives only in tests (a verifier double that is NOT importable from here).
Supplied booleans, fixtures and cryptographic shape are never authorization. A refusal performs ZERO authority writes (it touches no store and no journal).
"""
from . import LABEL

HELD_I_ATOM_1 = "HELD_I_ATOM_1"
HELD_I_PROOF_1 = "HELD_I_PROOF_1"
HELD_I_AUTH_1 = "HELD_I_AUTH_1"

class Refusal:
    __slots__ = ("code", "label", "authority_writes")
    def __init__(self, code): self.code = code; self.label = LABEL; self.authority_writes = 0
    def __repr__(self): return "Refusal(%s)" % self.code
    ok = False

def commit_new(*_args, **_kwargs):
    """COMMIT_NEW: held on I-ATOM-1. Reads nothing, writes nothing."""
    return Refusal(HELD_I_ATOM_1)

def commit_reuse(*_args, **_kwargs):
    """COMMIT_REUSE: held on I-ATOM-1. Reads nothing, writes nothing."""
    return Refusal(HELD_I_ATOM_1)

def validate_delivery_proof(*_args, **_kwargs):
    """Official delivery validator (I-PROOF-1): always refuses its held input."""
    return Refusal(HELD_I_PROOF_1)

def validate_origin_proof(*_args, **_kwargs):
    """Official origin validator (I-AUTH-1): always refuses its held input."""
    return Refusal(HELD_I_AUTH_1)
