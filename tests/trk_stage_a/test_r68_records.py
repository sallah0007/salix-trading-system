"""R68: per-part records are complete (no placeholder-only entries), the generated document equals the generator, the Manager-records inputs that can be recomputed are recomputed, and the S-3 specification keeps the clauses the Manager required."""
import hashlib, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "tools"))
import r63_decision_packet as P, r68_part_records as D, r68_part_records_doc as G
DOCS = ROOT / "docs/closeout"
FIELDS = G.FIELDS
BANNED = ("see section", "tbd", "to be named", "from recording", "to be determined")
BANNED_RE = re.compile(r"\bn/a\b")

def problems(rec):
    out = []
    for gid, items in rec.items():
        for i, e in enumerate(items, 1):
            if set(e) != set(FIELDS): out.append((gid, i, "fields")); continue
            for f in FIELDS:
                v = e[f]
                if type(v) is not str or not v.strip(): out.append((gid, i, f, "empty"))
                elif any(b in v.lower() for b in BANNED) or BANNED_RE.search(v.lower()): out.append((gid, i, f, "placeholder"))
            if len(e["need"]) < 12 or len(e["have"]) < 20 or len(e["why"]) < 12 or "RECORD" not in e["text"]: out.append((gid, i, "thin"))
    return out

def test_every_part_has_a_complete_record():
    assert set(D.REC) == {g["id"] for g in P.GROUPS}
    for g in P.GROUPS: assert len(D.REC[g["id"]]) == len(g["parts"]), g["id"]
    assert sum(len(v) for v in D.REC.values()) == 59
    assert problems(D.REC) == []

def test_control_a_placeholder_entry_is_detected():
    import copy
    bad = copy.deepcopy(D.REC); bad["DG-07"][0]["have"] = "see section 4"
    assert problems(bad) != []
    bad = copy.deepcopy(D.REC); bad["DG-07"][0]["text"] = "x"
    assert problems(bad) != []

def test_generated_document_equals_the_generator():
    assert (DOCS / "TRK-STAGE-A-R68-PART-RECORDS.md").read_text() == G.render()

def test_dg09_separates_designation_from_admission_and_qualification():
    e = D.REC["DG-09"][0]
    assert "FOUR SEPARATE ACTS" in e["need"] and "enables NOTHING" in e["effect"]
    assert "supplies no profile content" in e["text"] and "does not admit, activate or qualify" in e["text"]

