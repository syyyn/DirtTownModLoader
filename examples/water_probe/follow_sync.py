"""Follow the host-to-guest water sync test live from the host's PC for N seconds.

    python follow_sync.py [seconds]

Prints the loader's water sync lines and each test event as they appear, and every 5 s the latest A and B reading
on each game. Set DT_GUEST_LOG to the guest's mods\\modloader.log over the network.
"""
import os
import re
import sys
import time
from pathlib import Path

from uncached import read_uncached

HOST = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Dirt Town\mods\modloader.log")
GUEST = os.environ.get("DT_GUEST_LOG", r"\\GUEST-PC\DirtTown\mods\modloader.log")
EVENT = re.compile(r"water sync|water_sync_test: \S+ (spots|add)|add_water|remove_water|fault|stopped|attempt to")
READ = re.compile(r"water_sync_test: (\S+) t=([\d.]+) A=(\S+) B=(\S+)")


def lines(label):
    try:
        if label == "guest":
            text = read_uncached(GUEST).decode("utf-8", "replace")
        else:
            text = HOST.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return [f"(cannot read: {e})"]
    out = text.splitlines()
    start = max((i for i, l in enumerate(out) if l.startswith("Dirt Town Mod Loader")), default=0)
    return out[start:]


def main():
    end = time.time() + (float(sys.argv[1]) if len(sys.argv) > 1 else 70)
    seen = {"host": set(), "guest": set()}
    last = 0.0
    while True:
        status = time.time() - last >= 5
        for label in ("host", "guest"):
            ls = lines(label)
            for l in ls:
                if EVENT.search(l) and l not in seen[label]:
                    seen[label].add(l)
                    print(f"{time.strftime('%H:%M:%S')} {label}: {l[:200]}", flush=True)
            if status:
                r = [m for m in map(READ.search, ls) if m]
                print(f"{time.strftime('%H:%M:%S')} {label}: " + (f"t={r[-1].group(2)} A={r[-1].group(3)} B={r[-1].group(4)}" if r else "no readings"), flush=True)
        if status:
            last = time.time()
        if time.time() >= end:
            break
        time.sleep(1)


if __name__ == "__main__":
    main()
