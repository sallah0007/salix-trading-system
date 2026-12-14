"""R82 items 14-15 (C1 stays DESIGN AND TEST ONLY; no runtime change; no trigger or exemption adopted). CORRECTIONS to R81:
(a) R81 claimed the Core has no `binding_defect` validator: WRONG. `row_maintenance.binding_defect(b, subject, core)` (module function), `owner_defect` and `record_row_maintenance` exist; this file exercises them on all four strict routes (positive and removal controls).
(b) the R81 model hardcoded `verified_after_last_request=True` at S0 and S6; here the model reads the ACTUAL durable state (`required_coverage`, `_replay()["health"][k]` l1/l2/covers, `awaiting`) as its independent proof and the C1-B proposal is the only rule applied to it.
Routes: the four R80 strict routes (54/60/2/1/62, settlement shortcut OFF). DIVERGENCES from C1-B are pinned EXACTLY per route (a closed gap or a new one fails the suite)."""
import dataclasses as dc
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.storage.authority_class import SimulationStore
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import row_maintenance as RM
from .test_r81_c1_reference_model import RefLegacyHist, RefTypedHist, RefLegacyTwin, RefTypedTwin

LABELS = ("S0 registered, never maintained", "S7 ROWS required durably, no L2 yet", "S1 cut before ROWS, same process", "S2 cut before, after restart", "S3 cut after ROWS, same process",
          "S3r cut after, repeated restart", "S5 completed maintenance", "S6 unrelated subject held")


def c1b_holds(req, cov, pend, l1, l2):
    """C1-B rule (design proposal under test): hold while a request is pending, or while any required kind (ROWS is required from registration) lacks PASS proof newer than the last request."""
    return pend or not (l1 == "PASS" and l2 == "PASS" and (frozenset(req) | {"ROWS"}) <= frozenset(cov))


class RuleUnit:
    def test_0_rule_unit_each_term_decides_alone(self):
        full = (("ROWS", "SEGMENTS"), ("ROWS", "SEGMENTS"), False, "PASS", "PASS")
        self.assertFalse(c1b_holds(*full))
        self.assertTrue(c1b_holds(full[0], full[1], True, "PASS", "PASS"))            # pending alone holds
        self.assertTrue(c1b_holds(full[0], ("SEGMENTS",), False, "PASS", "PASS"))     # missing required kind alone holds
        self.assertTrue(c1b_holds(("SEGMENTS",), ("SEGMENTS",), False, "PASS", "PASS"))   # ROWS implied from registration
        self.assertTrue(c1b_holds(*(full[:3] + ("PASS", "FAIL"))))                    # failed L2 holds
        self.assertTrue(c1b_holds(*(full[:3] + ("PASS", None))))                      # absent L2 holds (no L1-only success)


