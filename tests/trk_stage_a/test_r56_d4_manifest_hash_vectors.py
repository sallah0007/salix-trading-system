"""R56 D4 (Annex V1.2 MANIFEST_HASH p121-p149, typed fields p92-p120, V1.1 capability declarations p57-p84, canonical keyed-list ordering rule p938-p949 of the same text copy):
independent byte-level re-derivation of MANIFEST_HASH. The derivation imports NOTHING from stage_a and uses only int.to_bytes and hashlib. Same author as the producer: structural independence only, not independent authorship.
Key point of the ordering rule: keys are ordered by their CANONICAL BYTES, and a VERSION_ID's canonical bytes start with a 4-byte length prefix, so a shorter key sorts BEFORE a longer one regardless of its text ('b' before 'aa'). Enum numbering is a D3 supplied table (not source-fixed)."""
import hashlib, unittest
from stage_a.schema.encoding import CodeTables, Ref
from stage_a.schema import objects as O
from stage_a.errors import Refusal

ENUMS = {"REFIT_MODE": {"PARAMETERS_FIXED": 2, "SCHEDULED_REFIT": 3},
         "PROGRAM_CAPABILITY_CLASS": {"SCALAR_RECURRENCE": 4, "ELEMENTWISE_FIXED_SHAPE_RECURRENCE": 5, "BOUNDED_REDUCTION": 6, "BOUNDED_STATE_TABLE": 7, "SCALAR_CLOSED_FORM_RATIO": 8}}
TABLES = CodeTables(enums=ENUMS, ref_types={"R": 5})

def U(v, n): return v.to_bytes(n, "big")
def vid(s): b = s.encode("utf-8"); assert 1 <= len(b) <= 128; return U(len(b), 4) + b
def ref(n, h=None): tid = ("t%d" % n).encode(); tv = b"v%d" % n; return U(5, 2) + U(len(tid), 4) + tid + U(len(tv), 4) + tv + (b"\x00" if h is None else b"\x01" + h)
def opt(b): return b"\x00" if b is None else b"\x01" + b
def lst(items): return U(len(items), 4) + b"".join(items)
def keyed(pairs):                                     # pairs: (key_text, ref_bytes); order by CANONICAL key bytes (length-prefixed), duplicates refused
    enc = sorted((vid(k), vid(k) + r) for k, r in pairs); keys = [k for k, _ in enc]; assert len(set(keys)) == len(keys)
    return lst([e for _, e in enc])
def cap(prog_ref_bytes, cls_code, opcodes, ceil_bytes):
    assert opcodes == sorted(set(opcodes)) and opcodes
    return prog_ref_bytes, prog_ref_bytes + U(cls_code, 2) + lst([U(o, 2) for o in opcodes]) + ceil_bytes

def derive(d):
    caps = sorted(cap(*c) for c in d["caps"]); assert len({k for k, _ in caps}) == len(caps)
    return (vid(d["schema"]) + d["fid"] + vid(d["fv"]) + vid("GARCH") + vid("1") + vid("ss1") + vid("ps1") + vid("ac1") + vid("le1") + vid("SQE_OPSET_V1_1")
            + U(d["refit"], 2) + opt(d["refit_rule"]) + opt(d["pgs"]) + ref(20) + ref(21) + ref(22)
            + keyed(d["inputs"]) + keyed(d["trans"]) + keyed(d["proj"]) + keyed(d["inv"]) + ref(23) + ref(24) + ref(25) + ref(26) + keyed(d["health"])
            + lst([e for _, e in caps]) + ref(27) + ref(28))

def R(n, h=None): return Ref("R", ("t%d" % n).encode(), b"v%d" % n, h)

def manifest(scheduled=False, inputs=(("b", 1), ("aa", 2)), health=(), caps=None):
    caps = caps if caps is not None else [(40, "SCALAR_RECURRENCE", (1, 5, 9), 41), (42, "BOUNDED_REDUCTION", (2,), 43)]
    return O.QuantManifest("qm1", bytes(range(16)), "fv1", "GARCH", "1", "ss1", "ps1", "ac1", "le1", "SQE_OPSET_V1_1",
                           "SCHEDULED_REFIT" if scheduled else "PARAMETERS_FIXED", R(30) if scheduled else None, R(31, bytes([7]) * 32) if scheduled else None,
                           R(20), R(21), R(22), tuple((k, R(n)) for k, n in inputs), (("sc1", R(50)),), (("p1", R(51)),), (("i1", R(52)),), R(23), R(24), R(25), R(26),
                           tuple((k, R(n)) for k, n in health), tuple(O.ProgramCapability(R(p), c, o, R(ce)) for p, c, o, ce in caps), R(27), R(28))

