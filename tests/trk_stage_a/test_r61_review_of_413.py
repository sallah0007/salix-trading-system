"""R61 (Codex successor Manager, 14 Dec: independent review of Manager-authored PR #413; UNDER MANAGER REVIEW): the candidate serialized the registry's role WRITERS but ownership READERS iterated the shared dictionaries unlocked, so a concurrent bind_sub / issue could raise an untyped RuntimeError out of issue / readback. Readers now take a snapshot (the registry's under its own role lock)."""
import sys, threading
import pytest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r59_manager_correlation import window, SUBS


def _hammer(mutate, read, cap=20000):
    """A BOUNDED writer (at most `cap` mutations) races the reader; the reader runs until the writer is done."""
    done, errs = threading.Event(), []; old = sys.getswitchinterval(); sys.setswitchinterval(1e-6)      # force frequent thread switches so a live-dictionary read is caught every time
    def writer():
        for n in range(cap): mutate(n)
        done.set()
    t = threading.Thread(target=writer); t.start()
    try:
        while not done.is_set():
            try: read()
            except Refusal: pass
            except Exception as e: errs.append(type(e).__name__); break
    finally: t.join(); sys.setswitchinterval(old)
    return errs


def test_owner_reads_survive_a_concurrent_sub_binding():
    iss, outcome, _ = window(InMemoryObjectStore()); iss.issue("parent", SUBS, query_asof=15); reg = iss._r
    for i in range(2000): reg.bind_sub("pre%d" % i, "parent")
    assert _hammer(lambda n: reg.bind_sub("dyn%d" % n, "parent"), lambda: iss._owners({"rq1"})) == []


def test_owner_reads_survive_a_concurrent_cache_insert():
    iss, outcome, _ = window(InMemoryObjectStore()); iss.issue("parent", SUBS, query_asof=15)
    for i in range(2000): iss._issued["pre%d" % i] = (None, None, None, {}, None)
    assert _hammer(lambda n: iss._issued.__setitem__("dyn%d" % n, (None, None, None, {}, None)), lambda: iss._owners({"rq1"})) == []
    assert _hammer(lambda n: iss._issued.__setitem__("dzn%d" % n, (None, None, None, {}, None)), lambda: iss._parent_for_sub("rq1")) == []


def test_the_registry_snapshot_is_detached_and_genuine_ownership_is_unchanged():
    iss, outcome, _ = window(InMemoryObjectStore()); package = iss.issue("parent", SUBS, query_asof=15); snap = iss._r.parent_bindings(); snap["zzz"] = "other"
    assert "zzz" not in iss._r._parent and snap["rq1"] == "parent" and iss.readback("rq1", "FW", package, __import__("tests.trk_stage_a.test_r56_response_issue", fromlist=["CTX"]).CTX, outcome) is package
