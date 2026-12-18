"""R84 candidate SIM orchestration entry (isolated, NON-AUTHORITATIVE, opt-in; no production activation, no test imports): ONE call that carries a verified restore all the way to an opened strict world.

    open_replay(images, witness, trusted_hash=, latest_hash=, expect_namespace=, compose=, readers_of=, transitions=None) -> OpenedWorld
    open_fresh(images, roles=, empty_proof=, expect_namespace=, compose=, readers_of=)                                 -> OpenedWorld

ORDER (each step refuses with a typed code before the next): `sim_restore.restore` (witness, namespace, complete role set, content equality, currentness) -> `require_replay` / `require_fresh` -> `cut.detached()` (re-verifies the exact bytes, then ONE exclusive mutable copy) -> the caller-supplied `compose(stores)` builds the Composition/Gateway/Core/pin-ledger over ONLY those copies (nothing is re-admitted, no live object is retained) -> `readers_of(world)` re-reads every store and the result must still equal the witness except HEAD documents (an `acquire_epoch` legitimately rewrites a head; a MISSING head was already refused before compose, so it can never be silently recreated; any other key added, changed or removed during the open is `CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD`).
LIMITS (stated): `compose` and `readers_of` are SUPPLIED ports; this module does not know how to assemble a Tracker Composition (no non-test caller does yet: the only assembler in the repository is the test support `tests/trk_stage_a/r82_reopen.py`). It proves the verify->open->post-open-equality chain, not that the supplied composer is complete."""
import dataclasses
from ..errors import Refusal
from . import sim_restore as R

@dataclasses.dataclass(frozen=True)
class OpenedWorld:
    mode: str
    world: object
    witness_hash: str

def _post_open(cut, readers_of, world, expected_roles):
    now = readers_of(world)
    if type(now) is not dict or sorted(now) != sorted(expected_roles) or not all(callable(v) for v in now.values()): raise Refusal("roles", code="CAND_OPEN_ROLE_SET_DIFFERS_HELD")      # R85: the EXACT externally expected role set; a compose that builds fewer (or other) stores is held, never a vacuous pass
    if cut._witness is None:
        for n, rd in now.items():
            if rd(): raise Refusal(n, code="CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")          # a fresh bootstrap opens EMPTY stores: any record written before the first decision is held
        return
    w = cut._witness
    if sorted(now) != [n for n, _ in w.stores]: raise Refusal("stores", code="CAND_OPEN_STORE_SET_DIFFERS_HELD")
    for n, ks in w.stores:
        want = dict(ks); cur = {k: v for k, v in dict(now[n]()).items()}; have = {k: R._h(v) for k, v in cur.items()}; old = cut._images[n]
        for k in set(want) | set(have):
            if R._is_head(k):                                                                  # R85: NO blanket head exemption: an OPEN may only raise the epoch of a head (acquire_epoch); seq and hash are those of the witnessed cut, and the head names a record that exists
                if k not in have or k not in want: raise Refusal("%s:%s" % (n, k), code="CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")
                if have[k] != want[k]:
                    why = R.head_problem(cur, k, old[k], cur[k], growth=False)
                    if why: raise Refusal("%s:%s %s" % (n, k, why), code="CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")
                continue
            if want.get(k) != have.get(k): raise Refusal("%s:%s" % (n, k), code="CAND_OPEN_STORE_MUTATED_DURING_OPEN_HELD")

def _open(cut, compose, readers_of, expected_roles):
    if type(expected_roles) is not tuple or not expected_roles or not all(type(r) is str and r for r in expected_roles) or len(set(expected_roles)) != len(expected_roles): raise Refusal("roles", code="CAND_OPEN_ROLE_SET_NOT_SUPPLIED_HELD")
    if sorted(cut.images) != sorted(expected_roles): raise Refusal("roles", code="CAND_OPEN_ROLE_SET_DIFFERS_HELD")
    stores = cut.detached(); world = compose(stores)
    _post_open(cut, readers_of, world, expected_roles)
    return OpenedWorld(cut.mode, world, cut.witness_hash)

def open_replay(images, witness, *, trusted_hash, latest_hash, expect_namespace, compose, readers_of, expected_roles=None, expect_strict_loss=None):
    if expected_roles is None: raise Refusal("roles", code="CAND_OPEN_ROLE_SET_NOT_SUPPLIED_HELD")
    cut = R.require_replay(R.restore(images, witness, trusted_hash=trusted_hash, latest_hash=latest_hash, expect_namespace=expect_namespace))
    ow = _open(cut, compose, readers_of, expected_roles)
    if expect_strict_loss is not None:      # R103: an INDEPENDENT expected recovery mode is checked against the world that was actually opened (not against a value the image or the compose callable reports about itself)
        rec = getattr(ow.world, "rec", None) if not hasattr(ow.world, "w") else getattr(ow.world, "rec", None)
        if type(expect_strict_loss) is not bool or rec is None or getattr(rec, "strict_loss", None) is not expect_strict_loss: raise Refusal("strict", code="CAND_OPEN_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD")
    return ow

def open_fresh(images, *, roles, empty_proof, expect_namespace, compose, readers_of, expected_roles=None):
    if expected_roles is None: raise Refusal("roles", code="CAND_OPEN_ROLE_SET_NOT_SUPPLIED_HELD")
    cut = R.require_fresh(R.restore(images, bootstrap=True, roles=roles, empty_proof=empty_proof, expect_namespace=expect_namespace))
    return _open(cut, compose, readers_of, expected_roles)

def open_connected(images, witness, *, trusted_hash, latest_hash, expect_namespace, compose, readers_of, expected_roles=None, expect_strict_loss=None):
    """R104: the NORMAL connected reopen. The independent strict expectation is REQUIRED (exactly True; omitted, False or malformed is held and nothing is opened), the opened world must be a CONNECTED world on an independent strict basis (a legacy compose callable is held), and its recovery state must be current NOW."""
    if expect_strict_loss is not True: raise Refusal("connected", code="CAND_OPEN_CONNECTED_NEEDS_THE_INDEPENDENT_STRICT_EXPECTATION_HELD")
    ow = open_replay(images, witness, trusted_hash=trusted_hash, latest_hash=latest_hash, expect_namespace=expect_namespace, compose=compose, readers_of=readers_of, expected_roles=expected_roles, expect_strict_loss=True)
    w = ow.world
    if getattr(w, "connected", False) is not True or getattr(w, "strict_basis", None) != "EXPECTED_INDEPENDENT" or getattr(w, "current_recovery", lambda: "HELD")() != "ELIGIBLE": raise Refusal("connected", code="CAND_OPEN_CONNECTED_REQUIRES_THE_CONNECTED_COMPOSE_HELD")
    return ow
