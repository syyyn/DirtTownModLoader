#!/usr/bin/env python
"""Port single addresses or struct offsets from a known build to the installed one and show the bytes on both sides.

  python tools/port_probe.py addr 0xCE76D0:16 0xCEC0E3:10     # rva[:bytes to show]
  python tools/port_probe.py off  0x14170 0x135B0             # struct offset
  python tools/port_probe.py dis  0xD66130 [count]            # disassemble in the NEW image
  python tools/port_probe.py callers 0x1026240                # map an old function through its matched callers' aligned calls
  python tools/port_probe.py find 0x1026240                   # rank candidates for a function that did not match

Same options as port_build.py (--old, --cache, --game). Handy while porting the hand-written tables.
"""
import argparse
import math
import pickle
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import port_build as pb  # noqa: E402
from dtkit import code, port  # noqa: E402


def _hist(md, img, b, e):
    return Counter(i.mnemonic for i in md.disasm(img.read_rva(b, e - b), img.base + b))


def _cos(a, b):
    d = sum(v * b.get(k, 0) for k, v in a.items())
    return d / ((math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))) or 1)


def _calls(md, img, b, e):
    out = set()
    dmd = port._md()
    for ins in dmd.disasm(img.read_rva(b, e - b), img.base + b):
        if ins.mnemonic == 'call':
            t = port._target(ins)
            if t is not None:
                out.add(t)
    return out


def find(P, rva, top=6):
    """Candidates in the new image for an old function that no hash matched: shared mapped callees, alignment, histogram."""
    from capstone import CS_ARCH_X86, CS_MODE_64, Cs
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    cache = pb.ROOT / 'build' / 'new_hist.pkl'
    if cache.exists():
        idx = pickle.loads(cache.read_bytes())
    else:
        base, text = P.new.section_bytes('.text')
        idx = {}
        for b, e in port.functions(P.new):
            if e - b <= 40000 and 0 <= b - base and e - base <= len(text):
                idx[b] = (e - b, _hist(md, P.new, b, e))
        cache.parent.mkdir(exist_ok=True)
        cache.write_bytes(pickle.dumps(idx))
    ob, oe = P.old.function_bounds(rva)
    oh = _hist(md, P.old, ob, oe)
    mapped = {P.m[t] for t in _calls(md, P.old, ob, oe) if t in P.m}
    osz = oe - ob
    cands = sorted(((_cos(oh, h), b, sz) for b, (sz, h) in idx.items() if 0.5 * osz <= sz <= 2 * osz), reverse=True)[:60]
    rows = []
    for c, b, sz in cands:
        nf = code.function_bounds(P.new, b)
        shared = len(mapped & _calls(md, P.new, *nf)) if mapped else 0
        pairs, na, nb = port.align(P.old, (ob, oe), P.new, nf)
        rows.append((shared / len(mapped) if mapped else 0, len(pairs) / max(na, nb), c, b, sz))
    print('old %#x size %d, %d mapped callees' % (rva, osz, len(mapped)))
    for sh, al, c, b, sz in sorted(rows, reverse=True)[:top]:
        print('  new %#x size %5d  callees %3.0f%%  aligned %3.0f%%  hist %.3f  first bytes %s' % (
            b, sz, sh * 100, al * 100, c, P.bytes_at(P.new, b, 16)))


def callers(P, rva):
    import struct
    base, text = P.old.section_bytes('.text')
    sites, i = [], text.find(b'\xe8')
    while i >= 0:
        if i + 5 <= len(text) and base + i + 5 + struct.unpack_from('<i', text, i + 1)[0] == rva:
            sites.append(base + i)
        i = text.find(b'\xe8', i + 1)
    print('old %#x has %d callers' % (rva, len(sites)))
    votes = Counter()
    for s in sites:
        of = P.old.function_bounds(s)
        ns = of and P.m.get(of[0])
        nf = ns and code.function_bounds(P.new, ns)
        if not nf:
            print('  caller %#x in %#x: caller function not matched' % (s, of[0] if of else 0))
            continue
        cmap, _ = port.callee_map(P.old, P.new, of, nf)
        got = cmap.get(rva)
        print('  caller %#x in old fn %#x -> new fn %#x: callee maps to %s' % (s, of[0], ns, hex(got) if got else '-'))
        if got:
            votes[got] += 1
    print('  votes:', [(hex(k), v) for k, v in votes.most_common()])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mode', choices=['addr', 'off', 'dis', 'find', 'callers'])
    ap.add_argument('values', nargs='+')
    ap.add_argument('--old', default=str(pb.DT / 'out' / 'staging4'))
    ap.add_argument('--cache', default=None)
    ap.add_argument('--game', default=None)
    a = ap.parse_args()
    P = pb.Porter(a.old, a.game, a.cache or str(Path(a.old) / 'match.pkl'))
    if a.mode == 'dis':
        rva = int(a.values[0], 16)
        n = int(a.values[1]) if len(a.values) > 1 else 40
        for ins in code.disasm(P.new, rva, n):
            print('%x  %-8s %s   [%s]' % (ins.address - P.new.base, ins.mnemonic, ins.op_str, bytes(ins.bytes).hex()))
        return
    if a.mode == 'callers':
        for v in a.values:
            callers(P, int(v, 16))
        return
    if a.mode == 'find':
        for v in a.values:
            find(P, int(v, 16))
        return
    for v in a.values:
        if a.mode == 'off':
            d = int(v, 16)
            n, how, conf = P.disp(d)
            print('%#8x -> %-10s %-7s %s' % (d, hex(n) if n is not None else '-', conf, how))
            continue
        rva, _, ln = v.partition(':')
        rva, ln = int(rva, 16), int(ln) if ln else 16
        n, how, conf, note = P.addr(rva)
        ob = P.bytes_at(P.old, rva, ln)
        nb = P.bytes_at(P.new, n, ln) if n else '-'
        print('%#9x -> %-10s %-7s %s %s' % (rva, hex(n) if n else '-', conf, how, note))
        print('          old %s\n          new %s %s' % (ob, nb, '(same)' if ob == nb else ''))


if __name__ == '__main__':
    main()