def test_manager_records_recomputed_inputs():
    t = (DOCS / "TRK-STAGE-A-R68-MANAGER-RECORDS.md").read_text()
    cct = hashlib.sha256((ROOT / "stage_a/schema/candidate_code_tables.py").read_bytes()).hexdigest()
    rj = (ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()
    assert cct in t and hashlib.sha256(rj).hexdigest() in t
    runtime = json.loads(rj)["runtime_head"]
    assert runtime in t
    for pid in ("P-18a", "P-18b", "P-18c", "P-18d", "P-18e", "P-18f", "P-18g", "P-18h", "P-18i", "P-18j"): assert pid in t
    for h in re.findall(r"`([0-9a-f]{40})`", t): assert len(h) == 40

def test_candidate_table_digest_in_records_matches_the_file():
    cct = hashlib.sha256((ROOT / "stage_a/schema/candidate_code_tables.py").read_bytes()).hexdigest()
    assert cct in D.CCT

def test_spec_keeps_the_required_clauses():
    t = (DOCS / "TRK-STAGE-A-R68-S3-SPECIFICATION-PROPOSAL.md").read_text()
    for must in ("R-C1", "R-C2", "R-C3", "MAX_STATE_ELEMENTS", "STATE_READ", "VALUES are external governed inputs", "S-3a", "S-3b", "IMPLEMENTATION AUTHORITY = NO"): assert must in t, must
    sec = t.split("REQUIRED fields in hash order", 1)[1].split("CONDITIONAL fields", 1)[0]
    nums = [int(m) for m in re.findall(r"^\| (\d+) \| ", sec, re.M)]
    assert nums == list(range(1, 30))
    for x in range(1, 16): assert "X-%02d" % x in t
    assert "NOT adopted automatically" in t or "not adopted automatically" in t

def test_r67_material_marks_superseded_text():
    t = (DOCS / "TRK-STAGE-A-R67-DECISION-MATERIAL.md").read_text()
    assert "R68 CORRECTION" in t and t.count("SUPERSEDED by R68") == 4


# R73/R74: the release-identity tuple must be coherent across its coupled views (drift/consistency only).
_HEX40 = re.compile(r"\b[0-9a-f]{40}\b")
_HEX64 = re.compile(r"\b[0-9a-f]{64}\b")
_R67 = ("d7fa352e", "03c8db1d", "7a7522d4", "bbcd84ee", "49227545998", "b595bdd1")
_R74 = ("929a7864", "27f8ee46", "b2d8331a", "dd4b6de3", "3df44e1c", "d3738c12")
_R88 = ("b0cc8474", "e09e4e5b", "efc7e7b3", "acfa192a", "37f0971f")
_R91 = ('d946fad8', 'd3cb8e7e', '678b93a4', '65cc71d0', '5f0df4ff')
_R98 = ("30f04253", "0cc53e58", "13c27ba9", "93b083a1", "a2961e7a")
_R97 = ("559eb83f", "cd751add", "22815982", "9740689f", "f0657738")
_R96 = ("768518d4", "dfcd7cd5", "b358e85f", "4b7bd785", "e3c4cff9")
_R95 = ("84f77252", "cf3b0946", "479371d7", "bd3022b6", "ab11c2a8")
_R94 = ("081d2249", "a63a78e6", "cbfef6ce", "9f7b7ed1", "3c46c2d5")
_R93 = ("fdbd04f4", "8db02fe3", "e1075465", "606fc9ea", "faa95870")
_R92 = ("1fd07ef3", "2af0dab5", "89384c6a", "3a54d0dd", "9acb9072")
_R90 = ("aa787f21", "6f43addd", "6b240bc6", "e12ae8d7", "e4a586f0")
_R89 = ("9181cac0", "1a2e662f", "efb3f424", "2efe6b61", "bd0c9b83")
_R87 = ("fdd1da04", "d92ad649", "47c09206", "dd905d19", "d4185f02")
_R86 = ("6164c27a", "4c33fcf6e798", "e753191d", "65331bcc", "4d0c85cc", "1ae74de9")
_R85 = ("4ac45dfa", "3081381948ac", "604355239dce", "1351ddac", "8f0da562", "4b706668")
_R84 = ("ed4b8908", "1ced7dbf", "79ebd53b", "73272a2f", "c524e97b")
_R83 = ("04d2b2be", "85653899", "9b4ce289", "9effb400", "383f1c15")
_R82 = ("b25b2790", "eae0302f", "9a9b7616", "fff57e6b", "94f8d3e7")
_R81 = ("c477e5f6", "5bebf676", "0f00603e", "eb5d79a4", "667e8b5b")
_R80 = ("644e0b00", "f81ec84d", "80dbf825", "32876973", "4b7e6800")
_R79 = ("505bc728", "73a59486", "49248a72", "3567cf5f", "d3c02dd6", "23cbc3f5")
_R78 = ("c044f6d9", "338d033b", "4d73cdd1", "562862b3", "15780d33", "a05c9cb6")
_R77 = ("5cd92fff", "ebb7a269", "a837c49d", "845fed3e", "5d0086e9")
_R76 = ("3abc0c69", "93c3adc1", "7f1e8b14", "4f208420", "7aae2315", "76120531")
_R75 = ("2efe9d39", "4233def7", "91be3cfb", "8c1e03e2", "98b02bba")
_R72 = ("41a1b33b", "7c83bca5", "e30a9d26", "49252045271", "969ea921")


def _sections41(t):
    cur = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    h97 = t.split("#### 4.1-R97", 1)[1].split("#### 4.1-R96", 1)[0]
    h96 = t.split("#### 4.1-R96", 1)[1].split("#### 4.1-R95", 1)[0]
    h95 = t.split("#### 4.1-R95", 1)[1].split("#### 4.1-R94", 1)[0]
    h94 = t.split("#### 4.1-R94", 1)[1].split("#### 4.1-R93", 1)[0]
    h93 = t.split("#### 4.1-R93", 1)[1].split("#### 4.1-R92", 1)[0]
    h92 = t.split("#### 4.1-R92", 1)[1].split("#### 4.1-R91", 1)[0]
    h91 = t.split("#### 4.1-R91", 1)[1].split("#### 4.1-R90", 1)[0]
    h90 = t.split("#### 4.1-R90", 1)[1].split("#### 4.1-R89", 1)[0]
    h89 = t.split("#### 4.1-R89", 1)[1].split("#### 4.1-R88", 1)[0]
    h88 = t.split("#### 4.1-R88", 1)[1].split("#### 4.1-R87", 1)[0]
    h87 = t.split("#### 4.1-R87", 1)[1].split("#### 4.1-R86", 1)[0]
    h86 = t.split("#### 4.1-R86", 1)[1].split("#### 4.1-R85", 1)[0]
    h85 = t.split("#### 4.1-R85", 1)[1].split("#### 4.1-R84", 1)[0]
    h84 = t.split("#### 4.1-R84", 1)[1].split("#### 4.1-R83", 1)[0]
    h83 = t.split("#### 4.1-R83", 1)[1].split("#### 4.1-R82", 1)[0]
    h82 = t.split("#### 4.1-R82", 1)[1].split("#### 4.1-R81", 1)[0]
    h81 = t.split("#### 4.1-R81", 1)[1].split("#### 4.1-R80", 1)[0]
    h80 = t.split("#### 4.1-R80", 1)[1].split("#### 4.1-R79", 1)[0]
    h79 = t.split("#### 4.1-R79", 1)[1].split("#### 4.1-R78", 1)[0]
    h78 = t.split("#### 4.1-R78", 1)[1].split("#### 4.1-R77", 1)[0]
    h77 = t.split("#### 4.1-R77", 1)[1].split("#### 4.1-R76", 1)[0]
    h76 = t.split("#### 4.1-R76", 1)[1].split("#### 4.1-R75", 1)[0]
    h75 = t.split("#### 4.1-R75", 1)[1].split("#### 4.1-R74", 1)[0]
    h74 = t.split("#### 4.1-R74", 1)[1].split("#### 4.1-R72", 1)[0]
    h72 = t.split("#### 4.1-R72", 1)[1].split("#### 4.1-H ", 1)[0]
    h67 = t.split("#### 4.1-H ", 1)[1].split("### 4.2", 1)[0]
    return cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67


def _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg):
    out = []
    for v in _R67 + _R72 + _R74 + _R75 + _R76 + _R77 + _R78 + _R79 + _R80 + _R81 + _R82 + _R83 + _R84 + _R85 + _R86 + _R87 + _R88 + _R89 + _R90 + _R91 + _R92 + _R93 + _R94 + _R95 + _R96 + _R97:
        if v in cur: out.append("historical value %s inside the current snapshot" % v)
    for v in _R67 + _R72 + _R74 + _R75 + _R76 + _R77 + _R78 + _R79 + _R80 + _R81 + _R82 + _R83 + _R84 + _R85 + _R86 + _R87 + _R88 + _R89 + _R90 + _R91 + _R92 + _R93 + _R94 + _R95 + _R96 + _R97:
        if v in dg: out.append("historical value %s inside DG-18.1" % v)
    if not all(v in cur for v in _R98): out.append("current snapshot lost an R98 value")
    if not all(v in h97 for v in _R97): out.append("R97 historical section lost its own tuple")
    if not all(v in h96 for v in _R96): out.append("R96 historical section lost its own tuple")
    if not all(v in h95 for v in _R95): out.append("R95 historical section lost its own tuple")
    if not all(v in h94 for v in _R94): out.append("R94 historical section lost its own tuple")
    if not all(v in h93 for v in _R93): out.append("R93 historical section lost its own tuple")
    if not all(v in h92 for v in _R92): out.append("R92 historical section lost its own tuple")
    if not all(v in h91 for v in _R91): out.append("R91 historical section lost its own tuple")
    if not all(v in h90 for v in _R90): out.append("R90 historical section lost its own tuple")
    if not all(v in h89 for v in _R89): out.append("R89 historical section lost its own tuple")
    if not all(v in h88 for v in _R88): out.append("R88 historical section lost its own tuple")
    if not all(v in h87 for v in _R87): out.append("R87 historical section lost its own tuple")
    if not all(v in h86 for v in _R86): out.append("R86 historical section lost its own tuple")
    if not all(v in h85 for v in _R85): out.append("R85 historical section lost its own tuple")
    if not all(v in h84 for v in _R84): out.append("R84 historical section lost its own tuple")
    if not all(v in h83 for v in _R83): out.append("R83 historical section lost its own tuple")
    if not all(v in h82 for v in _R82): out.append("R82 historical section lost its own tuple")
    if not all(v in h81 for v in _R81): out.append("R81 historical section lost its own tuple")
    if not all(v in h80 for v in ("644e0b00", "f81ec84d", "80dbf825", "32876973", "4b7e6800")): out.append("R80 historical section lost its own tuple")
    if not all(v in h79 for v in ("505bc728", "73a59486", "49248a72", "3567cf5f", "d3c02dd6")): out.append("R79 historical section lost its own tuple")
    if not all(v in h78 for v in ("c044f6d9", "338d033b", "4d73cdd1", "562862b3", "15780d33", "a05c9cb6")): out.append("R78 historical section lost its own tuple")
    if not all(v in h77 for v in ("5cd92fff", "ebb7a269", "a837c49d", "845fed3e", "5d0086e9")): out.append("R77 historical section lost its own tuple")
    if not all(v in h76 for v in ("3abc0c69", "93c3adc1", "7f1e8b14", "4f208420", "7aae2315")): out.append("R76 historical section lost its own tuple")
    if not all(v in h75 for v in ("2efe9d39", "4233def7", "91be3cfb", "8c1e03e2", "98b02bba")): out.append("R75 historical section lost its own tuple")
    if not all(v in h74 for v in ("929a7864", "27f8ee46", "b2d8331a", "dd4b6de3")): out.append("R74 historical section lost its own tuple")
    if not all(v in h72 for v in ("41a1b33b", "7c83bca5", "e30a9d26", "49252045271", "969ea921")): out.append("R72 historical section lost its own tuple")
    if not all(v in h67 for v in ("d7fa352e", "03c8db1d", "7a7522d4", "bbcd84ee", "49227545998")): out.append("R67 historical section lost its own tuple")
    for h in set(_HEX64.findall(dg)) | set(_HEX40.findall(dg)):
        if h not in cur: out.append("DG-18.1 identity %s is not in the current snapshot" % h[:8])
    for h in ("30f04253f257604f79544af9b96e6342d6f7cd78", "0cc53e58d12e64001ad1d0e3b735a7a4b5942cf0", "13c27ba9f34d0744142bf6b17fb885c8d49db46c"):
        if h not in cur or h not in dg: out.append("identity %s must be in both views" % h[:8])
    for need in ("a2961e7a", "93b083a1", "41d420d3"):
        if need not in cur or need not in dg: out.append("%s must be in both views" % need)
    return out


