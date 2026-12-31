"""Run mock.luau against the real water probe scripts under luau.exe.

    python mock.py [path to luau.exe]
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# luau.exe from https://github.com/luau-lang/luau/releases: on PATH, in $LUAU, or the first argument
LUAU = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("LUAU", shutil.which("luau") or "luau.exe"))
render = (HERE / "water_probe_render.luau").read_text(encoding="utf-8")
step = (HERE / "water_probe.luau").read_text(encoding="utf-8")
mock = (HERE / "mock.luau").read_text(encoding="utf-8")
assert "]=]" not in render and "]=]" not in step
text = f"RENDER_SRC = [=[\n{render}\n]=]\nSTEP_SRC = [=[\n{step}\n]=]\n{mock}"
out = HERE.parents[1] / "build" / "water_probe_mock_run.luau"
out.parent.mkdir(exist_ok=True)
out.write_text(text, encoding="utf-8")
r = subprocess.run([str(LUAU), str(out)], capture_output=True, text=True)
print(r.stdout.strip())
if r.returncode or r.stderr.strip() or "ALL PASS" not in r.stdout:
    print("STDERR:", r.stderr.strip()[:1500])
    sys.exit(r.returncode or 1)
