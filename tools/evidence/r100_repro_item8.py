import sys; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tests.trk_stage_a import test_r99_c1_model as C
# Item 8 is a MODEL (test-resident). Every case runs under the R99 token (`token4`, rig `Rig4`) and, where the tree has it, the R100 token (`token5`, rig `Rig5` in test_r100_c1_model). On clean R99 only the first label exists.
try:
    from tests.trk_stage_a import test_r100_c1_model as N
    RIGS = (("R99 token4", C.Rig4), ("R100 token5", N.Rig5))
except ImportError:
    RIGS = (("R99 token4", C.Rig4),)
def run_all():
    global RIG
    for label, RIG in RIGS:
        print('--', label)
        def run(n, f):
            try: print(n, '->', f())
            except BaseException as e: print(n, 'RAISED', type(e).__name__, str(e)[:100])
        def a():
            r = RIG(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',)); first = r.use()
            r2 = RIG(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',))
            def hook(): r2.view.mandatory = frozenset({'ROWS','SEGMENTS'})      # (R100: the first draft of this script mutated the first rig, not r2, so 8a did not exercise the seam)
            i = r2.use(hooks={'before_promote': hook}); n = r2.use(); return first, i, n
        run('8a mandatory widened at before_promote (initial, same-call, next)', a)
        def b():
            r = RIG(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',))
            def hook(): r.view.mandatory = frozenset({'ROWS','SEGMENTS'})
            return r.use(hooks={'after_base': hook})
        run('8b mandatory widened at after_base', b)
        def c():
            r = RIG(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',))
            def hook(): r.v._issued.clear()
            return r.use(hooks={'before_promote': hook})
        run('8c verifier withdrawn at before_promote', c)
        def d():
            r = RIG(covers=(), kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',)); C.raw4(r, kinds=('ROWS','SEGMENTS'))
            def hook(): r.reg.exemptions['K']['expires'] = 0
            return r.use(hooks={'before_promote': hook})
        run('8d exemption row changed at before_promote', d)
        def e():
            r = RIG(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',))
            def hook(): r.reg.rows['K']['app'] = ('ROWS',)
            return r.use(hooks={'before_promote': hook})
        run('8e applicable set changed at before_promote', e)
        def f():
            r = RIG(kinds=('ROWS','SEGMENTS'), applicable=('SEGMENTS',)); o = [r.use()]
            def hook(): r.view.mandatory = frozenset({'ROWS','SEGMENTS'})
            o.append(r.use(hooks={'before_promote': hook})); o.append(r.use()); return o
        run('8f brief sequence (same r: initial, hooked, next)', f)

run_all()
