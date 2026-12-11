"""Guard-removal sweep for the R57 tagged-union exact-type family (Coder-authored, CODER_AUTHORED_EXECUTION). Runs in a TEMP COPY of the working tree, never in place. Baseline first; each mutant replaces ONE guard
(pattern must match exactly once, else PATTERN_MISSING = not executed) and the focused files must FAIL on an assertion for KILLED_ASSERTION. A surviving mutant exits non-zero.  Usage: python3 tests/trk_stage_a/mutation_sweep_r57_tagged_union.py"""
import subprocess, shutil, sys, os, tempfile
_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_tmp = tempfile.mkdtemp(prefix="r57_tag_sweep_")
for _d in ("stage_a", "tests", "tracker_component", "tracker_identity", "population", "tools"):
    if os.path.isdir(os.path.join(_root, _d)): shutil.copytree(os.path.join(_root, _d), os.path.join(_tmp, _d))
os.chdir(_tmp)
FILES=["tests/trk_stage_a/test_r57_tagged_union_exact_type_family.py","tests/trk_stage_a/test_r57_tagged_union_arity_parity.py","tests/trk_stage_a/test_r57_tagged_union_readback_callers.py","tests/trk_stage_a/test_schema_annex.py","tests/trk_stage_a/test_r27_binding.py"]
M=[
("independent._tagged exact tuple/str tag","stage_a/schema/independent.py",'if type(v) is not tuple or not v or type(v[0]) is not str: raise ValueError("tag")','if not v: raise ValueError("tag")'),
("independent._tagged ENUM set exact str","stage_a/schema/independent.py",'and type(v[1]) is str: return b"\\x01"',': return b"\\x01"'),
("independent.status effective exact tuple/str tag","stage_a/schema/independent.py",'if type(e) is not tuple or not e or type(e[0]) is not str: raise ValueError("effective")','if not e: raise ValueError("effective")'),
("independent.status effective arity","stage_a/schema/independent.py",'if e[0] == "STEP" and len(e) == 2:','if e[0] == "STEP":'),
("binding view exact tuple/str tag","stage_a/gateway/binding.py",'if type(v) is not tuple or not v or type(v[0]) is not str: raise Refusal("omission tag", code="OMISSION_MALFORMED")','if not (isinstance(v, tuple) and v): raise Refusal("omission tag", code="OMISSION_MALFORMED")'),
("binding view enum payload exact str","stage_a/gateway/binding.py",'if tag == "ENUM" and len(v) == 3 and (type(v[1]) is not str or type(v[2]) is not str): raise Refusal("omission enum payload", code="OMISSION_MALFORMED")','pass'),
("binding view omissions exact-tuple container","stage_a/gateway/binding.py",'if type(d["omissions_exclusions_reason_codes"]) is not tuple: raise Refusal("omissions container", code="OMISSION_MALFORMED")','if False: raise Refusal("omissions container", code="OMISSION_MALFORMED")'),
("producer delivered_bytes omissions exact-tuple container","stage_a/schema/objects.py",'if type(d.omissions_exclusions_reason_codes) is not tuple:','if False:'),
("producer tagged exact tuple","stage_a/schema/encoding.py",'if type(v) is not tuple or not v: raise Refusal("tagged union must be a non-empty tuple", code="BAD_TAGGED_UNION")','if not v: raise Refusal("tagged union must be a non-empty tuple", code="BAD_TAGGED_UNION")'),
("producer tagged ENUM exact-str payload","stage_a/schema/encoding.py",'if type(v[1]) is not str or type(v[2]) is not str: raise Refusal("ENUM set/symbol must be exact str", code="BAD_TAGGED_UNION")','pass'),
("producer tagged exact-str tag ENUM","stage_a/schema/encoding.py",'if type(tag) is str and tag == "ENUM" and len(v) == 3:','if tag == "ENUM" and len(v) == 3:'),
("producer tagged ENUM arity","stage_a/schema/encoding.py",'and tag == "ENUM" and len(v) == 3:','and tag == "ENUM":'),
("producer tagged REF arity","stage_a/schema/encoding.py",'tag == "REF" and len(v) == 2:','tag == "REF":'),
("producer _effective exact tuple","stage_a/schema/objects.py",'if type(e) is not tuple or not e: raise Refusal("effective_from must be a non-empty tuple", code="BAD_TAGGED_UNION")','if not e: raise Refusal("effective_from must be a non-empty tuple", code="BAD_TAGGED_UNION")'),
("producer _effective exact-str tag STEP","stage_a/schema/objects.py",'if type(tag) is str and tag == "STEP" and len(e) == 2:','if tag == "STEP" and len(e) == 2:'),
("producer _effective INTERVAL arity","stage_a/schema/objects.py",'tag == "INTERVAL" and len(e) == 3:','tag == "INTERVAL":'),
]
res=[]
for name,f,old,new in M:
    src=open(f).read()
    if src.count(old)!=1: res.append((name,"PATTERN_MISSING")); continue
    open(f,"w").write(src.replace(old,new))
    try:
        r=subprocess.run([sys.executable,"-m","pytest","-q","-x","-p","no:cacheprovider","-W","ignore",*FILES],capture_output=True,text=True,timeout=600)
        out=r.stdout
        st="SURVIVED" if r.returncode==0 else ("KILLED_ASSERTION" if (" failed" in out and "error" not in out.split("\n")[-2]) else "KILLED_OTHER/ERROR")
    finally: open(f,"w").write(src)
    res.append((name,st))
base=subprocess.run([sys.executable,"-m","pytest","-q","-p","no:cacheprovider",*FILES],capture_output=True,text=True).stdout.strip().split("\n")[-1]
print("BASELINE:",base)
for n,s in res: print(s,"|",n)

shutil.rmtree(_tmp, ignore_errors=True)
sys.exit(0 if all(r[1]=="KILLED_ASSERTION" for r in res) else 1)