def test_release_identity_tuple_is_coherent_across_views():
    t = (DOCS / "TRK-STAGE-A-R68-MANAGER-RECORDS.md").read_text()
    cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67 = _sections41(t)
    dg = " ".join(str(v) for v in D.REC["DG-18"][0].values())
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) == []
    rj = (ROOT / "tools/r57_row_receipts_13dec.json").read_bytes()
    cand = (ROOT / "tools/evidence/r98_candidate_receipt.json").read_bytes()
    assert hashlib.sha256(rj).hexdigest() in cur and hashlib.sha256(cand).hexdigest() in cur
    assert json.loads(rj)["runtime_head"] in cur and json.loads(cand)["head"] in cur
    assert all(hashlib.sha256(rj).hexdigest() not in h for h in (h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67))
    # the two receipts stay distinct, each with its own scope statement
    assert "holds NO candidate-package test" in cur and "it is not the row receipt" in cur


def test_r99_and_r100_dated_engineering_snapshots_are_appended_and_the_history_is_kept():
    """R100 item 16 (R68 section 4.1 / DG-18): the R99 engineering tuple (exact Manager-recorded values, dated) and a separate R100 tuple are APPENDED inside the current section after the R98 reviewed snapshot; nothing historical is rewritten, and each tuple lives in its own sub-section so a cell of one can never be read as the other's."""
    t = (DOCS / "TRK-STAGE-A-R68-MANAGER-RECORDS.md").read_text()
    cur = t.split("### 4.1 ", 1)[1].split("#### 4.1-R97", 1)[0]
    assert cur.count("#### 4.1-R99 ") == 1 and cur.count("#### 4.1-R100 ") == 1 and cur.index("#### 4.1-R99 ") < cur.index("#### 4.1-R100 ")
    r98, rest = cur.split("#### 4.1-R99 ", 1); r99, r100 = rest.split("#### 4.1-R100 ", 1)
    for need in ("956054dd1cfcf3ed3159bb12ec6c01538ce07f99", "8f94bcb3e6cb170098339764816eae903086f5b0", "589c76cb85588a2541786a491cfaf22277486b37", "4d6e217f9f5a0aa4539e93d7318ba7c3657fb062", "490264e0732d0022ad6511fcda09495a03e36e0c", "3b69065a56f75f1ca3d535d58b4f1b9e045dd287",
                 "5f6556bd54175e189a5da211fdc394d8079b708b038dc06e8e2e643fa5e922fd", "80c19bfc583c4193b661cf96a2510549bf14b20cb66924d13a2c7b2394b606b2", "4b0b6c0672bc555199679c193b7234ecba69676148ee8660762c6301074f14cf", "49711808857", "153133910676", "153133910904", "610c0660f39bb5dbe07d1f03f1d96261494874f8"):
        assert need in r99, need
    for need in ("3,079 collected", "3,078 passed", "7,064", "605 subtests", "MANAGER_CLAIM"): assert need in r99, need
    rj = (ROOT / "tools/r57_row_receipts_13dec.json").read_bytes(); head = json.loads(rj)["runtime_head"]
    assert hashlib.sha256(rj).hexdigest() in r100 and head in r100 and hashlib.sha256(rj).hexdigest() not in r99
    assert all(x not in r100 for x in ("5f6556bd54175e189a5da211fdc394d8079b708b038dc06e8e2e643fa5e922fd",)), "the R99 row receipt hash is never presented as the R100 one"
    assert "30f04253f257604f79544af9b96e6342d6f7cd78" in r98 and "30f04253f257604f79544af9b96e6342d6f7cd78" not in r99      # the R98 reviewed snapshot is kept whole and apart


