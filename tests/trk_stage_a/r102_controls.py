"""R102 test helper (dated 2026-12-16). R102 adds two guards in FRONT of the older ones: the native-source requirement (`AN.require_exclusion` / `AN.native_source`) and the compare-at-insertion condition layer (`sim_prerequisites.conditioned`). A few R99/R100/R101 REMOVAL CONTROLS and fence-layer tests demonstrate an OLDER defect or layer by removing or bypassing one older guard; with the two newer guards present the same input is held earlier, so those tests now run under `legacy_layers`, which disables ONLY the two R102 guards (restored in `finally`). The R102 guards are asserted on their own in test_r102_publication / test_r102_effect; no expectation of an older test was relaxed."""
import contextlib, functools
from stage_a.candidate_s3a import sim_ancestry as AN, sim_prerequisites as PQ
@contextlib.contextmanager
def legacy_layers():
    k1, k2 = AN.require_exclusion, PQ.conditioned
    AN.require_exclusion = lambda ancestry, strict: None
    PQ.conditioned = lambda store, cond, lock=None: contextlib.nullcontext({"ran": True})
    try: yield
    finally: AN.require_exclusion, PQ.conditioned = k1, k2
def legacy(fn):
    @functools.wraps(fn)
    def w(*a, **k):
        with legacy_layers(): return fn(*a, **k)
    return w
