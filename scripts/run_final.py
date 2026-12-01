"""Portable reproduction from bundled official/derived inputs; no archive raw or RQ1 rerun."""
import argparse, csv, hashlib, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify():
    with (ROOT/"PUBLIC_SHA256.csv").open(encoding="utf8") as f:
        rows=list(csv.DictReader(f))
    if not rows:raise SystemExit("Empty public manifest")
    for r in rows:
        p=ROOT/r["path"]
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=r["sha256"]:
            raise SystemExit("Integrity failure: "+r["path"])
    print("Public manifest verified:",len(rows),"files")
def main():
    p=argparse.ArgumentParser();p.add_argument("--recompute",action="store_true");p.add_argument("--verify-only",action="store_true");a=p.parse_args()
    os.environ.setdefault("MPLCONFIGDIR",str(ROOT/".cache/matplotlib"))
    verify()
    if a.recompute:
        for name in ["final_descriptive.py","final_rq23.py","rq23_supplement.py","build_research_report.py"]:
            subprocess.run([sys.executable,"-B","-X","utf8",str(ROOT/"scripts"/name)],cwd=ROOT,check=True)
        verify()
    if not a.verify_only:
        subprocess.run([sys.executable,"-B",str(ROOT/"scripts/build_site.py"),"--out",str(ROOT/"dist")],cwd=ROOT,check=True)
    print("Portable aggregate-layer study verified; original archive/record audit is outside this package.")
if __name__=="__main__":main()
