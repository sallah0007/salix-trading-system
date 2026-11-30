"""R55 TR-01 (Build Plan s27 row): zero runtime model-name branches in the generic execution path. The pre-existing static test (test_expression) scanned only evaluator.py and only for identity attributes/subscripts anywhere;
this adds (a) the stateful materializer (the other TR-01 owner), (b) a branch-condition rule: no If/IfExp/While/Match/Compare/comprehension-filter condition may read feature_id/feature_version/instrument/timeframe/model/model_id, and
(c) every string literal compared in a branch condition must be a governed opcode name or a node-kind token. Identity fields may still KEY/STAMP records (FeatureKey, record fields): that is identity, not dispatch.
Candidate static evidence only: it cannot see dynamic dispatch through getattr/dict-of-callables keyed by identity (named limit)."""
import ast, inspect, unittest
import stage_a.composer.expression.evaluator as EV
import stage_a.tracker.materialization.stateful_materializer as MM
from stage_a.composer.expression.opcodes import OPCODES
BANNED = {"feature_id", "feature_version", "instrument", "timeframe", "model", "model_id", "model_name"}; KINDS = {"input", "const", "select"}
def _reads_banned(n):
    for x in ast.walk(n):
        if isinstance(x, ast.Attribute) and x.attr in BANNED: return x.attr
        if isinstance(x, ast.Subscript) and isinstance(x.slice, ast.Constant) and x.slice.value in BANNED: return x.slice.value
        if isinstance(x, ast.Name) and x.id in BANNED: return x.id
def violations(src):
    out = []
    for n in ast.walk(ast.parse(src)):
        tests = [n.test] if isinstance(n, (ast.If, ast.IfExp, ast.While)) else [n.subject] + [g for c in n.cases for g in ([c.guard] if c.guard else [])] if isinstance(n, ast.Match) else [i for i in n.ifs] if isinstance(n, ast.comprehension) else [n] if isinstance(n, ast.Compare) else []
        for t in tests:
            b = _reads_banned(t)
            if b: out.append((getattr(t, "lineno", 0), "BRANCH_READS_" + b))
        if isinstance(n, ast.Compare):
            for c in [n.left] + n.comparators:
                if isinstance(c, ast.Constant) and isinstance(c.value, str) and c.value not in OPCODES and c.value not in KINDS: out.append((n.lineno, "BRANCH_COMPARES_NON_OPCODE_LITERAL:" + c.value))
    return out
class NoModelDispatch(unittest.TestCase):
    def test_both_generic_execution_owners_are_clean(self):
        for m in (EV, MM): self.assertEqual(violations(inspect.getsource(m)), [], m.__name__)
    def test_the_rule_can_fail_on_each_dispatch_shape(self):
        for bad in ("def f(m, x):\n    if m.feature_id == 'momentum': return 1\n", "def f(m, x):\n    return 1 if m.instrument == 'XAUUSD' else 2\n", "def f(op):\n    if op == 'momentum_v1': return 1\n",
                    "def f(m):\n    return [a for a in m.xs if m.timeframe]\n", "def f(m):\n    match m.feature_id:\n        case 'a': return 1\n"):
            self.assertTrue(violations(bad), bad)
        self.assertEqual(violations("def f(m, op):\n    k = (m.instrument, m.feature_id)\n    return op == 'add'\n"), [])      # identity may key/stamp; an opcode literal is allowed
    def test_opcode_vocabulary_is_nonempty_so_the_literal_rule_is_not_vacuous(self): self.assertTrue(OPCODES and "add" in OPCODES)
if __name__ == "__main__": unittest.main()
