"""R82 test support: reopen the FULL Composition + Gateway of an r81_world over COPIED object stores, with NO `setUp` of the new side, NO re-admission and NO retained service object. Only explicit EXTERNAL FIXTURES are reinjected (feature key, health binding, entry, row hash identifiers, the SIM spec, the registries)."""
import copy, types
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.core.tracker_core import TrackerCore
from stage_a.tracker import composition as CO, sim_publication_path as SP
from stage_a.tracker.materialization import row_store as RS
from .fixtures import Rig
from .test_r37_sim_publication_path import SPEC
from .test_r53_row_route_delivery import _gw as _gr          # the SAME gateway factory the original world installs (tables GTAB)
from .test_r53_row_acceptance import T
from . import r81_world as W

def images(w):
    """byte copies of the three durable stores of an r81_world: (rows/publication/claims/feature journals, final-resolution outcomes, Core journal)"""
    return copy.deepcopy(w.a.rig.store._i._d), copy.deepcopy(w.a.raws["B"]._d), copy.deepcopy(w.c._j._s._i._d)

def _store(d): s = InMemoryObjectStore(); s._d = copy.deepcopy(d); return s

def reopen(w, img, cls, tag="B"):
    """returns a NEW world object (`cls` instance WITHOUT setUp) whose Composition, Gateway, Core, row store and final store are rebuilt over the copies in `img`; `w` supplies only fixtures (feature key, binding, entry, row hash)."""
    fk, _co, r0, b, e = w.o[tag]
    rig2 = Rig(store=_store(img[0])); raws = _store(img[1]); cs = _store(img[2])
    j2 = ObjectStoreJournal(SimulationStore(cs), w.c._j._ns, "reopen"); j2.acquire_epoch(); c2 = TrackerCore(j2, simulation=True, timeframes=W.REG())
    sj = ObjectStoreJournal(rig2.store, "SIMPUB-%s-%s" % (fk.scope.instrument, tag), "w"); sj.acquire_epoch()
    path = SP.SimulationPublicationPath(rig2.store, rig2.journals.journal(fk.namespace()), sj, SPEC)
    co2 = CO.Composition(pipeline=rig2.pipe, journals=rig2.journals, store=rig2.store, core=c2, path=path, gateway_factory=lambda proj: _gr(proj, c2, raws), upstream={})
    res = co2.recover_publication(fk)
    n = cls(); n.a = types.SimpleNamespace(raws={tag: raws}, rig=rig2); n.c = c2; n.o = {tag: (fk, co2, res, b, e)}; n.res = res; n.rows = RS.PendingRowStore(rig2.store, T)
    n.chain = {tag: [(n.rows.load(w.chain[tag][0][1].row_hash), None)]}
    n.wire(tag); n.o[tag][1].gateway.final_store.recover()
    return n
