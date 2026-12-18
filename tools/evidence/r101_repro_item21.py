import sys, copy; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_composition as M, sim_ml_standalone as S
from tests.trk_stage_a import test_r100_publication as P
ORIG = {"M": M.HS, "S": S.HS}
def mkfactory(mod, st, saved):
    original = ORIG["M" if mod is M else "S"]
    def factory(consumers, deps, supply, unread):
        own = next(iter(deps)); other = bytes([255]) * 16
        saved.append((consumers, deps, supply, unread))
        if st["kind"] == "indirect": deps = {own: (other,), other: ()}
        elif st["kind"] == "unrelated": deps = {own: (), other: ()}
        def sup():
            if not st["on"]: return ()
            if st["kind"] == "unreadable": raise LookupError("health unreadable")
            if st["kind"] in ("indirect", "unrelated"): return (other,)
            return list(deps)
        return original(consumers, deps, sup, unread)
    return factory
def aug(kind, when):
    st = {"on": False, "kind": kind}; saved = []; M.HS = mkfactory(M, st, saved)
    try:
        f, c, L, v, s, e = P.mk(); out = {}
        if when == "before_consume": st["on"] = True
        elif when in ("before_adopt", "after_consume", "after_consume_raise"):
            def h():
                st["on"] = True
                if when == "after_consume_raise": raise RuntimeError("cut")
            M.HOOKS[when.replace("_raise", "")] = h
        try: e.run(); out["run"] = "OK"
        except Refusal as x: out["run"] = x.code[:60]
        except RuntimeError as x: out["run"] = "RuntimeError"
        M.HOOKS.clear()
        if when == "after_consume_raise":
            try: e.run(); out["retry"] = "OK"
            except Refusal as x: out["retry"] = x.code[:60]
        return (when, kind, out, c.effects(), e.report()["current"]["eligible"])
    finally: M.HS = ORIG["M"]; M.HOOKS.clear()
def solo(kind, when):
    st = {"on": False, "kind": kind}; saved = []; S.HS = mkfactory(S, st, saved)
    try:
        c, g, p, s = P.Standalone().new(); out = {}
        if when == "before_consume": st["on"] = True
        else:
            def h(): st["on"] = True
            S.HOOKS["before_write"] = h
        try: z = c.consume(ancestry=s.get); out["run"] = "OK"
        except Refusal as x: out["run"] = x.code[:60]
        S.HOOKS.clear()
        return (when, kind, out, c._writes, c.read()["status"])
    finally: S.HS = ORIG["S"]; S.HOOKS.clear()
for kind in ("direct", "unreadable", "indirect", "unrelated"):
    for when in ("before_consume", "before_adopt", "after_consume", "after_consume_raise"):
        try: print("AUG", aug(kind, when))
        except Exception as ex: print("AUG", when, kind, "RAISED", type(ex).__name__, str(ex)[:80])
    for when in ("before_consume", "before_write"):
        try: print("SOLO", solo(kind, when))
        except Exception as ex: print("SOLO", when, kind, "RAISED", type(ex).__name__, str(ex)[:80])
