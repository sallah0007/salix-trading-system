"""R56: domain checks for TIMESTAMP_UTC (Annex690 p172-178: SIGNED INT64 nanoseconds since the Unix UTC epoch, two's complement) versus non-negative durations / log positions. A timestamp is NOT required to be >= 0 (no epoch floor is a governing
norm and none is introduced); it must be a real int (never bool/float/NaN/str) inside the INT64 range. Durations and log positions are non-negative ints (no source range is asserted for them beyond that)."""
I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1
def is_ts(x): return type(x) is int and I64_MIN <= x <= I64_MAX
def is_nonneg(x): return type(x) is int and x >= 0
