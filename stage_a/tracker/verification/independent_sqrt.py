"""R97 VERIFIER-SIDE independent reference for the SQE_OPSET_V1_1 `sqrt` (exact finite binary64, round-to-nearest-even).
Derived from the written rule only: the correctly rounded binary64 square root of a finite x >= 0. It uses INTEGER arithmetic on the exact
rational value of x and imports nothing from the composer and no `math` function: no shared producer helper and no shared sqrt dependency.
Domain: the caller refuses x < 0 and non-finite x BEFORE calling (as the verifier's reference evaluator does); a negative zero maps to positive zero.
Limit (named): this is a second implementation by the same author, not an independently derived oracle; the test suite adds a third, Decimal-based, one."""
from math import isqrt as _isqrt      # integer-only; not a floating-point function
import struct

def sqrt_binary64(x):
    if type(x) is not float: raise TypeError("float required")
    bits = struct.unpack(">Q", struct.pack(">d", x))[0]
    if bits >> 63 and bits & 0x7fffffffffffffff: raise ValueError("negative input")
    if bits & 0x7fffffffffffffff == 0: return 0.0                   # +0.0 and -0.0 -> +0.0
    if (bits >> 52) & 0x7ff == 0x7ff: raise ValueError("non-finite input")
    n, d = x.as_integer_ratio()                                       # exact, d a power of two
    e = (n.bit_length() - d.bit_length()) // 2                        # candidate e with 2^(2e) <= n/d < 2^(2e+2)
    def ge(k):                                                        # n/d >= 2^(2k)
        return n >= (d << (2 * k)) if k >= 0 else (n << (-2 * k)) >= d
    while not ge(e): e -= 1
    while ge(e + 1): e += 1
    s = 2 * (52 - e)                                                  # u/v = (n/d) * 2^s, so sqrt(u/v) lies in [2^52, 2^53)
    u, v = (n << s, d) if s >= 0 else (n, d << -s)
    k = _isqrt(u // v)                                                # floor(sqrt(u/v)) == isqrt(floor(u/v))
    c = 4 * u - (2 * k + 1) ** 2 * v                                  # sign of sqrt(u/v) - (k + 1/2)
    if c > 0 or (c == 0 and k & 1): k += 1                            # round to nearest, ties to even
    out = struct.unpack(">d", struct.pack(">Q", ((e + 1022) << 52) + k))[0]     # k == 2^53 carries into the exponent correctly
    return out
