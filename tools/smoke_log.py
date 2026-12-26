#!/usr/bin/env python
"""Start the game's exe once in a throwaway folder with the freshly built version.dll and print the loader log.

Same sandbox as tests/game_start.py (copies, isolated APPDATA, `dirttown.exe --version`): nothing in the real game
folder or profile is touched. Prints the whole modloader.log for the 'all' configuration (spawner, extended Luau,
developer tools on), then the lines that say a scan or table was not what was expected.

  python tools/smoke_log.py [--exe <dirttown.exe>] [--config default|all|script|...]
"""
import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
build = root / 'build' / 'v4'
CONFIGS = {'default': '', 'all': 'spawner = true\nextended luau = true\nmodder mode = true',
           'script': 'spawner = false\nextended luau = true'}

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--exe', type=Path, default=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Dirt Town\dirttown.exe'))
ap.add_argument('--config', choices=sorted(CONFIGS), default='all')
a = ap.parse_args()
game = a.exe.parent
with tempfile.TemporaryDirectory(dir=build, prefix='smoke-') as tmp:
    t = Path(tmp)
    shutil.copyfile(game / 'steam_api64.dll', t / 'steam_api64.dll')
    shutil.copyfile(a.exe, t / 'dirttown.exe')
    shutil.copyfile(build / 'version.dll', t / 'version.dll')
    (t / 'profile/Dirt Town/123/mods').mkdir(parents=True)
    (t / 'profile/Dirt Town/123/sites').mkdir()
    (t / 'mod_configs').mkdir()
    (t / 'mod_configs/mod_loader.ini').write_text(CONFIGS[a.config])
    r = subprocess.run([t / 'dirttown.exe', '--version'], cwd=t, capture_output=True, timeout=25,
                       env={**os.environ, 'APPDATA': str(t / 'profile'), 'LOCALAPPDATA': str(t / 'local')})
    log = (t / 'mods/modloader.log').read_text(encoding='utf-8', errors='replace')
    print('exit code', r.returncode)
    print(log)
    print('---- lines that report a problem')
    for line in log.splitlines():
        if any(k in line for k in ('not what was expected', 'NOT found', 'NOT all found', 'not found', 'unavailable', 'Unsupported',
                                   'not verified', 'CRASH', 'off', ' no ')) and 'F10 menu off' not in line:
            print(line)
