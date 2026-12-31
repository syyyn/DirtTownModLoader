"""Follow a water probe run (5 or later) live for N seconds from the host's PC: prints each start, edit and nudge line from both
games as it appears, every sudden change in the guest's readings, and every 30 s the latest reading of each.

    python follow.py RUN [seconds]      (RUN: 5, 6, ...)

Set DT_GUEST_LOG to the guest's mods\\modloader.log over the network.
"""
import os
import re
import sys
import time
from pathlib import Path

from uncached import read_uncached

HOST = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Dirt Town\mods\modloader.log")
GUEST = os.environ.get("DT_GUEST_LOG", r"\\GUEST-PC\DirtTown\mods\modloader.log")
RUN = sys.argv[1] if len(sys.argv) > 1 else "6"
TAG = f"water_probe{RUN}:"
EVENT = re.compile(TAG + r" \S+ (start|late|edit)|in a session: changes|stopped|attempt to|fault")
READ = re.compile(TAG + r" guest tick=\d+ t=([\d.]+) me \S+ \S+ (.*)")
PAIR = re.compile(r"(\w+)=([-\d.]+)")


def text(label):
    try:
        if label == "guest":
            return read_uncached(GUEST).decode("utf-8", "replace").splitlines()
        return HOST.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as e:
        return [f"(cannot read: {e})"]


def main():
    end = time.time() + (float(sys.argv[2]) if len(sys.argv) > 2 else 210)
    seen = {"host": set(), "guest": set()}
    jumps = set()
    last = 0.0
    while True:
        status = time.time() - last >= 30
        for label in ("host", "guest"):
            lines = text(label)
            start = max((i for i, l in enumerate(lines) if l.startswith("Dirt Town Mod Loader")), default=0)
            lines = lines[start:]
            for l in lines:
                if EVENT.search(l) and l not in seen[label]:
                    seen[label].add(l)
                    print(f"{time.strftime('%H:%M:%S')} {label}: {l[:180]}", flush=True)
            if label == "guest":
                rows = [(float(m.group(1)), dict((k, float(v)) for k, v in PAIR.findall(m.group(2)))) for m in map(READ.search, lines) if m]
                for (t0, a), (t1, b) in zip(rows, rows[1:]):
                    for s, y in b.items():
                        x = a.get(s)
                        if x is None:
                            continue
                        if ((x < 0.001 and y > 0.005) or (x > 0.005 and y < 0.3 * x)) and (t1, s) not in jumps:
                            jumps.add((t1, s))
                            print(f"{time.strftime('%H:%M:%S')} guest JUMP t={t1:.0f} {s} {x:.4f} -> {y:.4f}", flush=True)
            if status:
                reads = [l for l in lines if f"{TAG} {label} tick=" in l]
                print(f"{time.strftime('%H:%M:%S')} {label}: {len(reads)} readings, last: "
                      f"{reads[-1][reads[-1].index('t='):][:150] if reads else '-'}", flush=True)
        if status:
            last = time.time()
        if time.time() >= end:
            break
        time.sleep(5)


if __name__ == "__main__":
    main()
