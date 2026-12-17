"""R107 S2 items 05/06 (B01-04 D13 D14 B11-16 B18-19 TR-08/11/15; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): ONE SIM_PAYLOAD_V0 interpretation and planned-observation verification on FRESH and RESUMED/REOPENED runs, both feeds, including a real second process.
FOUND on R106 `2cf15923` (Manager, reproduced): `_resume_pipeline` re-admitted the plan steps without `_verify_admitted` (and the adopted prefix was not re-checked), so a changed P2 (111,3) / (991,2) at reopen reached the receivers (pair 227 before the recording stopped; solo saved 114 with a VERIFIED receipt before the read said INCONSISTENT). `sim_assembly.decoder` read the first two fields but `_stored_observations` scanned every `k=v` including the opaque TAG: `payload(111.,3.)`+`b'x=990.0;'` passed both checks, and a correct body with an opposite tag was falsely held.
R107: `sim_assembly.parse_payload` is the only reader (first field x, second y, opaque tag, plain finite decimals); `_verify_admitted` compares field AND bytes after every admission, for adopted prefixes and at resume; `_check_source_contract` runs at resume. Positive 113+993=1106 and the valid changed plan 1107.25 are preserved. LIMITS: a SIM contract is a fixture, not an appointed source; auxiliary P4 is not a plan step."""
import copy, os, pickle, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_assembly as A, sim_recording as REC
from .test_r95_mlfeed import anc
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LABELS = ("planned", "admitted0", "published0", "published1")
class Stop(Exception): pass
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def make(kind): return F.Feed.new_connected(F.STEPS) if kind == "fw" else MF.MlFeed.new_connected(F.STEPS)
def run(f, kind, **kw): return f.run(**kw) if kind == "fw" else f.run(ancestry=anc(), **kw)
def cut_at(kind, label):
    f = make(kind); box = {}
    def st(l):
        if l == label: box["img"] = copy.deepcopy(f.images()); box["w"] = REC.HistoricalWitness.capture("W-" + l, f.rec._astore, include_current=True); raise Stop()
    try: run(f, kind, stages=st)
    except Stop: pass
    return f, box
def reopen(kind, box, contract=True):
    src = REC.WitnessSource().pin(box["w"]); cls = F.Feed if kind == "fw" else MF.MlFeed
    g = cls.compose_connected(copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, expect_strict_loss=True)
    if contract: g.bind_source_contract(F.STEPS)
    return g
def resume(g, kind): return g.resume(g.w.auth.evidence()) if kind == "fw" else g.resume(g.w.auth.evidence(), ancestry=anc())
def with_payload(fn, fake):
    real = A.payload; A.payload = fake(real)
    try: return fn()
    finally: A.payload = real
