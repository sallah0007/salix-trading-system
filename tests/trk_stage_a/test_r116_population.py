"""R116 item 9 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R115 (`8459f76b`): a durable issued parent whose recorded outcome-bind population was edited (a foreign pair appended, the first pair duplicated, a wrong pair prepended before the correct one) COMPLETED_VERIFIED and consumed (the check was `hash in [entries of that key]`); a wrong delivered hash, outcome-bind hash or a swap of two sub ids passed the structural retrieval and held only AFTER the core had changed; and with ONLY `settle/declared-request` deleted a fresh Env with a changed horizon issued NEW parents and consumed. Now the stored parent of every side is validated against the independent facts (gateway outcomes, declared subs) and the declaration is required whenever any effect exists, BEFORE any effect."""
import copy, unittest
from stage_a.gateway import response_issue as RI
from . import test_r112_recovery as R
from .r112_settlement_fixture import digest
from .test_r107_source import code
CUTS = (('fw', 'legFW_done'), ('fw', 'legML_done'), ('ml', 'legML_done'))
DECL = "settle/declared-request"

def snap(g, env): return copy.deepcopy(g.images()), dict(env.store._d), copy.deepcopy(g.r.ledger.op_get(g.op)), list(env.mints), dict(env.time_witness._d)
def edit(env, parent, fn):
    key = "issue/package/" + parent; got = env.store.get(key); rec = RI._dec(got[0], parent); rec.pop("check"); fn(rec); rec["check"] = digest(rec); old = env.store._d[key]; env.store._d[key] = (RI._enc(rec),) + tuple(old[1:]) if isinstance(old, tuple) else RI._enc(rec)
def swap_sub(rec): s = rec["sub_ids"]; s[1][2], s[2][2] = s[2][2], s[1][2]
def zero_d(rec): rec["delivered"][0][2] = "00" * 32
def zero_o(rec): rec["outcome_bind"][0][1] = "00" * 32
POP = {"append_foreign": lambda r: r["outcome_bind"].append(["foreign", "11" * 32]), "duplicate_first": lambda r: r["outcome_bind"].append(list(r["outcome_bind"][0])), "prepend_wrong_pair": lambda r: r["outcome_bind"].insert(0, [r["outcome_bind"][0][0], "11" * 32])}
EXACT = {"delivered_hash": zero_d, "outcome_bind_hash": zero_o, "swap_sub_ids": swap_sub}
HOLDS = ("DURABLE_ISSUE_RECORD_CORRUPT", "CONSUMER_RESPONSE_OUTCOME_BIND_POPULATION_DIFFERS_HELD", "CONSUMER_RESPONSE_DELIVERED_HASH_CHANGED", "CONSUMER_RESPONSE_OUTCOME_IDENTITY_CHANGED_SINCE_ISSUE", "RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED", "CONSUMER_RESPONSE_OUTCOME_CHANGED_SINCE_ISSUE")

class Population(unittest.TestCase):
    def _case(self, k, lab, fn):
        with R.legacy_off():
            env = R.Env(k)
            with env.active():
                f, sp, box = R.cut(k, env, lab); ps = [x[len("issue/package/"):] for x in env.store._d if x.startswith("issue/package/")]; self.assertTrue(ps, (k, lab, "a durable parent exists at this cut"))
                for p in ps: edit(env, p, fn)
                g = R.reopen(k, env, box, env.sp()); s0 = snap(g, env); c = code(R.resume, g, k); s1 = snap(g, env)
                return c, g.read()["status"], all(a == b for a, b in zip(s0, s1)), (k, lab)
    def test_1_the_unmutated_control_completes_at_every_cut(self):
        for k, lab in CUTS: self.assertEqual(self._case(k, lab, lambda r: None)[:2], (None, "COMPLETE_VERIFIED"), (k, lab))
    def test_2_an_edited_outcome_bind_population_holds_before_any_effect_at_every_cut(self):
        for k, lab in CUTS:
            for name, fn in POP.items():
                c, st, same, tag = self._case(k, lab, fn); self.assertIn(c, HOLDS, (tag, name, c)); self.assertNotEqual(st, "COMPLETE_VERIFIED", (tag, name)); self.assertTrue(same, (tag, name, "images, store, ledger, mints and witness all unchanged"))
    def test_3_swapped_sub_ids_hold_before_any_effect_at_every_cut(self):
        for k, lab in CUTS:
            c, st, same, tag = self._case(k, lab, swap_sub); self.assertEqual(c, "SIM_SETTLED_PARENT_STORED_MEMBERSHIP_DIFFERS_FROM_THE_DECLARED_HELD", tag); self.assertTrue(same, (tag, "the hold comes BEFORE the core / ledger / store change"))
    def test_3b_a_wrong_delivered_or_outcome_hash_is_held_BEFORE_any_effect_R117(self):
        """KNOWN LIMIT (not closed): the child outcomes of a stored parent are not readable until the feed re-admits its children (an effect on the core), so a wrong delivered / outcome-bind VALUE cannot yet be compared pre-effect; it is held, never completed. Pre-effect value comparison needs an effect-free child re-resolution (named in the R116 return)."""
        for k, lab in CUTS:
            for name, fn in (("delivered_hash", zero_d), ("outcome_bind_hash", zero_o)):
                c, st, same, tag = self._case(k, lab, fn); self.assertEqual(c, "SIM_SETTLED_PARENT_COLD_FINAL_DIFFERS_FROM_THE_RECORD_HELD", (tag, name, c)); self.assertNotEqual(st, "COMPLETE_VERIFIED", (tag, name)); self.assertTrue(same, (tag, name, "R117: the hold is PRE-effect: images, store, ledger, mints and witness unchanged (R116 omitted this assertion)"))

class Declaration(unittest.TestCase):
    def test_4_only_the_declaration_deleted_after_effects_holds_and_is_never_recreated_under_a_changed_registry(self):
        for k, lab in (('fw', 'published1'), ('ml', 'published1'), ('fw', 'legFW_done'), ('fw', 'legML_done'), ('ml', 'legML_done')):
            for kw in (dict(), dict(horizon='h2'), dict(interval=(0, 64))):
                with R.legacy_off():
                    A = R.Env(k)
                    with A.active(): f, sp, box = R.cut(k, A, lab)
                    B = R.Env(k, **kw); B.store._d.update(copy.deepcopy(A.store._d)); B.time_backend = A.time_backend; B.time_witness = A.time_witness; B.store._d.pop(DECL, None)
                    with B.active():
                        g = R.reopen(k, B, box, B.sp()); s0 = snap(g, B); c = code(R.resume, g, k); s1 = snap(g, B)
                        self.assertEqual(c, "SIM_SETTLED_PARENT_DECLARED_RECORD_MISSING_AFTER_EFFECTS_HELD", (k, lab, kw)); self.assertEqual(s0, s1, (k, lab, kw, "nothing written, the record NOT recreated")); self.assertNotIn(DECL, B.store._d, (k, lab, kw))
    def test_5_a_fresh_run_with_no_effect_still_records_the_declaration_once(self):
        with R.legacy_off():
            A = R.Env('fw')
            with A.active(): f, sp, box = R.cut('fw', A, None)
            self.assertIn(DECL, A.store._d)
if __name__ == "__main__": unittest.main()
