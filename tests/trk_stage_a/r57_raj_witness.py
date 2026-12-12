"""Isolated TEST-ONLY witness model for the candidate RAJ basis representation (spec 2.2, plan D-1). Not a provider, not an adapter, not an effect.
It is a hash-chained list in memory so that the basis representations can be built and run through the PUBLIC candidate codec and checkers.
It proves nothing about any provider; it proves what the unchanged wire schema can and cannot represent."""
import hashlib
from stage_a.tracker.registry_candidate_synthetic.wire import Basis, BasisSlot, BasisVector, Scope, ScopeHeads

RAJ = b"RAJ"
GENESIS = b"\x00" * 32           # candidate choice (D-1 sub-choice): seq 0 with an all-zero head denotes an empty epoch; unsourced


class RajModel:
    def __init__(self, epoch=1, journal_id=RAJ):
        self.epoch, self.jid = epoch, journal_id
        self.records = []        # (seq, scope_key or None, kind, hash); seq starts at 1

    def _prev(self, seq):
        return GENESIS if seq == 0 else self.records[seq - 1][3]

    def append(self, scope, kind):
        seq = len(self.records) + 1
        sk = None if scope is None else scope.key()
        h = hashlib.sha256(self._prev(seq - 1) + seq.to_bytes(8, "big") + repr((sk, kind)).encode()).digest()
        self.records.append((seq, sk, kind, h)); return seq

    def cut(self, seq=None):
        """The common RAJ cut: ONE basis entry, whatever the number of scopes projected."""
        seq = len(self.records) if seq is None else seq
        return Basis(self.jid, self.epoch, seq, self._prev(seq))

    def common_cut_vector(self, seq=None):
        return BasisVector((self.cut(seq),))

    def common_cut_heads(self, scopes):
        return ScopeHeads(tuple(sorted(((s, self.jid) for s in scopes), key=lambda x: x[0].key())))

    def project(self, scope, at_seq=None):
        """Records of one namespace at or before the cut (the read-only filtered view)."""
        at = len(self.records) if at_seq is None else at_seq
        return tuple(r for r in self.records[:at] if r[1] == scope.key())

    def cut_matches(self, basis):
        """Provider-side check for a historical (basis_at) read: the retained history must carry exactly this (epoch, seq, hash)."""
        return (basis.journal_id == self.jid and basis.epoch == self.epoch and 0 <= basis.seq <= len(self.records)
                and basis.head_hash == self._prev(basis.seq))

    def withdrawn_derived_basis(self, scope, at_seq=None):
        """The representation of the earlier draft of 2.2 (WITHDRAWN): (RAJ id, epoch, seq and hash of the namespace's LAST record).
        None when the namespace has no record at the cut (empty namespace: no derivable head)."""
        p = self.project(scope, at_seq)
        return None if not p else Basis(self.jid, self.epoch, p[-1][0], p[-1][3])
