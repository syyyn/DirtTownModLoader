"""Follow a water probe run 4 live for N seconds: prints each new plan, edit and skip line from both games, and every
30 s the latest reading of each.

    python follow4.py [seconds]
"""
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # uncached.py
from uncached import read_uncached  # noqa: E402

HOST = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Dirt Town\mods\modloader.log")
# the guest's game folder over the network: set DT_GUEST_LOG to its mods\modloader.log
GUEST = Path(os.environ.get("DT_GUEST_LOG", r"\\GUEST-PC\DirtTown\mods\modloader.log"))
EVENT = re.compile(r"water_probe4: \S+ (plan|edit|G edit)|water probe ON|stopped|attempt to|fault")
READ = re.compile(r"water_probe4: \S+ tick=")


def lines(path):
    # the guest's file is read past this PC's SMB cache, which otherwise serves a stale copy
    tmp = Path(tempfile.gettempdir()) / ("follow4_" + path.name + ("_g" if path is GUEST else "_h"))
    try:
        if path is GUEST:
            return read_uncached(str(path)).decode("utf-8", "replace").splitlines()
        shutil.copyfile(path, tmp)
        return tmp.read_text(encoding="utf-8", errors="replace").replace("\x00", "").splitlines()
    except OSError as e:
        return [f"(cannot read: {e})"]


def main():
    end = time.time() + (float(sys.argv[1]) if len(sys.argv) > 1 else 180)
    seen = {"host": set(), "guest": set()}
    last_status = 0
    while True:
        for label, path in (("host", HOST), ("guest", GUEST)):
            text = lines(path)
            start = max((i for i, l in enumerate(text) if l.startswith("Dirt Town Mod Loader")), default=0)
            text = text[start:]
            for l in text:
                if EVENT.search(l) and l not in seen[label]:
                    seen[label].add(l)
                    print(f"{time.strftime('%H:%M:%S')} {label}: {l[:200]}", flush=True)
            if time.time() - last_status >= 30:
                reads = [l for l in text if READ.search(l)]
                print(f"{time.strftime('%H:%M:%S')} {label}: {len(reads)} readings, last: "
                      f"{reads[-1][reads[-1].index('water_probe4:') + 14:][:160] if reads else '-'}", flush=True)
        if time.time() - last_status >= 30:
            last_status = time.time()
        if time.time() >= end:
            break
        time.sleep(5)


if __name__ == "__main__":
    main()
