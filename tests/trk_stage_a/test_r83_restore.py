"""R83 item 1/6 (SIM; CODER_AUTHORED_EXECUTION): the supplied-witness checkpoint/restore boundary `stage_a/candidate_s3a/sim_restore.py` over the R82 world's THREE durable stores (rows/publication/claims/feature journals, outcomes, Core journal). Reproduces the Manager's mixed-restore break on the UNGUARDED `r82_reopen.reopen` (historical, labelled) and shows the guarded path refusing before anything is opened or exposed."""
import copy, dataclasses as dc, hashlib, json
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_restore as R
from . import r81_world as W, r82_reopen as RO, test_r82_full_reopen as F
from .test_r82_sealed_binding import mk
NAMES = ("rows", "outcomes", "core")

def plain(img): return {n: {k: v[0] for k, v in d.items()} for n, d in zip(NAMES, img)}
def raw(imgs): return tuple({k: (v, 1) for k, v in imgs[n].items()} for n in NAMES)
def dig(d): return hashlib.sha256(json.dumps(sorted((k, v.hex()) for k, v in d.items())).encode()).hexdigest()
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
def readers(w): return {"rows": R.inmemory_reader(w.a.rig.store), "outcomes": R.inmemory_reader(w.a.raws["B"]), "core": R.inmemory_reader(w.c._j._s)}
def bits(o): return o["fw"].entry.published_projection_bits.hex(), o["ml"].bindings[0].entry.published_projection_bits.hex()

