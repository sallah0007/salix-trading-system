"""R91 shared helpers (not a test module). SYNTHETIC; CODER_AUTHORED_EXECUTION."""
import copy
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M
from .test_r90_ml_composition import RB, PAIR, code
LEARNED = list(PAIR)
def feed(learned=True, steps=F.STEPS, **cfg):
    c = {"fw_ml": "ML_FW_AUGMENTED"}
    if learned: c["learned"] = list(LEARNED) if learned is True else list(learned)
    c.update(cfg); f = F.Feed.new(steps, c); f.run(); return f
def world(learned=True, **cfg):
    f = feed(learned, **cfg); return f, M.SimFwMlConsume(f)
def cold(f, anchors=True):
    g = F.Feed.compose(copy.deepcopy(f.images()), f.anchors if anchors else None); return g, M.SimFwMlConsume(g)
def snap(f): return copy.deepcopy(f.images())
def changed(a, b, ignore=()):
    return {r: sorted(set(a[r]) ^ set(b[r])) + sorted(k for k in a[r] if k in b[r] and a[r][k] != b[r][k]) for r in a if r not in ignore and a[r] != b[r]}
def port(c, learned=True): return c.learned_basis() if learned else (lambda: PAIR)
def go(c, **k):
    kw = dict(readback=RB(), accepted_upstream=c.learned_basis() if c.f.cfg["learned"] is not None else (lambda: PAIR)); kw.update(k); return c.consume(**kw)
