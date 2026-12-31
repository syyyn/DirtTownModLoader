"""Water probe run 5: does a guest's own water write make its game take the host's water?

    python compare5.py HOST_modloader.log GUEST_modloader.log

Lines: `water_probe5: <host|guest> tick=N t=S me X Z H1=.. H2=.. H3=.. N=.. M=..`, one a second on each game, `t` on
each game's own script clock (both start when the machine appears, so they agree to about a second).
For each host edit it prints when the guest first read water there and the guest's last nudge before that, then
every sudden change on the guest (dry to wet, or a loss of over 70% in one reading), and how far the two games
are apart at a few moments.
"""
import re
import sys
from pathlib import Path

READ = re.compile(r"water_probe5: (host|guest) tick=(\d+) t=([\d.]+) me (\S+) (\S+) H1=(\S+) H2=(\S+) H3=(\S+) N=(\S+) M=(\S+)")
EDIT = re.compile(r"water_probe5: (host|guest) edit (add|nudge) (\w+) tick=(\d+) t=([\d.]+) before=(\S+) m3=(\S+)")
NOTE = re.compile(r"water_probe5: (host|guest) (start|late start).*|in a session: changes.*")
SPOTS = ["H1", "H2", "H3", "N", "M"]
WET = 0.0005


def num(v):
    return None if v in ("nil", "?") else float(v)


def read(path):
    rows, edits, notes = {}, [], []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = READ.search(line)
        if m:
            g = m.groups()
            rows[round(float(g[2]))] = {"tick": int(g[1]), "me": (num(g[3]), num(g[4])), **dict(zip(SPOTS, map(num, g[5:])))}
            continue
        m = EDIT.search(line)
        if m:
            edits.append({"kind": m.group(2), "spot": m.group(3), "t": float(m.group(5)), "m3": float(m.group(7))})
            continue
        m = NOTE.search(line)
        if m:
            notes.append(m.group(0)[:160])
    return rows, edits, notes


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    H, he, hn = read(sys.argv[1])
    G, ge, gn = read(sys.argv[2])
    print(f"host: {len(H)} readings to t={max(H, default=0)}; guest: {len(G)} readings to t={max(G, default=0)}")
    for label, notes in (("host", hn), ("guest", gn)):
        for n in notes:
            print(f"  {label}: {n}")
    for e in he + ge:
        print(f"  {'host' if e in he else 'guest'} {e['kind']} {e['spot']} at t={e['t']:.0f} ({e['m3']:.6f} m3)")
    if not H or not G:
        sys.exit("one of the logs has no water_probe5 readings")
    nudges = sorted(e["t"] for e in ge if e["kind"] == "nudge")
    print()
    for e in he:
        spot, t0 = e["spot"], e["t"]
        first = next((t for t in sorted(G) if t > t0 and G[t][spot] is not None and G[t][spot] > WET), None)
        if first is None:
            print(f"{spot}: host edit at t={t0:.0f}; the guest's {spot} stayed dry to t={max(G)} (nudges at {nudges})")
            continue
        before = [n for n in nudges if n <= first]
        lastn = before[-1] if before else None
        hv = H.get(first, {}).get(spot)
        print(f"{spot}: host edit at t={t0:.0f}; the guest first read {G[first][spot]:.4f} m there at t={first} "
              f"(host {hv if hv is None else f'{hv:.4f}'}), {first - t0:.0f} s after the edit, "
              + (f"{first - lastn:.0f} s after the guest's nudge at t={lastn:.0f}" if lastn is not None else "before any nudge"))
    print("\nsudden changes on the guest (outside 1 s of its own writes):")
    writes = [e["t"] for e in ge]
    ts = sorted(G)
    found = False
    for a, b in zip(ts, ts[1:]):
        if any(abs(b - w) <= 1 for w in writes):
            continue
        for s in SPOTS:
            x, y = G[a][s], G[b][s]
            if x is None or y is None:
                continue
            if (x < 0.001 and y > 0.005) or (x > 0.005 and y < 0.3 * x):
                print(f"  t={b} {s} {x:.4f} -> {y:.4f}")
                found = True
    if not found:
        print("  none")
    print("\nguest minus host, mm:")
    for t in (60, 120, 180, 240, 300, 360):
        if t in H and t in G:
            print(f"  t={t}: " + " ".join(f"{s}={1000 * (G[t][s] - H[t][s]):+.1f}" for s in SPOTS if G[t][s] is not None and H[t][s] is not None))
    g_me = [r["me"] for r in G.values() if r["me"][0] is not None]
    h_me = [r["me"] for r in H.values() if r["me"][0] is not None]
    if g_me and h_me:
        print(f"\nplayers: guest from {g_me[0]} to {g_me[-1]}, host from {h_me[0]} to {h_me[-1]}")


if __name__ == "__main__":
    main()
