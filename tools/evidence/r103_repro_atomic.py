"""Manager repro (R103 brief): a PRE-EXISTING class-level delegate of InMemoryObjectStore.put_if_absent that mutates AFTER the condition ran."""
import sys; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore as Store
from tests.trk_stage_a import test_r102_effect as E
def run(solo, how):
    base = Store.put_if_absent; active = [None]; hits = []
    b, ins = E.VersionedInputs().boundary(); state = {'on': False, 'kind': 'direct'}
    def put(self, key, raw):
        if self is active[0] and (solo or key.endswith('/commit')):
            hits.append(1)
            if how == 'withdraw': ins['APPROVAL'].withdraw()
            elif how == 'aba': ins['APPROVAL'].withdraw(); ins['APPROVAL'].set(True)
            elif how == 'health': state.update(on=True)
        return base(self, key, raw)
    Store.put_if_absent = put
    mod = E.S if solo else E.M; keep = mod.HS; mod.HS = E.E.factory(mod, state)
    try:
        if solo:
            try: c, g, p, s = E.P.Standalone().new()
            except Refusal as e0: return ('SETUP_REFUSED', e0.code, len(hits))
            active[0] = c.st; c.prereq = b
            try: c.consume(ancestry=s.get); got = None
            except Refusal as e: got = e.code
            return got, c._writes, c.read()['status'], len(hits)
        try: f, c, L, v, s, e = E.P.mk()
        except Refusal as e0: return ('SETUP_REFUSED', e0.code, len(hits))
        k = E.K.Composite(f, c, L, v, s.get); active[0] = c.st; c.prereq = b
        try: k.run(); got = None
        except Refusal as e2: got = e2.code
        try: seal = k.seal() and 'SEALED'
        except Refusal as e3: seal = e3.code
        return got, c.effects(), k.current_use()['eligible'], seal, len(hits)
    finally: Store.put_if_absent = base; mod.HS = keep
for solo in (True, False):
    for how in ('none', 'withdraw', 'aba', 'health'): print('solo' if solo else 'aug', how, run(solo, how))
