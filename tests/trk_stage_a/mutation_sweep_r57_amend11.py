"""R57 amendment 11 scoped mutation sweep (run ALONE, serially; it mutates source files in place and restores them byte for byte): the owner nonce and its checks, the published-origin checks, the publication hook, the RowPublication store identity, the validated coverage snapshot, the fresh-adjudication proof, the resolver-exception bound, and the structured sweep harness."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_amend11_b14_owner_publication.py", "tests/trk_stage_a/test_r57_amend11_b14_renewal.py", "tests/trk_stage_a/test_r57_amend10_b14_renewal.py"]
TH = ["tests/trk_stage_a/test_r57_amend11_sweep_harness.py", "tests/trk_stage_a/test_r57_amend10_sweep_harness.py"]
TC, RV, CO, RM, SP, RP, L2, SV, SHF = "stage_a/core/tracker_core.py", "stage_a/tracker/reverification.py", "stage_a/tracker/composition.py", "stage_a/tracker/row_maintenance.py", "stage_a/tracker/sim_publication_path.py", "stage_a/tracker/row_publication.py", "stage_a/tracker/l2_scope.py", "stage_a/tracker/stored_values.py", "tests/trk_stage_a/sweep_harness.py"
M = [
    (SP, 'self._announce("BEFORE", feature_key)', 'pass'),
    (SP, 'self._announce("AFTER", feature_key)', 'pass'),
    (CO, 'if "ROWS" in self._core.required_coverage(k): self._core.request_reverification(k, "ROW_PUBLISHED")', 'pass'),
    (CO, 'if _sh is not None: _sh(path, self._on_publication)', 'pass'),
    (RM, 'return None if g[0].decode("ascii", "replace") == n else "BINDING_STORE_NOT_THE_OWNER"', 'return None'),
    (RM, 'if g is None: return "BINDING_OWNER_UNVERIFIABLE"', 'if g is None: return None'),
    (RM, 'except Exception: return "BINDING_OWNER_UNVERIFIABLE"\n    if g is None', 'except Exception: return None\n    if g is None'),
    (RM, 'od = owner_defect(core, fk.key(), getattr(b, "store", None) if not isinstance(b, RowBinding) else b.store)', 'od = None'),
    (RV, 'if od: raise Refusal(feature_key.key(), code=od)', 'pass'),
    (CO, 'if od: raise Refusal(key, code="COMPOSITION_RECOVERY_" + od)', 'pass'),
    (SV, 'binding_defect(b, sub, core)', 'binding_defect(b, sub)'),
    (CO, 'if why: raise Refusal(fk.key(), code="COMPOSITION_PUBLISHED_ROW_ORIGIN_NOT_OWNER_ACCEPTED:" + why)', 'pass'),
    (RM, 'if not isinstance(h, str) or h not in exp: out[h if isinstance(h, str) else "?"] = ("FAIL", "PUBLISHED_ROW_NOT_ACCEPTED_BY_THE_OWNING_JOURNAL")', 'if False: pass'),
    (RM, 'elif exp.meta.get(h) != (o.get("row_accepted_seq"), o.get("row_accepted_hash")): out[h] = ("FAIL", "PUBLISHED_ROW_ORIGIN_DIFFERS_FROM_THE_OWNING_ACCEPTANCE")', 'elif False: pass'),
    (RM, 'elif exp.meta.get(h) != (o.get("row_accepted_seq"), o.get("row_accepted_hash")): bad[h] =', 'elif False: bad[h] ='),
    (RM, 'except Exception: return non("UNAVAILABLE", "PUBLISHED_ROW_ORIGINS_UNREADABLE_HELD")', 'except Exception: pubo = []'),
    (RP, 'if getattr(rows, "_s", store) is not store: raise Refusal("rows"', 'if False: raise Refusal("rows"'),
    (RP, 'if getattr(path, "_st", store) is not store: raise Refusal("path"', 'if False: raise Refusal("path"'),
    (RP, 'if getattr(self._js.journal(RA.row_namespace(row)), "_s", self._st) is not self._st: raise', 'if False: raise'),
    (TC, 'if type(covers) not in (tuple, list, set, frozenset): raise Refusal(type(covers).__name__, code="COVERAGE_CLAIM_INVALID")', 'covers = tuple(covers)'),
    (TC, 'if not all(type(x) is str and x in cls.COVER_VOCAB for x in c): raise', 'if False: raise'),
    (TC, 'c = frozenset(tuple(covers))', 'c = frozenset(covers)'),
    (TC, '**({} if cov is None else {"covers": sorted(cov)})', '**({} if covers is None else {"covers": sorted(covers)})'),
    (TC, 'and not self._exemption_proven(st, subject, version, token, l2_basis, result_digest): raise', 'and False: raise'),
    (TC, 'return (type(proof) is Adjudication and issued(proof) and proof.evaluation == digest and token is not None and', 'return (issued(proof) and proof.evaluation == digest and token is not None and'),
    (TC, 'and (proof.scope_ref, proof.contract_ref) == st["l2app"].get(subject) and proof.state == "NOT_REQUIRED_ADMITTED")', 'and True)'),
    (TC, '(proof.subject, proof.version, proof.token) == (subject, version, token)', '(proof.subject, proof.version) == (subject, version)'),
    (TC, 'return set(st["cov"].get(subject, ())) <= cls._expand(covers, trust_exemption)', 'return set(st["cov"].get(subject, ())) <= cls._expand(covers, True)'),
    (L2, 'if self._mint is not _MINT: raise Refusal("adjudication"', 'if False: raise Refusal("adjudication"'),
    (L2, 'except Exception: return "UNAVAILABLE", "L2_SCOPE_RESOLVER_ERROR"', 'except ZeroDivisionError: return "UNAVAILABLE", "L2_SCOPE_RESOLVER_ERROR"'),
]
MH = [
    (SHF, 'if len(set(ids)) != len(ids): return dict(base, kind="INVALID", why="DUPLICATE_TEST_IDENTITY")', 'pass'),
    (SHF, 'if not (isinstance(cn, str) and cn and isinstance(nm, str) and nm): return', 'if False: return'),
    (SHF, 'if "UNKNOWN" in types: return dict(base, kind="INVALID"', 'if False: return dict(base, kind="INVALID"'),
    (SHF, 'if from_e is not None and from_t is not None and from_e != from_t: return "UNKNOWN"', 'pass'),
    (SHF, 'if from_e is None and from_t is None: return "UNKNOWN"', 'if from_e is None and from_t is None: return "AssertionError"'),
    (SHF, 'if bad and sk: return dict(empty, kind="INVALID"', 'if False: return dict(empty, kind="INVALID"'),
    (SHF, 'tid = (cn, nm); ids.append(tid)', 'tid = cn + "::" + nm; ids.append(tid)'),
    (SHF, 'types += [_etype(c) for c in bad]', 'types += [_etype(bad[0])]'),
    (SHF, 'if any(t in INFRA for t in types) or errors:', 'if errors:'),
]
# DOCUMENTED SURVIVORS (EQUIVALENT mutants, not missing tests): (a) dropping `type(proof) is Adjudication and` from `_exemption_proven` (amendment 12: `issued(proof)` already implies the type, since only the judge registers its own objects); (b) `frozenset(tuple(covers))` -> `frozenset(covers)`: the snapshot is only reached for an EXACT tuple/list/set/frozenset (type check above), for which one iteration is the same either way; a generator or other iterable is refused before this line.
def main():
    a = SH.sweep(M, T, label="amend11-runtime"); b = SH.sweep(MH, TH, label="amend11-harness"); return max(a, b)
if __name__ == "__main__": sys.exit(main())
