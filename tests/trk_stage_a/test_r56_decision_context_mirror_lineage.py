"""R56: Decision Context V4 F (DRIVE_MIRROR_DIVERGENCE against the PINNED revision, never the head) and A0/C lineage fields. All ports are SUPPLIED TEST callables: the SALIX CONTENT_HASH /
canonical-object hash rules are NOT specified by the source and are never defaulted here; no Drive write, no custody, no authority."""
import hashlib
import pytest
from stage_a.errors import Refusal
from stage_a.context import decision_context as D

TEXT = "decision text v1"
H = lambda t: "h:" + hashlib.sha256(t.encode()).hexdigest()
FILE, REV = "FILE-1", "REV-7"


def human(**kw):
    o = {k: "x" for k in D.ENVELOPE_REQUIRED}
    o.update(CONTEXT_DOMAIN="TRACKER_LIFECYCLE", ORIGIN="HUMAN_GOVERNANCE", DECISION_CONTEXT_ID="C1", DRIVE_FILE_ID=FILE, DRIVE_REVISION_ID=REV,
             FULL_DECISION_TEXT=TEXT, CONTENT_HASH=H(TEXT), CANONICAL_CONTEXT_OBJECT_HASH="canon-1"); o.update(kw); return o


def reader(store, calls=None):
    def r(f, rev):
        if calls is not None: calls.append((f, rev))
        return store[(f, rev)]
    return r


def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code


def test_pinned_revision_verified_and_head_edit_does_not_matter():
    calls = []
    store = {(FILE, REV): TEXT, (FILE, "REV-9-HEAD"): "someone edited the head later"}
    r = D.verify_drive_mirror(human(), reader(store, calls), H)
    assert r == {"pinned_revision": "VERIFIED", "canonical_object": "NOT_PERFORMED_NO_HASH_RULE_SUPPLIED", "AUTHORITATIVE": False}
    assert calls == [(FILE, REV)]                                              # only the pinned revision is ever requested; the later head is irrelevant


def test_divergence_cases_fail_closed():
    assert code(D.verify_drive_mirror, human(), reader({(FILE, REV): TEXT + " edited in place"}), H) == "DRIVE_MIRROR_DIVERGENCE"          # pinned revision bytes differ
    assert code(D.verify_drive_mirror, human(CONTENT_HASH="h:wrong"), reader({(FILE, REV): TEXT}), H) == "DRIVE_MIRROR_DIVERGENCE"        # mirror text no longer hashes to CONTENT_HASH
    assert code(D.verify_drive_mirror, human(FULL_DECISION_TEXT="other", CONTENT_HASH=H("other")), reader({(FILE, REV): TEXT}), H) == "DRIVE_MIRROR_DIVERGENCE"   # self-consistent mirror but not the pinned bytes
    assert code(D.verify_drive_mirror, human(), reader({(FILE, REV): TEXT}), H, lambda o: "canon-2") == "DRIVE_MIRROR_DIVERGENCE"          # canonical object mismatch
    assert D.verify_drive_mirror(human(), reader({(FILE, REV): TEXT}), H, lambda o: "canon-1")["canonical_object"] == "VERIFIED"


def test_unrecoverable_pinned_revision_ports_and_scope_fail_closed():
    assert code(D.verify_drive_mirror, human(CONTENT_HASH="h:wrong"), reader({}), H) == "DRIVE_MIRROR_DIVERGENCE"        # a self-inconsistent mirror is divergent even before Drive can be read
    assert code(D.verify_drive_mirror, human(), reader({}), H) == "DRIVE_PINNED_REVISION_UNRECOVERABLE"                                    # KeyError from the port
    assert code(D.verify_drive_mirror, human(), lambda f, r: None, H) == "DRIVE_PINNED_REVISION_UNRECOVERABLE"
    assert code(D.verify_drive_mirror, human(), lambda f, r: b"bytes", H) == "DRIVE_PINNED_REVISION_UNRECOVERABLE"
    def bad(t): raise RuntimeError("x")
    assert code(D.verify_drive_mirror, human(), reader({(FILE, REV): TEXT}), bad) == "DRIVE_MIRROR_PORT_RAISED"
    assert code(D.verify_drive_mirror, human(), reader({(FILE, REV): TEXT}), H, bad) == "DRIVE_MIRROR_PORT_RAISED"
    assert code(D.verify_drive_mirror, human(), None, H) == "DRIVE_MIRROR_PORT_INVALID"
    assert code(D.verify_drive_mirror, human(), reader({(FILE, REV): TEXT}), H, "notcallable") == "DRIVE_MIRROR_PORT_INVALID"
    assert code(D.verify_drive_mirror, human(ORIGIN="SYSTEM"), reader({(FILE, REV): TEXT}), H) == "DRIVE_MIRROR_ONLY_FOR_HUMAN_GOVERNANCE"
    assert code(D.verify_drive_mirror, human(DRIVE_REVISION_ID=None), reader({(FILE, REV): TEXT}), H) == "HUMAN_MIRROR_FIELD_MISSING"


