"""One status snapshot of a water probe run 3 session: both games' loader logs (host local, guest over the share).

    python watch.py [host modloader.log] [guest modloader.log]

Prints, for each game: when the log was last written, the loader start lines that matter, every edit and late-start
line, problems (stopped scripts, faults, refusals), and the last reading.
"""
import os
import re
import sys
import time
from pathlib import Path

HOST = Path(sys.argv[1] if len(sys.argv) > 1 else r"C:\Program Files (x86)\Steam\steamapps\common\Dirt Town\mods\modloader.log")
# the UNC path: over the mapped drive S: this PC served a stale cached copy of the guest's log (zeros past 2.5 KB)
GUEST = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(os.environ.get("DT_GUEST_LOG", r"\\GUEST-PC\DirtTown\mods\modloader.log"))
KEY = re.compile(r"Mod Loader \d|water probe ON|terrain water: set depth|official: .*stats_test")
EVENT = re.compile(r"water_probe3: \S+ (start|late start|edit|not the host|this loader)")
BAD = re.compile(r"stopped|fault|refused|not done|off in a session|attempt to|error", re.I)
READ = re.compile(r"water_probe3: \S+ t=")

for label, path in (("HOST", HOST), ("GUEST", GUEST)):
    print(f"===== {label} {path}")
    try:
        text = path.read_text(encoding="utf-8", errors="replace").splitlines()
        age = time.time() - path.stat().st_mtime
    except OSError as e:
        print("  cannot read:", e)
        continue
    print(f"  {len(text)} lines, last written {age:.0f} s ago")
    reads = [l for l in text if READ.search(l)]
    for l in text:
        if KEY.search(l) or EVENT.search(l) or (BAD.search(l) and "water" in l.lower()):
            print("  " + l[:220])
    if reads:
        print(f"  {len(reads)} readings, last: {reads[-1][reads[-1].index('water_probe3:'):][:220]}")
