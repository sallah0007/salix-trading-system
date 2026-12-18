"""R115 item 10 (SIM / test source ONLY; NOT an appointed time source; the production acceptance-time source stays UNAPPOINTED; `qualified` False).
An explicit DURABLE, PROCESS-SAFE attempt-time source in the fence's time domain for the per-CAS-attempt protocol (`coordination/attempt_time`): every `mint()` is an atomic fetch-and-increment on a durable backend, so a value is minted exactly once across processes, restarts and instances, and is strictly increasing. It never reads a wall, bar or report clock, has no default start (the start and the fence are SUPPLIED), and refuses to mint at or after the fence (an acceptance time is strictly before the fence). It is a port the protocol consumes; it decides nothing about which writer wins (that is the journal CAS)."""
import json, os, threading
from ..errors import Refusal

class MemBackend:
    """in-process durable stand-in (a dict that outlives the objects using it); thread-safe"""
    def __init__(self): self._d = {}; self._l = threading.Lock()
    def update(self, key, fn):
        with self._l: v = fn(self._d.get(key)); self._d[key] = v; return v
    def read(self, key):
        with self._l: return self._d.get(key)

class FileBackend:
    """a file with an exclusive advisory lock (fcntl.flock) and fsync'd atomic replace: safe across simultaneous OS processes on one host"""
    def __init__(self, path): self.path = path
    def update(self, key, fn):
        import fcntl
        lock = self.path + ".lock"
        with open(lock, "a+") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                cur = None
                if os.path.exists(self.path):
                    with open(self.path) as fh: cur = json.load(fh).get(key)
                v = fn(cur); tmp = self.path + ".tmp.%d" % os.getpid()
                with open(tmp, "w") as fh: json.dump({key: v}, fh); fh.flush(); os.fsync(fh.fileno())
                os.replace(tmp, self.path); d = os.open(os.path.dirname(self.path) or ".", os.O_RDONLY)
                try: os.fsync(d)
                finally: os.close(d)
                return v
            finally: fcntl.flock(lf, fcntl.LOCK_UN)
    def read(self, key):
        if not os.path.exists(self.path): return None
        with open(self.path) as fh: return json.load(fh).get(key)

class DurableAttemptTime:
    KEY = "sim/attempt_time/last"
    def __init__(self, backend, *, start, fence, domain="SIM_FENCE_TIME_DOMAIN"):
        if type(start) is not int or isinstance(start, bool) or start < 0 or type(fence) is not int or isinstance(fence, bool) or fence <= start: raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        if not callable(getattr(backend, "update", None)): raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        self._b, self.start, self.fence, self.domain = backend, start, fence, domain
        self._b.update(self.KEY, lambda cur: start if cur is None else cur)      # initialise ONCE; an existing durable value is never reset by a new instance
    def mint(self):
        def inc(cur):
            n = (self.start if cur is None else cur) + 1
            if n >= self.fence: raise Refusal(repr(n), code="ATTEMPT_TIME_NOT_BEFORE_FENCE_HELD")      # acceptance time is STRICTLY before the fence; the counter is not advanced by a refusal
            return n
        return self._b.update(self.KEY, inc)
    def last(self): return self._b.read(self.KEY)
