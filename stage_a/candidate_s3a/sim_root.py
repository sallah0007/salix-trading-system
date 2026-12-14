"""R85 candidate SIM STATE ROOT (isolated, NON-AUTHORITATIVE, opt-in; no test imports, no production activation, no default adoption).

ONE reusable non-test object that owns the DURABLE state of the candidate SIM namespace and nothing else: four named stores (`ledger` = decided-view pins + operation records [PinLedger], `audit` = approval-id digests, `derived` = approved derived records, `issuer` = persisted predictive issuances) that are ALL witnessed, restored and reopened together through `sim_restore` / `sim_open`. A reopen builds NEW store objects from the detached verified image (no retained service object, no re-admission); the originals are never modified.

STATED LIMITS (what this root does NOT do): it does NOT assemble a Tracker Composition, admit or seal observations, or call the Gateway/FW/ML itself - those owning assemblers are still only test support in this repository (`tests/trk_stage_a/r81_world.py`, `r82_reopen.py`) and the real feed/admission owner is MISSING (owner: Tracker feed/Composition). Callers supply those ports and keep their own store objects registered with this root. Strict settlement stays OFF for the legacy shortcut (explicit settlement policy as R82); the root adopts no policy."""
from ..errors import Refusal
from ..storage.object_store import InMemoryObjectStore
from . import sim_restore as R, sim_open as O
from .sim_route import PinLedger
from .sim_recording import SimRecorder
from .sim_fw_ml import SimPredictiveIssuer

ROLES = ("audit", "derived", "issuer", "ledger")      # sorted; the EXACT role set expected from OUTSIDE the image

def _check_stores(stores):
    if type(stores) is not dict or sorted(stores) != list(ROLES): raise Refusal("stores", code="SIM_ROOT_ROLE_SET_DIFFERS_HELD")
    for n, s in stores.items():
        if not all(callable(getattr(s, m, None)) for m in ("get", "put_if_absent", "put_if_match", "list_prefix")) or not isinstance(getattr(s, "_d", None), dict): raise Refusal(n, code="SIM_ROOT_STORE_UNUSABLE_HELD")

class SimRoot:
    def __init__(self, namespace, stores):
        if type(namespace) is not str or not namespace: raise Refusal("namespace", code="SIM_ROOT_NAMESPACE_MISSING_HELD")
        _check_stores(stores); self.namespace = namespace; self._st = dict(stores)
    @classmethod
    def new_empty(cls, namespace): return cls(namespace, {n: InMemoryObjectStore() for n in ROLES})
    # ---- owners of each role (thin; the owning modules keep their own rules) ----
    def ledger(self): return PinLedger(self._st["ledger"])
    def issuer(self): return SimPredictiveIssuer(self._st["issuer"])
    def recorder(self, admit, policies, rights): return SimRecorder(admit, policies, rights, derived_store=self._st["derived"], audit_store=self._st["audit"])
    def store(self, role): return self._st[role]
    # ---- witness over ALL stores ----
    def readers(self): return {n: R.inmemory_reader(s) for n, s in self._st.items()}
    def images(self): return {n: {k: v[0] for k, v in s._d.items()} for n, s in self._st.items()}
    def witness(self, witness_id, *, prior=None, prior_bytes=None, transitions=None, scope=(), views=(), lineage=(), between=None):
        return R.capture(self.readers(), witness_id=witness_id, namespace=self.namespace, scope=scope, prior=prior, views=views, lineage=lineage, between=between, transitions=transitions, prior_bytes=prior_bytes, expected_roles=ROLES)
    # ---- reopen: new store objects from the DETACHED verified image ----
    @staticmethod
    def _compose(namespace):
        def compose(stores):
            out = {}
            for n, img in stores.items():
                s = InMemoryObjectStore(); s._d = {k: (v, 1) for k, v in img.items()}; out[n] = s      # etag 1 for restored records
            return SimRoot(namespace, out)
        return compose
    @classmethod
    def reopen_replay(cls, images, witness, *, trusted_hash, latest_hash, namespace):
        return O.open_replay(images, witness, trusted_hash=trusted_hash, latest_hash=latest_hash, expect_namespace=namespace, compose=cls._compose(namespace), readers_of=lambda w: w.readers(), expected_roles=ROLES).world
    @classmethod
    def reopen_fresh(cls, images, *, namespace, empty_proof):
        return O.open_fresh(images, roles=ROLES, empty_proof=empty_proof, expect_namespace=namespace, compose=cls._compose(namespace), readers_of=lambda w: w.readers(), expected_roles=ROLES).world
