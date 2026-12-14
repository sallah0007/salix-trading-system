import json, unittest
from stage_a.errors import Refusal
from stage_a.tracker import chain_status as C
from stage_a.tracker.status_decoder import make_decoder
from stage_a.tracker.status_projection import StatusProjection
from stage_a.gateway import contracts as G
from .test_r12_status_projection import jr, gw, res
from tests.trk_stage_a import test_boundaries as B
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
SPEC = dict(record_kind="STATUS_X", mv=("fid", "fver", "instr", "tf", "mver"), bytes_fields={"fid": 16, "instr": 16, "tf": 16}, status_field="st", status_map={"CUR": C.CURRENT}, sequence_field="seq", available_asof_field="asof", correction_field="corr")
def body(**o):
    d = {"fid": B.I.hex(), "fver": "f1", "instr": B.I.hex(), "tf": B.I.hex(), "mver": "m1", "st": "CUR", "seq": 1, "asof": 1, "corr": False}; d.update(o); return d
class Rec:
    def __init__(self, kind, b): self.kind, self.body_json = kind, json.dumps(b)
class Decoder(unittest.TestCase):
    def test_spec_is_required_whole_and_nothing_is_defaulted(self):
        for bad in ({}, dict(SPEC, status_map={}), dict(SPEC, status_map={"CUR": "NOT_A_STATUS"}), dict(SPEC, mv=("a", "b")), dict(SPEC, bytes_fields={"zzz": 16}), {k: v for k, v in SPEC.items() if k != "status_field"}, dict(SPEC, extra=1)): self.assertEqual(code(make_decoder, bad), "STATUS_MAPPING_SPEC_INVALID")
    def test_a_bool_width_is_not_an_integer_width(self):
        """R62: `True` is an int to `isinstance`; as a declared width it silently meant 1 byte. Widths are exact positive ints. Valid widths still decode."""
        for w in (True, False, 0, -1, 16.0, "16", None): self.assertEqual(code(make_decoder, dict(SPEC, bytes_fields={"fid": w, "instr": 16, "tf": 16})), "STATUS_MAPPING_SPEC_INVALID", w)
        self.assertIsNotNone(make_decoder(dict(SPEC, bytes_fields={"fid": 16, "instr": 16, "tf": 16})))
    def test_mapped_record_decodes_other_kinds_are_not_status_and_misfits_refuse(self):
        d = make_decoder(SPEC); f = d(Rec("STATUS_X", body())); self.assertEqual((f.mv, f.status, f.sequence), ((B.I, "f1", B.I, B.I, "m1"), C.CURRENT, 1)); self.assertIsNone(d(Rec("OTHER", body())))
        for o, c in ((dict(fid="ab"), "STATUS_RECORD_ID_WIDTH"), (dict(fid="zz" * 16), "STATUS_RECORD_ID_NOT_HEX"), (dict(st="PUBLISHABLE"), "STATUS_RECORD_STATUS_UNMAPPED"), (dict(st=None), "STATUS_RECORD_STATUS_UNMAPPED"), (dict(seq=True), "STATUS_RECORD_NUMBERS_INVALID"), (dict(corr=0), "STATUS_RECORD_NUMBERS_INVALID"), (dict(fver=""), "STATUS_RECORD_FIELD_INVALID")):
            self.assertEqual(code(d, Rec("STATUS_X", body(**o))), c, o)
        self.assertEqual(code(d, type("R", (), {"kind": "STATUS_X", "body_json": "{"})()), "STATUS_RECORD_NOT_JSON")
    def test_through_the_real_projection_and_gateway_a_mapped_commit_binds_and_a_misfit_invalidates_the_projection(self):
        j = jr(); j.append(j.head(), "STATUS_X", body()); p = StatusProjection(j, make_decoder(SPEC)); p.refresh(); self.assertTrue(p.authoritative); self.assertIsInstance(res(gw(p)), G.Binding)
        j.append(j.head(), "STATUS_X", body(st="PUBLISHABLE", seq=2)); self.assertEqual(code(p.refresh), "STATUS_RECORD_STATUS_UNMAPPED"); self.assertFalse(p.authoritative)

    def test_exact_decoded_width_even_when_hex_parser_ignores_spaces(self):
        decode = make_decoder(SPEC)
        for value in ("  " * 16, "11" * 15 + "  ", "  " + "aa" * 15):
            self.assertEqual(code(decode, Rec("STATUS_X", body(fid=value))), "STATUS_RECORD_ID_WIDTH")
        self.assertEqual(decode(Rec("STATUS_X", body(fid="AB" * 16))).mv[0], b"\xab" * 16)

    def test_validated_layout_and_tokens_are_snapshots(self):
        import copy
        spec = copy.deepcopy(SPEC)
        decode = make_decoder(spec)
        spec["bytes_fields"]["fid"] = True
        self.assertEqual(code(decode, Rec("STATUS_X", body(fid="ab"))), "STATUS_RECORD_ID_WIDTH")
        spec["status_field"] = "other"
        spec["status_map"]["CUR"] = C.HALTED
        self.assertEqual(decode(Rec("STATUS_X", body())).status, C.CURRENT)

    def test_optional_designation_is_a_field_name_when_present(self):
        for bad in ([], False, "", 1):
            self.assertEqual(code(make_decoder, dict(SPEC, designation_field=bad)), "STATUS_MAPPING_SPEC_INVALID")
        decode = make_decoder(dict(SPEC, designation_field="des"))
        self.assertTrue(decode(Rec("STATUS_X", body(des=True))).tracker_designated)

if __name__ == "__main__": unittest.main()

class R64Roles(unittest.TestCase):
    """R64 (review of the Manager's 7.16 snapshot): the role fields of a spec (status, sequence, available_asof, correction, designation) and the five identity names must be pairwise DISTINCT. One JSON field serving two roles let a correction-marked flag also be read as the Tracker designation (the CATCHING_UP -> CURRENT authority) and one number serve as both sequence and available_asof."""
    def test_aliased_role_fields_are_refused_at_construction(self):
        for ch in (dict(available_asof_field="seq"), dict(correction_field="seq"), dict(sequence_field="st"), dict(status_field="mver"), dict(sequence_field="fid"), dict(available_asof_field="fver"), dict(designation_field="corr"), dict(designation_field="seq"), dict(designation_field="st"), dict(designation_field="fid")):
            self.assertEqual(code(make_decoder, dict(SPEC, **ch)), "STATUS_MAPPING_ROLE_ALIASED", ch)
    def test_distinct_roles_still_build_and_a_designation_field_decodes(self):
        self.assertIsNotNone(make_decoder(dict(SPEC, designation_field="des"))); f = make_decoder(dict(SPEC, designation_field="des"))(Rec("STATUS_X", body(des=True))); self.assertTrue(f.tracker_designated); self.assertFalse(f.correction_marked)