def spec(scheduled=False, inputs=(("b", 1), ("aa", 2)), health=(), caps=None):
    caps = caps if caps is not None else [(40, "SCALAR_RECURRENCE", (1, 5, 9), 41), (42, "BOUNDED_REDUCTION", (2,), 43)]
    return dict(schema="qm1", fid=bytes(range(16)), fv="fv1", refit=3 if scheduled else 2, refit_rule=ref(30) if scheduled else None, pgs=ref(31, bytes([7]) * 32) if scheduled else None,
                inputs=[(k, ref(n)) for k, n in inputs], trans=[("sc1", ref(50))], proj=[("p1", ref(51))], inv=[("i1", ref(52))], health=[(k, ref(n)) for k, n in health],
                caps=[(ref(p), ENUMS["PROGRAM_CAPABILITY_CLASS"][c], list(o), ref(ce)) for p, c, o, ce in caps])

class ManifestHash(unittest.TestCase):
    def _same(self, **kw):
        m = manifest(**kw); d = derive(spec(**kw))
        self.assertEqual(O.manifest_bytes(TABLES, m), d); self.assertEqual(O.manifest_hash(TABLES, m), hashlib.sha256(d).digest())
    def test_fixed_and_scheduled_refit_presence(self):
        self._same(scheduled=False); self._same(scheduled=True)
    def test_keyed_lists_sort_by_length_prefixed_canonical_bytes_not_text(self):
        self._same(inputs=(("aa", 2), ("b", 1)))                           # declaration order is non-authoritative
        a = derive(spec(inputs=(("b", 1), ("aa", 2))))
        self.assertEqual(a, derive(spec(inputs=(("aa", 2), ("b", 1)))))
        text_order = b"".join([vid("aa") + ref(2), vid("b") + ref(1)])      # the WRONG (text) order must differ from the canonical one
        self.assertNotIn(text_order, a)
    def test_health_metrics_may_be_empty_or_present_and_capabilities_sorted_by_ref_bytes(self):
        self._same(health=()); self._same(health=(("m2", 61), ("m1", 60)))
        self._same(caps=[(42, "BOUNDED_REDUCTION", (2,), 43), (40, "SCALAR_RECURRENCE", (1, 5, 9), 41)])
    def test_every_field_is_covered(self):
        base = O.manifest_hash(TABLES, manifest())
        import dataclasses
        for name, val in (("quant_manifest_schema_version", "qm2"), ("feature_version", "fv2"), ("model_profile_id", "X"), ("arithmetic_contract_version", "ac2"), ("logical_encoding_version", "le2"),
                          ("initialization_rule_set_ref", R(99)), ("step_classifier_ref", R(99)), ("published_projection_set_ref", R(99)), ("golden_vector_set_ref", R(99)),
                          ("health_profile_ref", R(99)), ("resource_ceiling_ref", R(99)), ("data_vintage_policy_ref", R(99)), ("transition_program_refs", (("sc1", R(98)),))):
            with self.subTest(name):
                self.assertNotEqual(O.manifest_hash(TABLES, dataclasses.replace(manifest(), **{name: val})), base)
    def test_negatives_match_the_annex_rules(self):
        import dataclasses
        m = manifest()
        for bad in (dataclasses.replace(m, shared_evaluator_operator_set_version="SQE_OPSET_V1_0"), dataclasses.replace(m, input_dependencies=(("a", R(1)), ("a", R(2)))),
                    dataclasses.replace(m, refit_rule_ref=R(30)), dataclasses.replace(m, program_capability_declarations=()),
                    dataclasses.replace(m, program_capability_declarations=(O.ProgramCapability(R(40), "SCALAR_RECURRENCE", (5, 1), R(41)),)),
                    dataclasses.replace(m, program_capability_declarations=(O.ProgramCapability(R(40), "SCALAR_RECURRENCE", (1, 1), R(41)),)),
                    dataclasses.replace(m, program_capability_declarations=(O.ProgramCapability(R(40), "SCALAR_RECURRENCE", (1,), R(41)), O.ProgramCapability(R(40), "BOUNDED_REDUCTION", (2,), R(43))))):
            with self.assertRaises(Refusal): O.manifest_bytes(TABLES, bad)

if __name__ == "__main__": unittest.main()
