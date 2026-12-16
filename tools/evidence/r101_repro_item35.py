import sys, json, hashlib, shutil, tempfile, pathlib; sys.path.insert(0,'tools')
import r57_row_receipts as RR
ROOT = pathlib.Path('.')
rc = json.load(open('tools/r57_row_receipts_13dec.json')); xml = pathlib.Path('tools/evidence/r57_row_receipts_13dec.junit.xml'); col = 'tools/evidence/r57_row_receipts_13dec.collect.txt'
td = pathlib.Path(tempfile.mkdtemp()); q = td / 'j.xml'; raw = xml.read_text()
i = raw.index('<testsuite'); q.write_text(raw[:i] + '<!-- <testsuite timestamp="2000-01-01T00:00:00+00:00"/> -->' + raw[i:]) if False else None
mut = raw[:raw.index('<testsuite')] + '<!-- <testsuite timestamp="2000-01-01T00:00:00+00:00"/> -->' + raw[raw.index('<testsuite'):]
print('real timestamp', RR.junit_timestamp(xml)[0])
q.write_text(mut); d = dict(rc); d['junit_sha256'] = hashlib.sha256(q.read_bytes()).hexdigest(); d['date'] = '2000-01-01'; d['junit_timestamp'] = '2000-01-01T00:00:00+00:00'
print('verify:', RR.verify(d, q, col, git=False), 'date_findings:', RR.date_findings(d, q), 'parsed ts:', RR.junit_timestamp(q)[0])
# deleting the timestamp with wrong date
mut2 = raw.replace(RR.junit_timestamp(xml)[0], 'x', 1)
import re
mut2 = re.sub(r'\stimestamp="[^"]*"', '', raw, count=1); q2 = td / 'k.xml'; q2.write_text(mut2); d2 = dict(rc); d2.pop('junit_timestamp'); d2['date'] = '1999-01-01'; d2['junit_sha256'] = hashlib.sha256(q2.read_bytes()).hexdigest()
print('deleted ts + wrong date -> verify:', RR.verify(d2, q2, col, git=False))
