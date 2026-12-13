"""R57 TR-06/D8 scoped mutation sweep for the lineage recheck after a supplied no-quant classification (run ALONE, serially, in an isolated clean copy; it mutates source files in place and restores them byte for byte). SIMULATION; synthetic."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_classification_source_port.py", "tests/trk_stage_a/test_r57_tr06_lineage_recheck_review.py"]
PL = "stage_a/tracker/pipeline.py"
M = [
    (PL, '                    conflict = self._no_quant_lineage_conflict(pkg, adm, lineage)\n                    if conflict is not None:\n                        return conflict\n                    self._emit("NO_QUANT_FEATURE"', '                    self._emit("NO_QUANT_FEATURE"'),
    (PL, '                    if self._lineage_malformed(lineage):', '                    if False:'),
    (PL, '            if self._lineage_malformed(lineage):          # TR-06 review', '            if False:          # TR-06 review'),
    (PL, 'return type(lineage) not in (list, tuple) or not all(', 'return False or not all('),
    (PL, 'or not all(type(reason) is str for reason in lineage)', 'or False'),
    (PL, 'return type(lineage) not in (list, tuple) or', 'return type(lineage) is not list or'),
    (PL, '                    except Exception:\n                        lineage = None', '                    except ZeroDivisionError:\n                        lineage = None'),
    (PL, '                        lineage = self._claims.lineage(pkg.order_id, pkg.request_id)\n                    except', '                        lineage = self._claims.lineage(pkg.order_id, "")\n                    except'),
    (PL, '                        lineage = self._claims.lineage(pkg.order_id, pkg.request_id)\n                    except', '                        lineage = self._claims.lineage("", pkg.request_id)\n                    except'),
    (PL, '        if lineage:\n            return self._reject(', '        if False:\n            return self._reject('),
    (PL, '"NO_QUANT_FLAG_CONTRADICTS_GOVERNED_LINEAGE:" + ",".join(lineage))\n            ])', '"NO_QUANT_FLAG_CONTRADICTS_GOVERNED_LINEAGE:")\n            ])'),
    (PL, '                    self._emit("CLASSIFICATION_UNRESOLVED_HELD", attempt=pkg.attempt_id)\n                        return Outcome("CLASSIFICATION", CLASSIFICATION_UNRESOLVED, admission=adm,\n                                       failures=[("CLASSIFICATION", "CLASSIFICATION_LINEAGE_RECHECK_UNAVAILABLE")])', '                    self._emit("CLASSIFICATION_UNRESOLVED_HELD", attempt=pkg.attempt_id)\n                        return Outcome("CLASSIFICATION", NO_QUANT_FEATURE, admission=adm,\n                                       failures=[("CLASSIFICATION", "CLASSIFICATION_LINEAGE_RECHECK_UNAVAILABLE")])'),
    (PL, 'return Outcome("CLASSIFICATION", NO_QUANT_FEATURE, admission=adm, simulation=False, classification_source_ref=ref)', 'return Outcome("CLASSIFICATION", NO_QUANT_FEATURE, admission=adm, simulation=False, classification_source_ref=None)'),
]
def main(): return SH.sweep(M, T, label="tr06-recheck")
if __name__ == "__main__": sys.exit(main())