class Restore(F.Full):
    def world(self):
        w = self.build(); self.w1 = R.capture({n: (lambda d=d: {k: v[0] for k, v in d.items()}) for n, d in zip(NAMES, self.img_pub)}, witness_id="w-pub", namespace="NS1", scope=("XAUUSD",))
        self.w2 = R.capture({n: (lambda d=d: {k: v[0] for k, v in d.items()}) for n, d in zip(NAMES, self.img_out)}, witness_id="w-out", namespace="NS1", scope=("XAUUSD",), prior=self.w1, prior_bytes=plain(self.img_pub)); self.good = plain(self.img_out); return w
    def test_1_the_manager_mixed_restore_replays_993_unguarded_and_is_refused_before_anything_opens_when_guarded(self):
        w = self.world(); alt = mk(990., 3.); alt.consume("B", "a", 0); im = list(copy.deepcopy(self.img_out)); im[1] = RO.images(alt)[1]
        n = RO.reopen(w, im, type(self)); old = n.consume("B", "a", 0, pending=False); new = n.consume("B", "new", 0)
        self.assertEqual((bits(old), bits(new)), ((("408f080000000000",) * 2), (("405c400000000000",) * 2)))                  # REPRODUCED (unguarded, historical route): replay 993 beside fresh 113
        mixed = plain(im); opened = []
        self.assertEqual(code(lambda: (R.restore(mixed, self.w2, trusted_hash=self.w2.witness_hash, latest_hash=self.w2.witness_hash, expect_namespace="NS1"), opened.append(1))), "CAND_RESTORE_CONTENT_DIFFERS_HELD")
        self.assertEqual(opened, [])                                                                                           # nothing exposed
        self.assertEqual(code(R.restore, mixed, self.w1, trusted_hash=self.w1.witness_hash, latest_hash=self.w2.witness_hash, expect_namespace="NS1"), "CAND_RESTORE_CONTENT_DIFFERS_HELD")     # an older witness does not rescue the mix either
        for i, name in ((0, "rows"), (2, "core")):                                                                              # swapping only [0] or [2] is refused too (guarded)
            m2 = list(copy.deepcopy(self.img_out)); m2[i] = RO.images(alt)[i]
            self.assertEqual(code(R.restore, plain(m2), self.w2, trusted_hash=self.w2.witness_hash, latest_hash=self.w2.witness_hash, expect_namespace="NS1"), "CAND_RESTORE_CONTENT_DIFFERS_HELD", name)
    def test_2_equal_output_different_source_is_refused_because_content_not_value_is_compared(self):
        w = self.world(); c = mk(100., 13.); c.consume("B", "a", 0); self.assertEqual(c.values, [113.0]); im = list(copy.deepcopy(self.img_out)); im[1] = RO.images(c)[1]; self.assertEqual(len(im[1]), len(self.img_out[1]))      # same size, same output value 113
        self.assertEqual(code(R.restore, plain(im), self.w2, trusted_hash=self.w2.witness_hash, latest_hash=self.w2.witness_hash, expect_namespace="NS1"), "CAND_RESTORE_CONTENT_DIFFERS_HELD")
    def test_3_the_exact_current_image_restores_as_replay_and_originals_are_untouched(self):
        w = self.world(); orig = [dig({k: v[0] for k, v in d.items()}) for d in RO.images(w)]; ref = bits(w.out)
        cut = R.restore(self.good, self.w2, trusted_hash=self.w2.witness_hash, latest_hash=self.w2.witness_hash, expect_namespace="NS1"); self.assertEqual((cut.mode, cut.may_replay, cut.may_fresh, cut.current), (R.REPLAY, True, True, True))
        R.require_replay(cut); R.require_fresh(cut); n = RO.reopen(w, raw(cut.detached()), type(self))
        self.assertEqual(bits(n.consume("B", "a", 0, pending=False)), ref); self.assertEqual(bits(n.consume("B", "z", 0)), (("405c400000000000",) * 2))          # saved replay + new decision (oracle bits)
        snap = copy.deepcopy(self.good)
        with self.assertRaises(AttributeError): cut.images["outcomes"].clear()                                                                                           # the verified view is immutable (R84)
        mine = cut.detached(); mine["outcomes"].clear(); self.assertEqual(self.good, snap); self.assertIs(R.require_replay(cut), cut)          # a detached copy is the opener's own; the cut and the supplied image are unaffected
        self.assertEqual([dig({k: v[0] for k, v in d.items()}) for d in RO.images(w)], orig)      # detached copies: the originals are never the restored objects
    def test_4_stale_prefix_consistent_earlier_image_is_archival_only_and_cannot_prove_currentness(self):
        w = self.world(); pre = plain(self.img_pub); h1, h2 = self.w1.witness_hash, self.w2.witness_hash
        cut = R.restore(pre, self.w1, trusted_hash=h1, latest_hash=h2, expect_namespace="NS1"); self.assertEqual((cut.mode, cut.current, cut.may_replay, cut.may_fresh), (R.ARCHIVAL, False, False, False))
        self.assertEqual(code(R.require_replay, cut), "CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD"); self.assertEqual(code(R.require_fresh, cut), "CAND_RESTORE_ARCHIVAL_CUT_NOT_PERMITTED_FOR_FRESH_USE_HELD")
        self.assertEqual(R.restore(pre, self.w1, trusted_hash=h1, expect_namespace="NS1").mode, R.ARCHIVAL)                      # no independent latest-witness evidence: never current, even though the image is internally consistent
        self.assertEqual(code(R.restore, pre, self.w2, trusted_hash=h2, latest_hash=h2, expect_namespace="NS1"), "CAND_RESTORE_CONTENT_DIFFERS_HELD")          # presented as the latest cut it differs (journal heads were rewritten and records are missing)
        self.assertEqual(cut.images["outcomes"], {})                                                                            # the archival copy carries what was saved at that cut: no decisions
        full = R.restore(self.good, self.w2, trusted_hash=h2, latest_hash=h1, expect_namespace="NS1"); self.assertEqual(full.mode, R.ARCHIVAL)          # a NEWER image against a superseded "latest" is not current either
    def test_5_missing_tampered_and_foreign_witnesses_are_typed_holds(self):
        w = self.world(); h = self.w2.witness_hash; args = dict(latest_hash=h, expect_namespace="NS1")
        self.assertEqual(code(R.restore, self.good, None, trusted_hash=h, **args), "CAND_RESTORE_WITNESS_MISSING_HELD")
        self.assertEqual(code(R.restore, self.good, dc.replace(self.w2, views=("x",)), trusted_hash=h, **args), "CAND_RESTORE_WITNESS_NOT_TRUSTED_HELD")          # a witness edited after the trusted hash was retained
        self.assertEqual(code(R.restore, self.good, self.w2, trusted_hash=None, **args), "CAND_RESTORE_WITNESS_NOT_TRUSTED_HELD")
        self.assertEqual(code(R.restore, self.good, self.w2, trusted_hash=h, latest_hash=h, expect_namespace="OTHER"), "CAND_RESTORE_FOREIGN_WITNESS_HELD")
        fo = R.capture({n: (lambda d=d: {k: v[0] for k, v in d.items()}) for n, d in zip(NAMES, self.img_out)}, witness_id="f", namespace="OTHER")
        self.assertEqual(code(R.restore, self.good, fo, trusted_hash=fo.witness_hash, latest_hash=fo.witness_hash, expect_namespace="NS1"), "CAND_RESTORE_FOREIGN_WITNESS_HELD")
        self.assertEqual(code(R.restore, {k: v for k, v in self.good.items() if k != "core"}, self.w2, trusted_hash=h, **args), "CAND_RESTORE_STORE_SET_DIFFERS_HELD")
    def test_6_competing_writes_extra_changed_and_removed_records_are_typed(self):
        w = self.world(); h = self.w2.witness_hash; a = dict(trusted_hash=h, latest_hash=h, expect_namespace="NS1")
        ahead = copy.deepcopy(self.good); ahead["outcomes"]["final-resolution/id/zzz"] = b"{}"; self.assertEqual(code(R.restore, ahead, self.w2, **a), "CAND_RESTORE_IMAGE_AHEAD_OF_WITNESS_HELD")
        ch = copy.deepcopy(self.good); k = sorted(ch["core"])[3]; ch["core"][k] = ch["core"][k][:-2] + b"zz"; self.assertEqual(code(R.restore, ch, self.w2, **a), "CAND_RESTORE_CONTENT_DIFFERS_HELD")
        rm = copy.deepcopy(self.good); del rm["rows"][sorted(rm["rows"])[0]]; self.assertEqual(code(R.restore, rm, self.w2, **a), "CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD")
        both = copy.deepcopy(self.good); del both["rows"][sorted(both["rows"])[0]]; both["rows"]["extra"] = b"x"; self.assertEqual(code(R.restore, both, self.w2, **a), "CAND_RESTORE_CONTENT_DIFFERS_HELD")
        same_size = copy.deepcopy(self.good); k = sorted(same_size["outcomes"])[0]; v = same_size["outcomes"][k]; same_size["outcomes"][k] = v[:-1] + bytes([v[-1] ^ 1]); self.assertEqual(len(same_size["outcomes"][k]), len(v)); self.assertEqual(code(R.restore, same_size, self.w2, **a), "CAND_RESTORE_CONTENT_DIFFERS_HELD")
    def test_7_capture_mutation_interruption_and_continuity(self):
        w = self.world(); st = {n: dict(d) for n, d in self.good.items()}; rd = {n: (lambda n=n: dict(st[n])) for n in st}
        self.assertEqual(code(R.capture, rd, witness_id="m", namespace="NS1", between=lambda: st["outcomes"].__setitem__("late", b"x")), "CAND_RESTORE_CAPTURE_MUTATED_HELD")          # a store moved between the two passes
        st.pop("outcomes", None); st["outcomes"] = dict(self.good["outcomes"]); rd["outcomes"] = lambda: (_ for _ in ()).throw(OSError("read cut"))
        self.assertEqual(code(R.capture, rd, witness_id="m", namespace="NS1"), "CAND_RESTORE_CAPTURE_INTERRUPTED_HELD")
        ok = {n: (lambda n=n: dict(self.good[n])) for n in self.good}; self.assertEqual(R.capture(ok, witness_id="n", namespace="NS1", prior=self.w2, prior_bytes=self.good).cut_seq, 3)          # a legitimate unchanged cut extends its prior
        rew = copy.deepcopy(self.good); k = sorted(k for k in rew["outcomes"] if "/id/" in k)[0]; rew["outcomes"][k] = rew["outcomes"][k][:-2] + b"zz"
        self.assertEqual(code(R.capture, {n: (lambda n=n: dict(rew[n])) for n in rew}, witness_id="r", namespace="NS1", prior=self.w2), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")          # a finalized window may not be rewritten
        gone = copy.deepcopy(self.good); del gone["outcomes"][k]; self.assertEqual(code(R.capture, {n: (lambda n=n: dict(gone[n])) for n in gone}, witness_id="g", namespace="NS1", prior=self.w2), "CAND_RESTORE_CONTINUITY_BROKEN_HELD")
        self.assertEqual(code(R.capture, ok, witness_id="x", namespace="OTHER", prior=self.w2), "CAND_RESTORE_FOREIGN_WITNESS_HELD")
        self.assertEqual(code(R.capture, ok, witness_id="", namespace="NS1"), "CAND_RESTORE_WITNESS_FIELDS_MALFORMED_HELD")
    def test_8_fresh_bootstrap_is_explicit_and_established_history_is_never_a_fresh_start(self):
        w = self.world(); empty = {n: {} for n in NAMES}; pf = R.EmptyNamespaceProof("NS1", NAMES, "EP-1"); bs = dict(bootstrap=True, roles=NAMES, empty_proof=pf, expect_namespace="NS1")
        cut = R.restore(empty, **bs); self.assertEqual((cut.mode, cut.may_fresh, cut.may_replay), (R.FRESH, True, False)); R.require_fresh(cut); self.assertEqual(code(R.require_replay, cut), "CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD")
        self.assertEqual(code(R.restore, self.good, **bs), "CAND_RESTORE_BOOTSTRAP_ON_ESTABLISHED_HISTORY_HELD"); self.assertEqual(code(R.restore, empty, self.w2, **bs), "CAND_RESTORE_BOOTSTRAP_WITH_WITNESS_HELD")
        self.assertEqual(code(R.restore, empty, None, trusted_hash="x", expect_namespace="NS1"), "CAND_RESTORE_WITNESS_MISSING_HELD")          # an empty image without bootstrap and without a witness is not a start
    def test_9_a_lost_core_head_is_held_before_any_open_while_the_unguarded_reopen_replays_113_and_acquire_epoch_recreates_an_empty_head(self):
        w = self.world(); h = self.w2.witness_hash; lost = copy.deepcopy(self.good); hk = [k for k in lost["core"] if "/head/" in k]; self.assertEqual(len(hk), 1); del lost["core"][hk[0]]
        self.assertEqual(code(R.restore, lost, self.w2, trusted_hash=h, latest_hash=h, expect_namespace="NS1"), "CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD")
        n = RO.reopen(w, raw(lost), type(self)); self.assertEqual(bits(n.consume("B", "a", 0, pending=False)), bits(w.out)); fw = n.consume("B", "y", 0); self.assertEqual(getattr(fw["fw"], "code", None), "NON_DELIVERY")          # UNGUARDED (historical): replays the saved 113, refuses new FW
        self.assertIn(hk[0], n.c._j._s._i._d)                                                                                     # acquire_epoch on the reopened copy RECREATED an (empty) head: loss would be invisible after the open

for _n in ("test_1_one_row_three_routes_on_the_original_world_with_exact_outcome_identities_and_ancestry", "test_2_full_reopen_from_copied_stores_saved_decisions_replay_identically_and_new_decisions_are_the_same_row_but_new_identities", "test_3_cuts_at_commits_rows_published_and_outcomes_each_reopen_to_exactly_what_was_committed", "test_4_missing_and_corrupt_headers_and_bodies_are_detected_or_reported_exactly_and_an_old_prefix_needs_an_independent_witness"): setattr(Restore, _n, None)
