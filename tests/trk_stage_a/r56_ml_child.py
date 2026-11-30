"""R56 child: a SEPARATE OS process that rebuilds the dataset and generation registries ONLY from the durable event logs under DIR (no retained object), then prints what it holds."""
import json, sys
from stage_a.errors import Refusal
from stage_a.ml import durable_ml as DML
from stage_a.storage.file_object_store import FileObjectStore
from .test_r56_consumer_request import H
def logs(d): st = FileObjectStore(d); return DML.EventLog(st, "ml/ds", H), DML.EventLog(st, "ml/gen", H)
def main(d):
    try:
        ld, lg = logs(d); ds = DML.DurableDatasetRegistry.recover(ld, {"w"}, "TEST-GRANT-LABEL"); gen = DML.DurableGenerationRegistry.recover(lg)
        print(json.dumps({"ok": True, "ds_ledger": [list(e) for e in ds.ledger()], "gen_ledger": [list(e.__dict__.values()) for e in gen.ledger()], "revoked_D1": ds.is_revoked("D1"), "revoked_D2": ds.is_revoked("D2"), "unknown": ds.is_revoked("ZZ"), "links": ds.binding_index(), "m": sorted(ds._m), "g": sorted(gen._manifests)}))
    except Refusal as e: print(json.dumps({"ok": False, "code": e.code}))
    except Exception as e: print(json.dumps({"ok": False, "exc": type(e).__name__}))
if __name__ == "__main__": main(sys.argv[1])
