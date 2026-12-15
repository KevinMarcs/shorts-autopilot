"""Runs every tests/test_*.py script (each is a plain script that exits non-zero on failure).
Usage: python tests/run_all.py
"""
import subprocess
import sys
from pathlib import Path

here = Path(__file__).parent
failed = []
for f in sorted(here.glob("test_*.py")):
    r = subprocess.run([sys.executable, str(f)], capture_output=True, text=True)
    print(("PASS " if r.returncode == 0 else "FAIL ") + f.name)
    if r.returncode:
        failed.append(f.name)
        print(r.stdout[-800:], r.stderr[-1500:])
print(f"{len(list(here.glob('test_*.py'))) - len(failed)} passed, {len(failed)} failed")
sys.exit(1 if failed else 0)