ALTER = {"(111,3)": lambda real: (lambda x, y=3.0, tag="": real(111.0, 3.0, tag) if x == 990.0 else real(x, y, tag)), "(991,2)": lambda real: (lambda x, y=3.0, tag="": real(991.0, 2.0, tag) if x == 990.0 else real(x, y, tag))}
class Decoder(unittest.TestCase):
    def test_1_one_interpretation_first_two_fields_and_an_opaque_tag(self):
        self.assertEqual(A.parse_payload(A.payload(990.0, 3.0, "x=111.0;y=9;z")), (990.0, 3.0, "x=111.0;y=9;z")); self.assertEqual(A.decoder(A.payload(990.0, 3.0, "x=1"), None), {"x": 990.0, "y": 3.0})
    def test_2_malformed_numerics_and_shapes_are_typed_holds(self):
        for bad in (b"x=nan;y=3.0;", b"x=inf;y=3.0;", b"x=+990.0;y=3.0;", b"x=0990.0;y=3.0;", b"x=1_0;y=3.0;", b"x= 990.0;y=3.0;", b"x=0x10;y=3.0;", b"x=990.0;y=;", b"y=3.0;x=990.0;", b"x=990.0;y=3.0", b"x=990.0;", b"", "x=990.0;y=3.0;", "\xff".encode("latin-1") + b"=1;y=3.0;", b"x=1e999;y=3.0;"):
            self.assertEqual(code(A.parse_payload, bad), "SIM_PAYLOAD_V0_MALFORMED_HELD", bad)
    def test_3_fresh_tag_bypass_is_held_and_a_correct_body_with_an_opposite_tag_completes_both_feeds(self):
        for kind in ("fw", "ml"):
            f = make(kind); c = with_payload(lambda: code(run, f, kind), lambda real: (lambda x, y=3.0, tag="": real(111.0, 3.0, "x=990.0") if x == 990.0 else real(x, y, tag)))
            self.assertEqual(c, "SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_PLAN_HELD", kind); self.assertEqual(len(f.values), 1, "P2 produced no value, row, final or receipt")
            f = make(kind); c = with_payload(lambda: code(run, f, kind), lambda real: (lambda x, y=3.0, tag="": real(x, y, "x=111.0;y=1;") if x == 990.0 else real(x, y, tag)))
            self.assertIsNone(c, kind); self.assertEqual(f.values, [113.0, 993.0]); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
class Recovery(unittest.TestCase):
    # at 'published1' both rows are ALREADY published from the original data, so the patched source reaches only the later selected-member check (a different, still typed, hold before any receiver)
    def test_4_a_changed_p2_at_resume_is_held_before_any_receiver_at_every_cut_on_both_feeds_and_the_clean_resume_still_completes(self):
        for kind in ("fw", "ml"):
            for label in LABELS:
                f, box = cut_at(kind, label)
                for name, fake in ALTER.items():
                    g = reopen(kind, box); before = copy.deepcopy(g.images()); c = with_payload(lambda: code(resume, g, kind), fake)
                    self.assertEqual(c, "SIM_FEED_SELECTED_MEMBER_DIFFERS_FROM_THE_PLANNED_STEP_HELD" if label == "published1" else "SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_PLAN_HELD", (kind, label, name)); self.assertEqual(g.images().get("outcomes"), before.get("outcomes"), "no Gateway final was written")
                g = reopen(kind, box); self.assertIsNone(code(resume, g, kind), (kind, label)); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", (kind, label))      # restored: the original contract and authority resume cleanly
    def test_10_a_non_canonical_but_numerically_equal_published_body_is_held_on_both_feeds(self):
        """the stored bytes must be the canonical SIM_PAYLOAD_V0 body of the planned economics, not merely a body that parses to equal numbers"""
        for kind in ("fw", "ml"):
            f = make(kind); c = with_payload(lambda: code(run, f, kind), lambda real: (lambda x, y=3.0, tag="": b"x=990.00;y=3.00;" + tag.encode() if x == 990.0 else real(x, y, tag)))
            self.assertEqual(c, "SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_PLAN_HELD", kind); self.assertEqual(len(f.values), 1, "P2 produced no value")
    def test_5_without_a_bound_contract_the_plan_still_checks_the_stored_bytes_and_a_wrong_contract_is_refused_at_resume(self):
        f, box = cut_at("fw", "planned"); g = reopen("fw", box, contract=False); self.assertIsNone(code(resume, g, "fw"))
        g = reopen("fw", box, contract=False); g.bind_source_contract((("P1", 110.0, 3.0, 8, 20), ("P2", 991.0, 2.0, 10, 21))); self.assertEqual(code(resume, g, "fw"), "SIM_FEED_PLAN_DIFFERS_FROM_SOURCE_CONTRACT_HELD")
    def test_6_positive_1106_and_the_valid_changed_plan_1107_25_are_preserved(self):
        f = F.Feed.new_connected(); f.run(); self.assertEqual(f.values, [113.0, 993.0]); self.assertEqual(sum(f.values), 1106.0)
        new = (("P1", 110.25, 3.0, 8, 20), ("P2", 990.0, 4.0, 10, 21)); g = F.Feed.new_connected(new); g.bind_source_contract(new); g.run(); self.assertEqual(sum(g.values), 1107.25)
