"""Imports every engine module (no API calls). Usage: python tests/check_imports.py"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine" / "lib"))
files = sorted((ROOT / "engine" / "stages").glob("*/*.py")) + sorted((ROOT / "engine" / "runner").glob("*.py"))
for i, f in enumerate(files):
    spec = importlib.util.spec_from_file_location(f"mod{i}", f)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
print(f"imported {len(files)} modules")
