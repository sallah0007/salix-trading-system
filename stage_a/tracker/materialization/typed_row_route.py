"""R56: OPTIONAL SUPPLIED typed program/certification/projection wiring on the EXISTING owning row route (`CommittedRowChain` -> `StateRowBuilder`), the producer-side counterpart of the independent `verify_row_step` typed checks. NOT a second registration or materialization path: it only decides, BEFORE the existing builder runs and BEFORE `PendingRowStore.commit`, whether the typed manifest the row profile is bound to is certified, and it supplies the manifest's OWN transition programs (`typed_reference_step`, from the exact prior committed tuple) and one declared projection program to the existing builder.
All inputs are SUPPLIED ports: the typed certification port, the `TypedManifestBinding` relation, the program resolver, step-class resolution and and the SELECTION of which declared projection (Annex p111: the PROJECTION_PROGRAM_REFS key IS the PROJECTION_NAME) the current row carries. Nothing here defines a grammar, opcode, class, vector, profile or default; an opaque Ref target id is never read as a name. The row shape carries ONE published projection (name + 8 bytes): other declared projection programs have no row slot on this route and stay certified by reported outputs only (a multi-projection wire shape is NOT invented).
HELD (insufficient evidence) = a required supplied piece is absent/unresolved/unanswering; FAIL = false/foreign/mismatch. Both refuse before any effect. A PASS here is function-identity over SUPPLIED inputs: independent authorship, source instances and `qualified` are NOT shown. Candidate/SIM; clears no gate."""
import copy, struct
from ...errors import Refusal
from ...schema import objects as O
from types import SimpleNamespace as _NS
from ..typed_program_runtime import typed_reference_step, _program
from ..typed_manifest_store import common_identity_check

class TypedRowRoute:
    def __init__(self, *, binding, expression_hash, certification, program_resolver, resolve_step_classes, transition_class_of, projection_name, tables):
        if binding is None or not (isinstance(expression_hash, str) and expression_hash) or not callable(certification) or not callable(program_resolver) or tables is None: raise Refusal("ports", code="TYPED_ROW_ROUTE_PORT_MISSING_HELD")
        self._bind, self._eh, self._cert, self._res, self._rsc, self._tco, self._tables = binding, expression_hash, certification, program_resolver, resolve_step_classes, transition_class_of, tables
        self._pn = projection_name
        self._plan = None
    def _relation(self, m):
        """Annex p111: PROJECTION_PROGRAM_REFS is LIST<{PROJECTION_NAME, PROGRAM_REF}>: the keyed name IS the declared projection name. The caller SELECTS which declared projection the current row carries (never guessed from the schema or from an opaque ref id); a selection that is not a declared name is refused."""
        n = self._pn
        if not (type(n) is str and n): raise Refusal("selection", code="TYPED_PROJECTION_SELECTION_NOT_SUPPLIED_HELD")
        refs = dict(m.projection_program_refs)
        if n not in refs: raise Refusal(n, code="TYPED_PROJECTION_NOT_DECLARED_BY_THE_MANIFEST")
        return n, refs[n], n
    def prepare(self, builder):
        """-> (step_fn, builder bound to the typed projection) after certification PASS for THIS row profile's exact typed manifest. Raises BEFORE any effect."""
        try: c = self._cert(self._eh)
        except Refusal: raise
        except Exception as e: raise Refusal(type(e).__name__, code="TYPED_ROW_CERTIFICATION_PORT_RAISED_HELD")
        st = getattr(c, "status", None)
        if st != "PASS": raise Refusal(",".join(getattr(c, "reasons", ())) or str(st), code="TYPED_ROW_CERTIFICATION_%s" % ("FAIL" if st == "FAIL" else "HELD"))
        try: th, m = self._bind.typed_hash_for(self._eh)
        except Refusal as e: raise Refusal(e.code, code="TYPED_ROW_MANIFEST_" + ("HELD" if e.code.endswith("_HELD") or e.code == "TYPED_MANIFEST_NOT_PERSISTED" else "REFUSED") + ":" + e.code)
        if getattr(c, "typed_manifest_hash", None) != th: raise Refusal(th, code="TYPED_ROW_CERTIFICATION_NOT_FOR_THIS_TYPED_MANIFEST")
        if builder._fixed["quant_manifest_hash"] != bytes.fromhex(th): raise Refusal(th, code="TYPED_ROW_PROFILE_NOT_THE_TYPED_MANIFEST")
        common_identity_check(_NS(**builder._fixed), th, m)                      # the SAME relation the independent verifier applies: feature id/version, state schema / logical encoding / arithmetic contract versions, BEFORE any commit
        pname, pref, shown = self._relation(m)
        step = typed_reference_step(m, tables=self._tables, resolve_step_classes=self._rsc, transition_class_of=self._tco, program_resolver=self._res)      # certified cover re-derived; foreign/unresolved programs refuse
        if step.manifest_hash != th: raise Refusal(th, code="TYPED_ROW_PROGRAMS_NOT_THE_TYPED_MANIFESTS")
        pid, prog = _program(self._res, pref)
        def project(schema, state):
            if _program(self._res, pref)[0] != pid: raise Refusal(pname, code="PROGRAM_IDENTITY_CHANGED")                       # currentness: a resolver that now answers differently is refused
            v = prog({n: copy.deepcopy(t.data) for n, t in state.items})
            if type(v) is not float or v != v or v in (float("inf"), float("-inf")): raise Refusal(pname, code="TYPED_PROJECTION_RESULT_NOT_FINITE_BINARY64")
            return shown, struct.pack(">d", v)
        project.manifest_hash = th; project.program_identity = pid.hex()
        def _raw(x): return [_raw(y) for y in x] if isinstance(x, (list, tuple)) else x
        def step_raw(prior, inputs): return step(None if prior is None else {n: _raw(t.data) for n, t in prior.items()}, inputs)       # the builder hands typed components; the manifest's programs (and the independent verifier) work on raw values
        step_raw.manifest_hash = step.manifest_hash; step_raw.program_identities = step.program_identities
        return step_raw, builder.bound(project)
