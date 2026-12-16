import sys, copy, json; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K
from tests.trk_stage_a import test_r100_journal as J, r91_world as R
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code[:70]
for how in ("clear_evidence", "pin_digest", "forged_successor"):
    k, a, s = J.done(); k.pin = copy.copy(a)
    if how == "clear_evidence": k.evidence._d.clear()
    elif how == "pin_digest": k.pin.digest = '0' * 64
    else: J.forge_valid_successor(k)
    cu = k.current_use(); print(how, "current_use eligible:", cu["eligible"], "| run:", code(k.run))
# cold reopen with original pin + inspect journal for seq 33
k, a, s = J.done(); g, c = R.cold(k.f)
core = g.stores()['core']._d; print([x for x in core if 'SIMULATION/head' in x or 'SIMULATION/journal/rv' in x][:3], len([x for x in core if 'journal/rv' in x]))
