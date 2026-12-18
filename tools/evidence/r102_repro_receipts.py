import sys, json, copy, datetime; sys.path.insert(0,'.')
import tests.trk_stage_a.conftest
from tools import r57_row_receipts as RR
def v(rc,x,c): return RR.verify(rc,x,c,git=False)
r101=json.load(open('tools/r57_row_receipts_13dec.json'))
x,c='tools/evidence/r57_row_receipts_13dec.junit.xml','tools/evidence/r57_row_receipts_13dec.collect.txt'
a=copy.deepcopy(r101); a.pop('junit_schema',None); print('delete junit_schema ->',v(a,x,c)[:2])
h='tools/evidence/r99_row_receipt_historical'; r99=json.load(open(h+'.json')); r99['date']='2000-01-01'; print('R99 date altered ->',v(r99,h+'.junit.xml',h+'.collect.txt')[:2])