def test_release_identity_coherence_check_can_fail():
    t = (DOCS / "TRK-STAGE-A-R68-MANAGER-RECORDS.md").read_text()
    cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67 = _sections41(t)
    dg = " ".join(str(v) for v in D.REC["DG-18"][0].values())
    assert _coherence_problems(cur + " 84f77252", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R95 cell left in the current snapshot
    assert _coherence_problems(cur + " 559eb83f", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R97 cell left in the current snapshot
    assert _coherence_problems(cur, h97.replace("f0657738", "x"), h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R97 tuple edited away
    assert _coherence_problems(cur + " 768518d4", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R96 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96.replace("e3c4cff9", "x"), h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R96 tuple edited away  (R97)
    assert _coherence_problems(cur, h97, h96, h95.replace("ab11c2a8", "x"), h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R95 tuple edited away
    assert _coherence_problems(cur + " d946fad8", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R91 cell left in the current snapshot
    assert _coherence_problems(cur + " 1fd07ef3", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R92 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91.replace("65cc71d0", "x"), h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R91 tuple edited away
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92.replace("9acb9072", "x"), h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R92 tuple edited away
    assert _coherence_problems(cur + " fdbd04f4", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R93 cell left in the current snapshot
    assert _coherence_problems(cur + " 081d2249", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R94 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93.replace("faa95870", "x"), h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R93 tuple edited away
    assert _coherence_problems(cur, h97, h96, h95, h94.replace("3c46c2d5", "x"), h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R94 tuple edited
    assert _coherence_problems(cur + " aa787f21", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R90 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90.replace("e12ae8d7", "x"), h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R90 tuple edited away
    assert _coherence_problems(cur + " 7a7522d4", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # mixed tuple (the R72-L1 defect)
    assert _coherence_problems(cur + " e30a9d26", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R72 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg + " bbcd84ee") != []          # stale DG-18.1 cell
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67.replace("bbcd84ee", "x"), dg) != []  # R67 tuple edited away
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72.replace("e30a9d26", "x"), h67, dg) != []  # R72 tuple edited away
    assert _coherence_problems(cur + " b2d8331a", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R74 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74.replace("b2d8331a", "x"), h72, h67, dg) != []  # R74 tuple edited away
    assert _coherence_problems(cur + " 2efe9d39", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R75 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75.replace("4233def7", "x"), h74, h72, h67, dg) != []  # R75 tuple edited away
    assert _coherence_problems(cur + " c044f6d9", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R78 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78.replace("338d033b", "x"), h77, h76, h75, h74, h72, h67, dg) != []  # R78 tuple edited away
    assert _coherence_problems(cur + " 3abc0c69", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R76 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76.replace("93c3adc1", "x"), h75, h74, h72, h67, dg) != []  # R76 tuple edited away
    assert _coherence_problems(cur + " 644e0b00", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R80 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80.replace("4b7e6800", "x"), h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R80 tuple edited away
    assert _coherence_problems(cur + " c477e5f6", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R81 cell left in the current snapshot
    assert _coherence_problems(cur + " 04d2b2be", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R83 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83.replace("383f1c15", "x"), h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R83 tuple edited away
    assert _coherence_problems(cur + " 4ac45dfa", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R85 cell left in the current snapshot
    assert _coherence_problems(cur + " b0cc8474", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R88 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88.replace("37f0971f", "x"), h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R88 tuple edited away
    assert _coherence_problems(cur + " fdd1da04", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R87 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87.replace("d4185f02", "x"), h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R87 tuple edited away
    assert _coherence_problems(cur + " 6164c27a", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R86 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86.replace("1ae74de9", "x"), h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R86 tuple edited away
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85.replace("4b706668", "x"), h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R85 tuple edited away
    assert _coherence_problems(cur + " ed4b8908", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R84 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84.replace("73272a2f", "x"), h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R84 tuple edited away
    assert _coherence_problems(cur + " b25b2790", h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []          # R82 cell left in the current snapshot
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82.replace("94f8d3e7", "x"), h81, h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R82 tuple edited away
    assert _coherence_problems(cur, h97, h96, h95, h94, h93, h92, h91, h90, h89, h88, h87, h86, h85, h84, h83, h82, h81.replace("667e8b5b", "x"), h80, h79, h78, h77, h76, h75, h74, h72, h67, dg) != []  # R81 tuple edited away
