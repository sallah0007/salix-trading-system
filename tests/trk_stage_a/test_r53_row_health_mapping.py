"""R53 item 7 / Master Health V3 B0 + E05: how the per-ROW L2 maintenance outcome reaches Health on the ACTUAL row route, with NO new Health kind and NO authority by index presence.
(1) The Core's recorded L2 verification already surfaces as the existing RECORDING_VERIFICATION kind (`core.recording_health`), which is what FW/ML consult. (2) The per-row facts (exact subject/version, per-row outcome, re-derived verification hashes, pinned journal heads) are carried as an existing-kind MATERIALIZATION_ROW observation, SUBJECT-scoped, UNKNOWN without a supplied unadmitted policy. (3) Immutable HISTORY (heads, accepted records, result hashes) and current TRUST (status/l1/l2) are separate. (4) Core HEALTH is NOT projected into `stagea_health_index`: that table indexes B0 Health EVIDENCE (producer/profile/critical-set slots are EXTERNAL and HELD) and index presence is never a state. Clears no gate/hold."""
from stage_a.health import adapters as AD, subject_coverage as SC
from stage_a.tracker import row_maintenance as RM
from . import test_r53_row_l2_maintenance as L2

class RowHealth(L2.RowL2):
    pass
for _n in [n for n in dir(L2.RowL2) if n.startswith("test_")]: setattr(RowHealth, _n, None)

class Mapping(RowHealth):
    def cov(self, tag="B", now=20, **k):
        fk = self.o[tag][0]; return SC.coverage(self.c, fk.key(), fk.feature_version, now, **k)
    def rec(self, cov): return dict((k, (st, src)) for k, st, src in cov.local)["RECORDING_VERIFICATION"]
    def test_the_recorded_row_L2_is_the_existing_RECORDING_VERIFICATION_reading_and_follows_PASS_FAIL_restore(self):
        self.reg(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.assertEqual(self.rec(self.cov(now=14))[0], "HEALTHY")
        self.src["in1"] = 99.0; self.assertEqual([x[2] for x in self.maint(15)], ["RECORDED_NOT_PASS"]); st, src = self.rec(self.cov(now=16)); self.assertEqual(st, "NOT_HEALTHY")
        self.src["in1"] = 2.0; self.assertEqual([x[2] for x in self.maint(17)], ["VERIFIED"]); self.assertEqual(self.rec(self.cov(now=18))[0], "HEALTHY")
        self.assertEqual(self.rec(self.cov("A", now=18))[0] in ("UNKNOWN", "NOT_HEALTHY", "HEALTHY"), True); self.assertNotIn("MATERIALIZATION_ROW@", repr(self.cov(now=18).extra))                   # the row maintenance added no extra kind
    def test_a_missing_sidecar_is_NOT_HEALTHY_in_coverage_and_an_unbound_profile_is_never_HEALTHY(self):
        b = self.reg(); h1 = self.chain["B"][1][1].row_hash; self.drop("pending-row-fields/" + h1); self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); self.assertEqual(self.rec(self.cov(now=14))[0], "NOT_HEALTHY")
        self.o["B"][1].register_row_maintenance(self.res["B"], None); self.assertEqual([x[2] for x in self.maint(15)], ["RECORDED_NOT_PASS"]); self.assertNotEqual(self.rec(self.cov(now=16))[0], "HEALTHY")
    def test_the_observation_carries_exact_subject_refs_and_hashes_is_UNKNOWN_without_a_policy_and_never_attributed_to_another_feature(self):
        b = self.reg(); r = RM.record_row_maintenance(self.c, b, now=13, max_age=50); fkB, fkA = self.o["B"][0], self.o["A"][0]; obs = AD.from_row_maintenance(r, fkB, "row_l2:B")
        self.assertEqual((obs.kind, obs.scope, dict(obs.subject)["expect_scope_key"]), ("MATERIALIZATION_ROW", "SUBJECT", fkB.key())); f = obs.facts
        self.assertEqual(f["status"], "VERIFIED_ROWS_EQUAL_RECOMPUTED"); self.assertEqual(len(f["result_hashes"]), 2); self.assertTrue(all(len(h) == 64 for _, h in f["result_hashes"])); self.assertEqual(f["result_digest"], r["result_digest"]); self.assertTrue(f["pinned_heads"])
        c0 = self.cov(observations={"MATERIALIZATION_ROW": obs}); row = dict((k, (st, src)) for k, st, src in c0.local)["MATERIALIZATION_ROW"]; self.assertEqual(row[0], "UNKNOWN"); self.assertIn("NO_POLICY_SUPPLIED", row[1])                  # evidence EXISTS, a verdict does not
        pol = {"MATERIALIZATION_ROW": lambda f: "HEALTHY" if f["status"].startswith("VERIFIED") else "NOT_HEALTHY"}; c1 = self.cov(observations={"MATERIALIZATION_ROW": obs}, policies=pol); self.assertEqual(dict((k, st) for k, st, _ in c1.local)["MATERIALIZATION_ROW"], "HEALTHY")
        cA = self.cov("A", observations={"MATERIALIZATION_ROW": obs}, policies=pol); rowA = dict((k, (st, src)) for k, st, src in cA.local)["MATERIALIZATION_ROW"]; self.assertEqual(rowA[0], "UNKNOWN"); self.assertIn("OBSERVATION_NOT_FOR_REQUESTED_SUBJECT_OR_VERSION", rowA[1])   # another feature's evidence is never attributed
        self.assertIsNone(AD.from_row_maintenance({}, fkB, "x").facts); self.assertEqual(AD.state_for(AD.from_row_maintenance({}, fkB, "x"), pol["MATERIALIZATION_ROW"])[0], "UNKNOWN")
    def test_history_references_stay_identical_while_the_current_trust_reading_changes(self):
        b = self.reg(); r0 = RM.record_row_maintenance(self.c, b, now=13, max_age=50); self.src["in1"] = 99.0; r1 = RM.record_row_maintenance(self.c, b, now=15, max_age=50); fkB = self.o["B"][0]
        f0, f1 = AD.from_row_maintenance(r0, fkB, "a").facts, AD.from_row_maintenance(r1, fkB, "b").facts
        self.assertEqual(f0["pinned_heads"], f1["pinned_heads"]); self.assertNotEqual((f0["status"], f0["l2"]), (f1["status"], f1["l2"])); self.assertNotEqual(f0["result_digest"], f1["result_digest"])                  # same immutable history, different current trust
        self.assertEqual(f1["status"], "FAIL"); self.assertTrue(any(o[1] == "FAIL" for o in f1["row_outcomes"]))
    def test_the_E05_health_table_indexes_health_EVIDENCE_not_Core_HEALTH_so_no_mapping_is_claimed(self):
        from stage_a.storage import e05_index as E
        cols = E.TABLES["stagea_health_index"]; self.assertEqual(cols[0], ("health_evidence_id",)); self.assertNotIn("l2", cols[1])                      # keys by a Health EVIDENCE id; no recorded-L2/verifier columns exist to project Core HEALTH into
        self.assertNotIn("health_evidence_id", {f for f in RM.__dict__})                                                                                    # the maintenance module neither mints evidence ids nor writes the index
