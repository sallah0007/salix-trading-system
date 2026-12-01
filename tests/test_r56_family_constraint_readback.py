"""R56: opt-in SUPPLIED family-constraint readback inside the atomic registration transaction (candidate seam; legacy/no-port unchanged).
Allow must still reach the ORIGINAL terminal CLAIM_NOT_CONSTRUCTION_AUTHORIZED refusal (no append, claim untouched); no authority bypass is created."""
import unittest
from tests.test_registration_atomicity import (CanonicalIdentityStore, content_key, governed_claim, imported_row, install_test_clock, FrozenClock)
from datetime import datetime, timezone


def rig(self):
    store = CanonicalIdentityStore(); install_test_clock(self, FrozenClock(datetime.now(timezone.utc)))
    key = content_key(); governed_claim(store, "REQ-FC"); ident = imported_row(key, feature_id="gold.logret.fc")
    return store, key, ident


def run(store, key, ident, port=...):
    kw = {} if port is ... else {"family_constraint_readback": port}
    return store.commit_registration(identity=ident, creation=object(), content_key_composite=key.composite, request_id="REQ-FC", **kw)


def snap(store): return (tuple(c.state for c in store.claims), store.all(), len(store.creation_records))


class FamilyConstraintReadback(unittest.TestCase):
    def check_refused(self, port, code):
        store, key, ident = rig(self); before = snap(store)
        ok, err = run(store, key, ident, port)
        self.assertFalse(ok); self.assertEqual(err, code); self.assertEqual(snap(store), before)

    def test_no_port_is_legacy_terminal_authority_refusal(self):
        store, key, ident = rig(self); before = snap(store)
        ok, err = run(store, key, ident)
        self.assertEqual((ok, err), (False, "CLAIM_NOT_CONSTRUCTION_AUTHORIZED")); self.assertEqual(snap(store), before)

    def test_allow_reaches_the_original_authority_refusal_not_a_registration(self):
        store, key, ident = rig(self); before = snap(store); seen = []
        def port(i): seen.append(i); return {"ACTIVE_BLOCKING": False, "SCOPE_KEY": i.canonical_key}
        ok, err = run(store, key, ident, port)
        self.assertEqual((ok, err), (False, "CLAIM_NOT_CONSTRUCTION_AUTHORIZED")); self.assertEqual(seen, [ident]); self.assertEqual(snap(store), before)

    def test_active_blocking_refuses_before_append_and_consume(self):
        self.check_refused(lambda i: {"ACTIVE_BLOCKING": True, "SCOPE_KEY": i.canonical_key}, "FAMILY_CONSTRAINT_ACTIVE")

    def test_raising_malformed_unknown_foreign_scope_and_invalid_port_fail_closed(self):
        def boom(i): raise RuntimeError("x")
        self.check_refused(boom, "FAMILY_CONSTRAINT_READBACK_RAISED")
        self.check_refused(lambda i: None, "FAMILY_CONSTRAINT_READBACK_MALFORMED")
        self.check_refused(lambda i: {"SCOPE_KEY": i.canonical_key}, "FAMILY_CONSTRAINT_READBACK_MALFORMED")      # unknown: flag absent
        self.check_refused(lambda i: {"ACTIVE_BLOCKING": 0, "SCOPE_KEY": i.canonical_key}, "FAMILY_CONSTRAINT_READBACK_MALFORMED")  # non-bool
        self.check_refused(lambda i: {"ACTIVE_BLOCKING": False, "SCOPE_KEY": "OTHER"}, "FAMILY_CONSTRAINT_SCOPE_MISMATCH")
        self.check_refused(lambda i: {"ACTIVE_BLOCKING": False}, "FAMILY_CONSTRAINT_SCOPE_MISMATCH")
        self.check_refused("notcallable", "FAMILY_CONSTRAINT_READBACK_INVALID")

    def test_restoration_after_lift_allows_again_same_actual_transaction(self):
        store, key, ident = rig(self); state = {"blocked": True}
        port = lambda i: {"ACTIVE_BLOCKING": state["blocked"], "SCOPE_KEY": i.canonical_key}
        self.assertEqual(run(store, key, ident, port)[1], "FAMILY_CONSTRAINT_ACTIVE")
        state["blocked"] = False                                              # lift status event observed by the supplied readback
        self.assertEqual(run(store, key, ident, port)[1], "CLAIM_NOT_CONSTRUCTION_AUTHORIZED")

    def test_earlier_guards_still_precede_the_port(self):
        store, key, ident = rig(self); called = []
        ok, err = store.commit_registration(identity=ident, creation=object(), content_key_composite=key.composite, request_id="NO-SUCH",
                                            family_constraint_readback=lambda i: called.append(1) or {"ACTIVE_BLOCKING": True, "SCOPE_KEY": i.canonical_key})
        self.assertFalse(ok); self.assertEqual(called, []); self.assertNotIn("FAMILY", err)