class Process(unittest.TestCase):
    def test_7_a_real_process_restart_holds_a_changed_p2_and_completes_the_original(self):
        d = tempfile.mkdtemp(); p = os.path.join(d, "cut.pkl")
        prod = "import copy,pickle,sys;sys.path.insert(0,%r);import tests.trk_stage_a.conftest\nfrom stage_a.candidate_s3a import sim_feed as F, sim_recording as REC\nclass Stop(Exception):pass\nf=F.Feed.new_connected();box={}\ndef st(l):\n    if l=='admitted0': box['img']=copy.deepcopy(f.images());box['w']=REC.HistoricalWitness.capture('W',f.rec._astore,include_current=True);raise Stop()\ntry: f.run(stages=st)\nexcept Stop: pass\npickle.dump(box,open(%r,'wb'))" % (ROOT, p)
        cons = "import copy,pickle,sys;sys.path.insert(0,%r);import tests.trk_stage_a.conftest\nfrom stage_a.errors import Refusal\nfrom stage_a.candidate_s3a import sim_feed as F, sim_assembly as A, sim_recording as REC\nbox=pickle.load(open(%r,'rb'));src=REC.WitnessSource().pin(box['w'])\nif sys.argv[1]=='alter':\n    real=A.payload;A.payload=lambda x,y=3.0,tag='': real(111.0,3.0,tag) if x==990.0 else real(x,y,tag)\ng=F.Feed.compose_connected(copy.deepcopy(box['img']),historical=box['w'],witness_source=src,expect_strict_loss=True);g.bind_source_contract(F.STEPS)\ntry: g.resume(g.w.auth.evidence());print('OK',g.read()['status'])\nexcept Refusal as e: print('REFUSED',e.code)" % (ROOT, p)
        env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG") if k in os.environ}; env["PYTHONPATH"] = ROOT
        r = subprocess.run([sys.executable, "-B", "-c", prod], cwd=ROOT, env=env, capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr[-400:])
        for mode, want in (("alter", "REFUSED SIM_FEED_ADMITTED_OBSERVATION_DIFFERS_FROM_PLAN_HELD"), ("clean", "OK COMPLETE_VERIFIED")):
            r = subprocess.run([sys.executable, "-B", "-c", cons, mode], cwd=ROOT, env=env, capture_output=True, text=True); self.assertEqual(r.stdout.strip(), want, r.stderr[-400:])
if __name__ == "__main__": unittest.main()
class Grammar(unittest.TestCase):
    def test_9_the_inline_feed_reader_and_the_published_payload_format_equal_the_one_interpretation(self):
        """edge neutrality (the committed R99-R103 call traces are unchanged) is bought with an inline reader in the Feed; this pins that it cannot become a second interpretation"""
        for x, y, t in ((990.0, 3.0, ""), (1e22, -0.0, "x=1;"), (113.5, 2.25, "tag;z"), (0.1, 0.2, "x=990.0;")):
            self.assertEqual(A.payload(x, y, t), ("x=%r;y=%r;%s" % (x, y, t)).encode()); self.assertEqual(A.parse_payload(A.payload(x, y, t)), (x, y, t)); m = A.PAYLOAD_RE.match(A.payload(x, y, t).decode("ascii")); self.assertEqual((float(m.group(1)), float(m.group(2)), m.group(3)), (x, y, t))
        for bad in (b"x=nan;y=3.0;", b"x=+1;y=2;", b"x=01;y=2;", b"y=1;x=2;", b"x=1;y=2", b"x=1e999;y=2;"): self.assertEqual(code(A.parse_payload, bad), "SIM_PAYLOAD_V0_MALFORMED_HELD", bad)
