"""Verify every branch through the restored engine, on scratch copies.

Usage: python3 scripts/history-verify.py RESTORED [quick|deep|replay] > ledger.tsv
Requires the release build made by history-benchmark.sh.
Quick audits every branch tip. Deep audits all graphs, replaying histories
with just one tip. Replay checks the full edit history behind every tip.
"""
import concurrent.futures
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

def run(root, level):
    deps = root/"benchmark/zero/target/release/deps"
    lib, = deps.glob("libknotrail-*.rlib")
    source = Path(__file__).with_suffix('.rs')
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/"verify"
        subprocess.run(["rustc","--edition=2021","-O","-L",f"dependency={deps}",
                        "--extern",f"knotrail={lib}",source,"-o",exe],check=True)
        def check(db):
            with tempfile.TemporaryDirectory(dir=tmp) as folder:
                copy = Path(folder)/db.name
                for p in db.parent.glob(db.name+"*"):
                    shutil.copyfile(p,Path(folder)/p.name)
                row = subprocess.check_output([exe,copy,level],text=True).split()
                return [str(db.relative_to(root)),*row]
        files = sorted((root/"work").rglob("*.knotrail"))
        assert files and not (root/"work/for-converter").exists()
        print("file\tpacks\tbranches\ttips\tcommits",flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.getenv('JOBS','2'))) as pool:
            for columns in pool.map(check,files):
                print(*columns,sep="\t",flush=True)

if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(),sys.argv[2] if len(sys.argv)>2 else "quick")
