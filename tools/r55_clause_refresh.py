"""R55 clause-row refresh: verifies, per R42 clause row, that cited owning-code paths and test stems exist in the
current tree and lists commits touching them since the R42 document. Existence/recency only; NOT a semantic source
reading and NOT a gate. Usage: python tools/r55_clause_refresh.py > docs/closeout/TRK-STAGE-A-R55-CLAUSE-REFRESH.md"""
import re,subprocess,glob,os
R42="docs/closeout/TRK-STAGE-A-R42-CLAUSE-STATUS.md"
def sh(*a): return subprocess.run(a,capture_output=True,text=True).stdout
base=sh("git","log","-1","--format=%H","--",R42).strip()
files=[f for f in glob.glob("**/*.py",recursive=True) if not f.startswith((".git","node_modules"))]
def resolve(tok):
    tok=tok.strip().strip("`")
    tok=re.split(r"[.:]",tok)[0] if "/" not in tok else tok
    t=tok.replace("/","/")
    hits=[f for f in files if f.endswith("/"+t+".py") or f==t+".py" or f.endswith(t+".py") or (os.path.isdir("stage_a/"+t) and f.startswith("stage_a/"+t+"/"))]
    return hits
rows=[l for l in open(R42) if re.match(r"\| (B\d\d|D\d+'?|A07-\d|TR-\d\d) \|",l)]
print("# R55 clause-row refresh (existence + recency only)\n")
print("DERIVATION_CLASS = INDEPENDENTLY_DERIVED (tree facts only). EXACT_INPUTS = %s at %s and the current tree. METHOD = for each row, resolve cited code tokens/test stems to files, count commits since the R42 doc commit. This is NOT a semantic re-reading of source clauses; row classes are carried from R42 unless a later section says otherwise. REPRODUCIBLE_BY_MANAGER = YES.\n"%(R42,base[:10]))
print("| Row | code tokens resolved | tests resolved | commits since R42 on resolved files | flag | commit subjects (up to 4) |\n|---|---|---|---|---|---|")
for l in rows:
    c=[x.strip() for x in l.strip().strip("|").split("|")]
    row=c[0]; code=c[2] if len(c)>2 else ""; tests=c[4] if len(c)>4 else ""
    ctoks=[t for t in re.split(r"[;,]| \(| / ",code) if re.search(r"[a-z_]{4,}",t) and "decision" not in t]
    ttoks=[t.strip() for t in re.split(r"[;,]",tests) if t.strip().startswith("test_")]
    cf=sorted({h for t in ctoks for h in resolve(t.split()[0])}) if ctoks else []
    tf=sorted({h for t in ttoks for h in glob.glob("tests/**/"+t.split()[0]+".py",recursive=True)})
    n=0
    for f in cf+tf:
        n+=len(sh("git","log","--oneline",base+"..HEAD","--",f).split("\n"))-1
    flag=[]
    if ttoks and len(tf)<len(ttoks): flag.append("TEST_STEM_NOT_FOUND")
    if cf and n==0: flag.append("unchanged")
    if n>0: flag.append("CHANGED_REREAD_ROW")
    if not cf and not tf: flag.append("no code/test cited (source-owner/Owner input row)")
    subs=[]
    for f in cf+tf:
        for ln in sh("git","log","--format=%s",base+"..HEAD","--",f).split("\n"):
            if ln and ln not in subs: subs.append(ln)
    print("| %s | %d | %d/%d | %d | %s | %s |"%(row,len(cf),len(tf),len(ttoks),n,"; ".join(flag),"; ".join(x[:70] for x in subs[:4]).replace("|","/")))
