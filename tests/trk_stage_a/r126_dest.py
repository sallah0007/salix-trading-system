"""R126: a delivered destination row must be COMPLETE (the nine identity columns present). The legacy eleven-key fixture rows are completed with coherent identity columns for the FW fixture identity (series XAUUSD.test / RANGE / H1, check 1000, cutoff 0); a test that wants a partial row says so by deleting a column."""
import datetime
def _utc_text(n): return datetime.datetime.fromtimestamp(n, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")      # independent of the library under test
IDCOLS = {"Instrument": "XAUUSD", "Exact broker symbol": "XAUUSD.test", "Timeframe": "H1", "Variable ID": "RANGE", "Check date UTC": _utc_text(1000), "Decision cutoff UTC": _utc_text(0), "Units": "USD", "Value ID and revision": "V1@r1", "Calculation run": "RUN-1"}
def complete(row):
    out = dict(row)
    for k, v in IDCOLS.items(): out.setdefault(k, v)
    return out
