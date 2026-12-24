import sys; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from stage_a.errors import Refusal
from tests.trk_stage_a import test_r100_numeric as U
class Tamper(U.RSI):
    def push(self,row):
        try: return super().push(row)
        except Refusal as e:
            if e.code==U.NAN and self._rows: self._rows[-1]['num']=42.0
            raise
m,s=U.series_for_93()
with U.probe(Tamper): r=U.N.check(m,s)
print('check_with_tamper', r['status'], r.get('paths',{}).get('retry'), r.get('state'), r.get('state_why'), [c[1:] for c in r.get('retry_challenges',[])])
from tests.trk_stage_a import test_r93_incremental as I
from stage_a.composer.expression.manifest import Manifest
mm=I.mk(); print(type(mm).__name__)
