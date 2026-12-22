"""R126: the legacy fixtures decided freshness at each bar's OWN availability (age 0, never stale). That is now an explicit, named test clock supplied to the feed (the feed has no default clock and holds without one); the R126 tests use independent clocks."""
from stage_a.candidate_s3a import sim_feed as F
AVAIL = {b: av for b, _x, _y, av, _f in F.STEPS}; AVAIL["P4"] = 5
def AV_CLOCK(bar, where): return AVAIL[bar]
