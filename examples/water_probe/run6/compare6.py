"""Water probe run 6: which guest write makes its game take the host's water?

    python compare6.py HOST_modloader.log GUEST_modloader.log

Lines: `water_probe6: <host|guest> tick=N t=S me X Z H1=.. H2=.. H3=.. G1=.. G2=.. G3=..`, one a second on each game,
`t` on each game's own script clock (both start when the machine appears, so they agree to about a second).
For each host edit (H) it prints when the guest first read water there and the guest's last write before that; for
each guest write (G), whether the host ever had it and when the guest lost it; then every sudden change on the guest.
"""
import re
import sys
from pathlib import Path

PAIR = re.compile(r"(\w+)=([-\d.]+|nil)")
READ = re.compile(r"water_probe6: (host|guest) tick=(\d+) t=([\d.]+) me (\S+) (\S+) (.*)")
EDIT = re.compile(r"water_probe6: (host|guest) edit add (\w+) tick=(\d+) t=([\d.]+) r=(\S+) d=(\S+) before=(\S+) m3=(\S+)")
NOTE = re.compile(r"water_probe6: (host|guest) (start|late start).*|in a session: changes.*")
WET = 0.0005


def read(path):
    rows, edits, notes = {}, [], []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = READ.search(line)
        if m:
            vals = {k: (None if v == "nil" else float(v)) for k, v in PAIR.findall(m.group(6))}
            rows[round(float(m.group(3)))] = vals
            continue
        m = EDIT.search(line)
        if m:
            edits.append({"spot": m.group(2), "t": float(m.group(4)), "r": float(m.group(5)), "d": float(m.group(6)), "m3": float(m.group(8))})
            continue
        m = NOTE.search(line)
        if m:
            notes.append(m.group(0)[:160])
    return rows, edits, notes


def sudden(x, y):
    return (x < 0.001 and y > 0.005) or (x > 0.005 and y < 0.3 * x)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    H, he, hn = read(sys.argv[1])
    G, ge, gn = read(sys.argv[2])
    print(f"host: {len(H)} readings to t={max(H, default=0)}; guest: {len(G)} readings to t={max(G, default=0)}")
    for label, notes in (("host", hn), ("guest", gn)):
        for n in notes:
            print(f"  {label}: {n}")
    for who, edits in (("host", he), ("guest", ge)):
        for e in edits:
            print(f"  {who} adds {e['spot']} at t={e['t']:.0f}: {e['d']:.2f} m over r {e['r']:.2f} m, {e['m3']:.6f} m3")
    if not H or not G:
        sys.exit("one of the logs has no water_probe6 readings")
    gw = sorted((e["t"], e["spot"]) for e in ge)
    ts = sorted(G)
    print()
    for e in he:
        s, t0 = e["spot"], e["t"]
        first = next((t for t in ts if t > t0 and (G[t].get(s) or 0) > WET), None)
        if first is None:
            print(f"{s}: host edit at t={t0:.0f}; the guest's {s} stayed dry to t={ts[-1]}")
            continue
        prior = [w for w in gw if w[0] <= first]
        last = prior[-1] if prior else None
        hv = H.get(first, {}).get(s)
        print(f"{s}: host edit at t={t0:.0f}; the guest first read {G[first][s]:.4f} m there at t={first} (host "
              f"{'-' if hv is None else f'{hv:.4f}'}), {first - t0:.0f} s after the edit, "
              + (f"{first - last[0]:.0f} s after the guest's write {last[1]} at t={last[0]:.0f}" if last else "before any guest write"))
    for e in ge:
        s, t0 = e["spot"], e["t"]
        hwet = next((t for t in sorted(H) if (H[t].get(s) or 0) > WET), None)
        after = [t for t in ts if t >= t0]   # the reading made in the same frame as the write shows it
        gone = next((b for a, b in zip(after, after[1:]) if (G[a].get(s) or 0) > 0.005 and (G[b].get(s) or 0) < 0.3 * (G[a].get(s) or 0)), None)
        peak = max(((G[t].get(s) or 0), t) for t in after) if after else (0, None)
        print(f"{s}: guest write at t={t0:.0f}; the host " + (f"first had water there at t={hwet}" if hwet else "never had water there")
              + f"; on the guest it peaked at {peak[0]:.4f} m" + (f" and was wiped at t={gone}" if gone else ", not wiped")
              + f"; last {G[ts[-1]].get(s)}")
    print("\nsudden changes on the guest (outside 1 s of its own writes):")
    found = False
    for a, b in zip(ts, ts[1:]):
        if any(abs(b - w[0]) <= 1 for w in gw):
            continue
        for s, y in G[b].items():
            x = G[a].get(s)
            if x is not None and y is not None and sudden(x, y):
                print(f"  t={b} {s} {x:.4f} -> {y:.4f}")
                found = True
    if not found:
        print("  none")


if __name__ == "__main__":
    main()
