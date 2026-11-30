"""R56 child: a SEPARATE OS process (`python -m tests.trk_stage_a.r56_core_child DIR MODE`) driving an ACTUAL TrackerCore over an ObjectStoreJournal on a FileObjectStore (SimulationStore-wrapped; candidate/SIM). Shared between processes: ONLY the directory. `write` admits one observation and records one verification; `read` replays the journal in a NEW process (new writer epoch) and reports what the replayed Core says; `tamper` flips a byte in the stored journal bytes first."""
import json, os, sys
from stage_a.errors import Refusal
from stage_a.storage.file_object_store import FileObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.core.tracker_core import TrackerCore
from stage_a.storage.authority_class import approve_test_adapter
approve_test_adapter(FileObjectStore)      # the explicit TEST-adapter registry (authority_class); a ordinary file store is not an approved carrier otherwise
from .test_r24_core import adm, ver, facts, rh
def core(d, w):
    j = ObjectStoreJournal(SimulationStore(FileObjectStore(d)), "core1", w); j.acquire_epoch(); return TrackerCore(j, simulation=True)
def main(d, mode):
    try:
        if mode == "write":
            c = core(d, "w1"); print(json.dumps({"ok": True, "adm": adm(c), "state": rh(c, "K", "1", 12)} if (ver(c) or True) else {})); return
        if mode == "tamper":
            fs = sorted(f for f in os.listdir(d) if f.startswith("o_"))
            for f in fs:
                p = os.path.join(d, f); b = open(p, "rb").read()
                if b"digest-1" in b: open(p, "wb").write(b.replace(b"digest-1", b"digest-2", 1)); break
        c = core(d, "w2")
        print(json.dumps({"ok": True, "again": adm(c), "conflict": adm(c, b"other"), "state": rh(c, "K", "1", 12), "state_unknown": rh(c, "NOPE", "1", 12)}))
    except Refusal as e: print(json.dumps({"ok": False, "code": e.code}))
    except Exception as e: print(json.dumps({"ok": False, "exc": type(e).__name__, "msg": str(e)[:200]}))
if __name__ == "__main__": main(*sys.argv[1:3])
