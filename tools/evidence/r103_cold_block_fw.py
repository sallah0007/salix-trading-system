import sys, importlib.abc, runpy
import os; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [ROOT]
class B(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path, target=None):
        if name == "stage_a.fw" or name.startswith("stage_a.fw."): raise ImportError("BLOCKED:" + name)
sys.meta_path.insert(0, B()); sys.argv = ["r103_trace.py", "order-standalone-cold"]; runpy.run_path(ROOT + "/tools/r103_trace.py", run_name="__main__")