def test_lineage_fields_conditional_nonblank_and_never_self():
    D.check_envelope(human())                                                                                       # absent lineage: legal
    D.check_envelope(human(CORRECTS_CONTEXT_ID="C0", RESPONDS_TO_CONTEXT_ID="C0b", SUPERSEDES_CONTEXT_ID="C0c", CONTROL_ID=None, CONTROL_VERSION=None))
    for k in D.LINEAGE_FIELDS:
        assert code(D.check_envelope, human(**{k: "C1"})) == "CONTEXT_LINEAGE_SELF_REFERENCE", k
        assert code(D.check_envelope, human(**{k: "  "})) == "CONTEXT_LINEAGE_REF_MALFORMED", k
        assert code(D.check_envelope, human(**{k: 7})) == "CONTEXT_LINEAGE_REF_MALFORMED", k
        D.check_envelope(human(**{k: None}))                                                                        # explicit None = not present


# ---- Root167: ports may not change what is being verified ----------------------------------------------------------------------------------------------------
def test_reader_mutating_the_envelope_text_is_refused_and_original_restoration_verifies():
    o = human()
    def r(f, rev): o["FULL_DECISION_TEXT"] = "CHANGED DURING PINNED REVISION READ"; return TEXT
    assert code(D.verify_drive_mirror, o, r, H) == "DRIVE_MIRROR_ENVELOPE_CHANGED_DURING_CHECK"
    assert D.verify_drive_mirror(human(), reader({(FILE, REV): TEXT}), H)["pinned_revision"] == "VERIFIED"       # exact original with a genuine reader


def test_reader_hash_and_canonical_callbacks_mutating_the_original_are_refused_and_basis_is_detached():
    o = human()
    def r(f, rev): o["CONTENT_HASH"] = "h:other"; return TEXT
    assert code(D.verify_drive_mirror, o, r, H) == "DRIVE_MIRROR_ENVELOPE_CHANGED_DURING_CHECK"
    o2 = human()
    def canon(env): o2["CANONICAL_CONTEXT_OBJECT_HASH"] = "canon-X"; return "canon-1"
    assert code(D.verify_drive_mirror, o2, reader({(FILE, REV): TEXT}), H, canon) == "DRIVE_MIRROR_ENVELOPE_CHANGED_DURING_CHECK"
    o3 = human(); seen = []
    def hf(t):
        seen.append(t)
        o3["FULL_DECISION_TEXT"] = "mutated by the hash port"                                                       # mutating inside the hash callback is also detected
        return H(t)
    assert code(D.verify_drive_mirror, o3, reader({(FILE, REV): TEXT}), hf) == "DRIVE_MIRROR_ENVELOPE_CHANGED_DURING_CHECK" and seen[0] == TEXT


def test_genuine_pinned_positive_later_head_irrelevant_and_no_authority_after_the_guard():
    calls = []; o = human()
    r = D.verify_drive_mirror(o, reader({(FILE, REV): TEXT, (FILE, "HEAD"): "later"}, calls), H, lambda env: "canon-1")
    assert r == {"pinned_revision": "VERIFIED", "canonical_object": "VERIFIED", "AUTHORITATIVE": False} and calls == [(FILE, REV)] and o == human()


def test_canonical_callback_receives_a_detached_copy_its_own_edits_do_not_leak():
    o = human()
    def canon(env): env["FULL_DECISION_TEXT"] = "scribbled on the callback's copy"; return "canon-1"
    assert D.verify_drive_mirror(o, reader({(FILE, REV): TEXT}), H, canon)["canonical_object"] == "VERIFIED" and o == human()
