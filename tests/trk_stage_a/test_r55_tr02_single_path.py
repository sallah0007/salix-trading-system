"""R55 TR-02 (Build Plan s27 row): the quant intake adapter reuses the EXISTING Tracker lifecycle (tracker_identity + tracker_component construction gate) and defines no second registry / order / currentness path.
Static candidate evidence: it checks the adapter's imports and that it declares no registry/order-authority/currentness class of its own; it cannot prove the absence of a second path elsewhere (named limit; behavioural coverage is test_r29_intake_order / test_pipeline)."""
import ast, inspect, unittest
import stage_a.tracker.quant_intake_adapter as QA
def own_classes(src): return [n.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ClassDef)]
def imports(src):
    out = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.ImportFrom): out.add(("." * n.level) + (n.module or ""))
        if isinstance(n, ast.Import): out.update(a.name for a in n.names)
    return out
BAD = ("registry", "order", "currentness", "claimservice", "journal")
class SinglePath(unittest.TestCase):
    def test_adapter_reuses_the_existing_tracker_lifecycle_and_declares_no_second_authority_class(self):
        src = inspect.getsource(QA); self.assertTrue({"tracker_identity", "tracker_component.lookup_adapter"} <= imports(src))
        self.assertEqual([c for c in own_classes(src) if any(b in c.lower() for b in BAD)], [])
    def test_the_rule_can_fail(self):
        self.assertEqual([c for c in own_classes("class OrderRegistry: pass\nclass Ok: pass") if any(b in c.lower() for b in BAD)], ["OrderRegistry"])
        self.assertFalse({"tracker_identity"} <= imports("import json"))
if __name__ == "__main__": unittest.main()
