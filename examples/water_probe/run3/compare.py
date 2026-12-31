"""Compare the host's and a guest's `water_probe3:` lines from one session (water probe run 3).

    python compare.py HOST_modloader.log GUEST_modloader.log

Each game logs once a second on its own script clock `t` (seconds since its render script started). The machine
appears on both games at about the same moment, so readings are matched by `t`; the shift (within 3 s) that best
lines up the two B curves is printed and used, in case the guest's script started a little later.
For each spot it prints the readings at a few moments and the largest difference after its edits, and answers:
  A  does a host-only edit ever reach a guest who is already in?
  B  do games that make the same edit stay in step?
  C  does a remove made on every game stay in step?
  D  does a guest whose edit comes 5 s after the host's catch up?
"""
import re
import sys
from pathlib import Path

LINE = re.compile(r"water_probe3: (host|guest) t=([\d.]+)(?: me \S+ \S+ me=\S+)? A=(\S+) B=(\S+) C=(\S+) D=(\S+)")
OTHER = re.compile(r"water_probe3: (host|guest|step) (start|late start|edit .*|not the host.*|.*skipped.*)")
SPOTS = "ABCD"


def read(path):
    rows, notes = {}, []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = LINE.search(line)
        if m:
            vals = [None if v == "nil" else float(v) for v in m.groups()[2:]]
            rows[round(float(m.group(2)))] = dict(zip(SPOTS, vals))
            continue
        m = OTHER.search(line)
        if m:
            notes.append(line[line.index("water_probe3:"):])
    return rows, notes


def diff(h, g, spot, shift, t_from):
    out = []
    for t, hv in h.items():
        gv = g.get(t + shift)
        if t >= t_from and gv and hv[spot] is not None and gv[spot] is not None:
            out.append((abs(hv[spot] - gv[spot]), t))
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    h, hn = read(sys.argv[1])
    g, gn = read(sys.argv[2])
    print(f"host: {len(h)} readings, t {min(h, default=0)} to {max(h, default=0)} s; guest: {len(g)} readings, t {min(g, default=0)} to {max(g, default=0)} s")
    for label, notes in (("host", hn), ("guest", gn)):
        for n in notes:
            print(f"  {label} log: {n}")
    if not h or not g:
        sys.exit("one of the logs has no water_probe3 readings")
    best = min(range(-3, 4), key=lambda s: sum(d for d, _ in diff(h, g, "B", s, 16)) / max(1, len(diff(h, g, "B", s, 16))))
    print(f"guest clock shift used: {best:+d} s (the one that lines up B best)")
    moments = [4, 6, 10, 16, 21, 25, 31, 35, 60, 120, 180, 240, 300]
    print("\n   t   " + "  ".join(f"{s} host   {s} guest" for s in SPOTS))
    for t in moments:
        if t in h and t + best in g:
            print(f"{t:5d}  " + "  ".join(f"{fmt(h[t][s])}  {fmt(g[t + best][s])}" for s in SPOTS))
    print()
    # A: the guest's first wet reading
    wet = [t for t, v in sorted(g.items()) if v["A"] and v["A"] > 0.0005]
    host_a = [t for t, v in sorted(h.items()) if v["A"] and v["A"] > 0.0005]
    span = max(g) - 5 if g else 0
    if wet:
        print(f"A: the guest's A first read wet at its t={wet[0]} s ({g[wet[0]]['A']:.4f} m): a host-only edit DID reach the guest")
    else:
        last = max(host_a) if host_a else None
        print(f"A: the guest's A stayed dry for {span} s after the edit (host's A wet until t={last} s): no live sync")
    for spot, t_from, what in (("B", 16, "every game adds at 15 s"), ("C", 31, "every game removes at 30 s"),
                               ("D", 21, "host adds at 15 s, guest at 20 s")):
        d = diff(h, g, spot, best, t_from)
        if not d:
            print(f"{spot}: no matched readings after t={t_from}")
            continue
        worst = max(d)
        late = [x for x in d if x[1] >= t_from + 10]
        tail = max(late)[0] if late else float("nan")
        mean = sum(x for x, _ in d) / len(d)
        print(f"{spot} ({what}): {len(d)} matched readings, worst {worst[0]:.4f} m at t={worst[1]}, mean {mean:.5f} m, worst from 10 s on {tail:.4f} m")


def fmt(v):
    return "   nil" if v is None else f"{v:.4f}"


if __name__ == "__main__":
    main()
