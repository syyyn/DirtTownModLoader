"""Water probe run 4: when does a host-only water edit reach a guest, and what happens to a guest-only one?

    python compare4.py HOST_modloader.log GUEST_modloader.log [HOST game run.*.log]

Lines: `water_probe4: <host|guest> tick=N t=S P1=.. P2=.. G=.. M=.. Q=..`, one a second on each game, with the game's
site clock (`world.tick()`). The host's game log gives its autosave ticks (`save: wrote ... at tick N`).
For each spot it finds the guest's first wet reading, then the host tick at which the host read the same depth (the
water decays steadily, so the value dates the copy the guest received), and prints the delay from the host's edit and
from the autosave before it.
"""
import re
import sys
from pathlib import Path

READ = re.compile(r"water_probe4: (host|guest) tick=(\d+) t=([\d.]+) P1=(\S+) P2=(\S+) G=(\S+) M=(\S+) Q=(\S+)")
EDIT = re.compile(r"water_probe4: (host|guest) edit add (\w+) tick=(\d+)")
NOTE = re.compile(r"water_probe4: (host|guest) (plan|G edit skipped).*")
SAVE = re.compile(r"save: wrote .* at tick (\d+)")
SPOTS = ["P1", "P2", "G", "M", "Q"]
WET = 0.0005


def read(path):
    rows, edits, notes = [], {}, []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = READ.search(line)
        if m:
            vals = [None if v == "nil" else float(v) for v in m.groups()[3:]]
            rows.append({"tick": int(m.group(2)), "t": float(m.group(3)), **dict(zip(SPOTS, vals))})
            continue
        m = EDIT.search(line)
        if m:
            edits[m.group(2)] = int(m.group(3))
            continue
        m = NOTE.search(line)
        if m:
            notes.append(m.group(0))
    return rows, edits, notes


def date_on_host(H, spot, value, after):
    """The host tick, after `after`, at which the host's reading at `spot` was nearest `value`."""
    cands = [r for r in H if r["tick"] >= after and r[spot] is not None]
    if not cands:
        return None
    best = min(cands, key=lambda r: abs(r[spot] - value))
    return best["tick"], best[spot]


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    H, he, hn = read(sys.argv[1])
    G, ge, gn = read(sys.argv[2])
    saves = []
    if len(sys.argv) > 3:
        saves = [int(m.group(1)) for m in SAVE.finditer(Path(sys.argv[3]).read_text(encoding="utf-8", errors="replace"))]
    print(f"host: {len(H)} readings, ticks {H[0]['tick'] if H else '-'} to {H[-1]['tick'] if H else '-'}; edits {he}")
    print(f"guest: {len(G)} readings, ticks {G[0]['tick'] if G else '-'} to {G[-1]['tick'] if G else '-'}; edits {ge}")
    print(f"host saves at ticks: {saves or 'not given'}")
    for n in hn + gn:
        print("  ", n)
    if not H or not G:
        sys.exit("one of the logs has no water_probe4 readings")
    # does the guest's site clock follow the host's? compare the ticks of readings made at the same moment is not
    # possible without wall time, so print the two ranges and the guest's tick at its first reading
    print(f"first readings: host tick {H[0]['tick']} t {H[0]['t']}, guest tick {G[0]['tick']} t {G[0]['t']}")
    print()
    for spot in ("P1", "P2"):
        if spot not in he:
            print(f"{spot}: the host made no edit (the run ended first?)")
            continue
        edit = he[spot]
        before = max([s for s in saves if s <= edit], default=None)
        nxt = min([s for s in saves if s > edit], default=None)
        first = next((r for r in G if r[spot] is not None and r[spot] > WET), None)
        if not first:
            last = G[-1]
            print(f"{spot}: host edit at tick {edit}; the guest's {spot} stayed dry to its last reading (guest tick {last['tick']})"
                  f"; next autosave {nxt}")
            continue
        prev = next((r for r in reversed(G) if r["tick"] < first["tick"]), None)
        dated = date_on_host(H, spot, first[spot], edit)
        line = (f"{spot}: host edit at tick {edit}. Guest first wet at its tick {first['tick']} (t {first['t']:.0f}) with "
                f"{first[spot]:.4f} m, dry one reading before ({prev[spot] if prev else '-'})")
        if dated:
            d_tick, d_val = dated
            line += (f". The host read {d_val:.4f} m at tick {d_tick}: {(d_tick - edit) / 60:.0f} s after the edit")
            if nxt is not None:
                line += f", {(d_tick - nxt) / 60:+.0f} s from the autosave at {nxt}"
        print(line)
        others = [s for s in SPOTS if s != spot and first[s] is not None and prev and prev[s] is not None and first[s] - prev[s] > WET]
        print(f"   other spots that jumped at the same reading: {others or 'none'}")
    # G: the guest's own edit
    if "G" in ge:
        gh = next((r for r in H if r["G"] is not None and r["G"] > WET), None)
        print(f"\nG: guest edit at its tick {ge['G']}. Host: " + (f"first wet at tick {gh['tick']} ({gh['G']:.4f} m)" if gh else "never wet"))
        series = [r for r in G if r["tick"] >= ge["G"]]
        # the water drains steadily (in run 3 it halved in the first second, then slower); a loss of over 70% in
        # one reading is something else, such as the host's copy of the block replacing the guest's
        drops = [(a, b) for a, b in zip(series, series[1:])
                 if a["G"] is not None and b["G"] is not None and a["G"] > 0.005 and b["G"] < 0.3 * a["G"]]
        print("   guest's G: " + (", ".join(f"dropped {a['G']:.4f} to {b['G']:.4f} at its tick {b['tick']}" for a, b in drops) or
                                  "no sudden drop") + f"; last {series[-1]['G'] if series else '-'}")


if __name__ == "__main__":
    main()