class M(RuleUnit):
    def state(self, c, k):
        h = c._replay()["health"].get(k) or {}
        return frozenset(c.required_coverage(k)), frozenset(h.get("covers") or ()), bool(c.awaiting(k)), h.get("l1"), h.get("l2")

    def held(self, n):
        fw, ml = self.sdeliver("B", n, 0)
        if isinstance(fw, G.Binding):
            self.assertTrue(ml.included)
            return False
        self.assertEqual((type(fw).__name__, fw.code), ("Refusal", "NON_DELIVERY"))                   # exact denial, never any exception
        self.assertFalse(ml.included)
        return True

    def row(self, label, c, k, n):
        req, cov, pend, l1, l2 = self.state(c, k)
        model_holds = c1b_holds(req, cov, pend, l1, l2)        # C1-B read over the ACTUAL state
        return label, self.held(n), model_holds, (sorted(req), sorted(cov), pend, l1, l2)

    def table(self):
        rows = []
        c, k = self.start()
        rows.append(self.row(LABELS[0], c, k, "m0"))
        self.setUp(); c, k = self.start(); c.require_coverage(k, "ROWS")
        rows.append(self.row(LABELS[1], c, k, "m7"))
        self.setUp(); self.start(); c, k = self.cut("before")
        rows.append(self.row(LABELS[2], c, k, "m1"))
        self.restart(); c, k = self.core(), self.key()
        rows.append(self.row(LABELS[3], c, k, "m2"))
        self.setUp(); self.start(); c, k = self.cut("after")
        rows.append(self.row(LABELS[4], c, k, "m3"))
        self.restart(); self.restart(); c, k = self.core(), self.key()
        rows.append(self.row(LABELS[5], c, k, "m3r"))
        self.setUp(); self.start(); self.maint(16); c, k = self.core(), self.key()
        rows.append(self.row(LABELS[6], c, k, "m5"))
        c.require_coverage("OTHER/SCOPE/f/1", "ROWS"); c.request_reverification("OTHER/SCOPE/f/1", "ROW_PUBLISHED")
        rows.append(self.row(LABELS[7], c, k, "m6"))
        return rows

    # ---- binding / owner validation before durable effect (corrects R81) ----
    def test_1_binding_and_owner_validation_precede_any_durable_effect_positive_and_negative(self):
        c, k = self.start(); b = self.o["B"][1]._sv[k]; head = c._j.head()
        self.assertIsNone(RM.binding_defect(b, k, c))
        self.assertEqual(RM.binding_defect(b, "other-subject", c), "BINDING_SUBJECT_MISMATCH")
        bad = dc.replace(b, store=SimulationStore(InMemoryObjectStore()))
        with self.assertRaises(Refusal) as r: RM.record_row_maintenance(c, bad, now=16, max_age=50)
        self.assertEqual(r.exception.code, "BINDING_OWNER_UNVERIFIABLE"); self.assertEqual(c._j.head(), head)          # refused BEFORE any journal write
        bad.store.put_if_absent(RM.OWNER_KEY, b"other")
        with self.assertRaises(Refusal) as r: RM.record_row_maintenance(c, bad, now=16, max_age=50)
        self.assertEqual(r.exception.code, "BINDING_STORE_NOT_THE_OWNER"); self.assertEqual(c._j.head(), head); self.assertFalse(c.awaiting(k))      # and no request was recorded
        out = RM.record_row_maintenance(c, b, now=16, max_age=50)
        self.assertIn("l2", out); self.assertNotEqual(c._j.head(), head)                                                  # POSITIVE control: the good binding records, only then the journal moves

    def test_2_removing_the_validator_lets_a_bad_binding_reach_a_durable_effect_and_restoring_it_refuses_again(self):
        c, k = self.start(); b = self.o["B"][1]._sv[k]; head = c._j.head(); orig = RM.binding_defect
        RM.binding_defect = lambda *a, **kw: None                                                                          # REMOVAL control (disposable; restored in finally)
        try: RM.record_row_maintenance(c, dc.replace(b, store=SimulationStore(InMemoryObjectStore())), now=16, max_age=50)
        except Refusal: pass
        finally: RM.binding_defect = orig
        self.assertNotEqual(c._j.head(), head)                                                                             # with the validator gone a foreign-store binding WROTE to the journal
        head = c._j.head()
        with self.assertRaises(Refusal) as r: RM.record_row_maintenance(c, dc.replace(b, store=SimulationStore(InMemoryObjectStore())), now=16, max_age=50)
        self.assertEqual((r.exception.code, c._j.head()), ("BINDING_OWNER_UNVERIFIABLE", head))                           # restored: refused, journal unchanged

    # ---- C1-B model driven by the ACTUAL durable state ----
    def test_3_c1b_model_over_the_actual_state_pins_the_exact_divergences(self):
        rows = self.table(); got = {l: (a, m) for l, a, m, _ in rows}
        self.assertEqual(got[LABELS[0]], (False, True))                                         # S0 on ALL four routes: nothing requires or verifies ROWS and fresh delivery SUCCEEDS where C1-B holds
        self.assertTrue(got[LABELS[1]][1])                                                      # the model: a required kind without proof HOLDS (no L1-only success)
        div = sorted(l for l, a, m, _ in rows if a != m)
        self.assertEqual(div, sorted(self.EXPECTED_DIVERGENCE), (self.__class__.__name__, rows))
        for l in (LABELS[2], LABELS[4], LABELS[5], LABELS[6]): self.assertEqual(got[l][0], got[l][1], l)    # agreement cells
        self.assertEqual(got[LABELS[7]][0], self.ERA)                                           # independent scope: another subject's hold does not change THIS subject (hist: held by its own failed L2; twins: delivered)


# OBSERVED on all four strict routes (pinned): S0 (fresh delivery before any ROWS requirement/verification), S2 (a cut-before leaves only a request that a restart clears) and S7 (a durable ROWS requirement with NO covering L2 still delivers: `required L2 unavailable => hold` is NOT implemented at delivery today)
DIV = (LABELS[0], LABELS[3], LABELS[1])


def _mk(name, base, expected):
    cls = type(name, (M, base), {"EXPECTED_DIVERGENCE": expected})
    for n in [n for n in dir(base) if n.startswith("test_") and n not in dir(M)]: setattr(cls, n, None)
    return cls


C1LegacyHist = _mk("C1LegacyHist", RefLegacyHist, DIV)
C1TypedHist = _mk("C1TypedHist", RefTypedHist, DIV)
C1LegacyTwin = _mk("C1LegacyTwin", RefLegacyTwin, DIV)
C1TypedTwin = _mk("C1TypedTwin", RefTypedTwin, DIV)
