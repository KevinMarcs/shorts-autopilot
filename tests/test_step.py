"""Self-check do step.py — sem rede. Roda: python test_step.py"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
STEP = ROOT / "engine" / "runner" / "step.py"


def run(*extra):
    return subprocess.run([sys.executable, str(STEP), *extra], capture_output=True, text=True)


def demo():
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "a.txt", Path(tmp) / "b.txt"
        a.write_text("x")
        touch_b = [sys.executable, "-c", f"open(r'{b}','w').write('y')"]

        # sem trava: roda sempre
        r = run("--out", str(b), "--", *touch_b)
        assert r.returncode == 0 and b.exists(), r

        # com trava, saída mais nova que entrada: pula
        r = run("--skip-if-fresh", "--in", str(a), "--out", str(b), "--", sys.executable, "-c", "raise SystemExit(9)")
        assert r.returncode == 0 and "pulado" in r.stdout, r

        # entrada atualizada depois da saída: roda de novo (e propaga exit code)
        time.sleep(0.05)
        a.write_text("xx")
        os.utime(a, None)
        r = run("--skip-if-fresh", "--in", str(a), "--out", str(b), "--", sys.executable, "-c", "raise SystemExit(9)")
        assert r.returncode == 9, r

        # saída inexistente: roda
        r = run("--skip-if-fresh", "--in", str(a), "--out", str(Path(tmp) / "nao.txt"), "--", sys.executable, "-c", "raise SystemExit(3)")
        assert r.returncode == 3, r
    print("OK — step.py pula só quando a saída existe e é mais nova que a entrada")


if __name__ == "__main__":
    demo()
