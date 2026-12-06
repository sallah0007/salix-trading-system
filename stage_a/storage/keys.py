"""Object-store key layout. Journal records are content-addressed per (seq, hash) so an orphan from a
fenced-out writer can never block the accepted record for the same seq."""
from ..errors import Refusal

def _ns(ns: str) -> str:
    if not ns or ".." in ns or ns.startswith("/") or "\x00" in ns or "//" in ns:
        raise Refusal(repr(ns), code="BAD_NAMESPACE")
    return ns

def head_key(ns): return "head/%s" % _ns(ns)
def journal_prefix(ns): return "journal/%s/" % _ns(ns)
def _exact_hex64(h): return type(h) is str and len(h) == 64 and all(c in "0123456789abcdef" for c in h)
def journal_key(ns, seq, rec_hash):
    # exact int (a bool or int subclass is not a sequence number) and an exact lowercase 64-hex hash: a 64-character text with '/' would otherwise alter the key layout
    if type(seq) is not int or seq < 1 or not _exact_hex64(rec_hash):
        raise Refusal("%r %r" % (seq, rec_hash), code="BAD_JOURNAL_KEY")
    return "%s%020d/%s" % (journal_prefix(ns), seq, rec_hash)
def accepted_materialization_key(materialization_hash):
    """CANDIDATE internal key (not a governed schema): the exact materialization record the acceptance verified, content-addressed by its own materialization_hash."""
    if len(materialization_hash) != 64 or any(c not in "0123456789abcdef" for c in materialization_hash):
        raise Refusal(materialization_hash, code="BAD_MATERIALIZATION_KEY")
    return "accepted-materialization/%s" % materialization_hash
def artifact_key(manifest_hash):
    if len(manifest_hash) != 64 or any(c not in "0123456789abcdef" for c in manifest_hash):
        raise Refusal(manifest_hash, code="BAD_ARTIFACT_KEY")
    return "artifact/%s" % manifest_hash
