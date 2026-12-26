#!/usr/bin/env python
"""Replay the loader's generic luau_bridge scans (sessions, weather, money, jobs, grid) against the installed exe.

Shows what the loader would find on a build it has no special case for, so you can see which scans need a
build-specific block before you ever start the game. Mirrors FindSession, FindSiteFields, FindJobs and
FindTerrainEdit in src/luau_bridge.cpp: if you change those, change this.
"""
import argparse
import os
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, os.environ.get("DT_SCANNER", r"C:\Users\syyyn\IdeaProjects\DT_Scanner"))
from dtkit import code, port  # noqa: E402


class Img:
    def __init__(self, game):
        self.img = port.load_new(game)
        self.tb, self.text = self.img.section_bytes('.text')
        self.rb, self.rdata = self.img.section_bytes('.rdata')

    def lea_of(self, prefix):
        """First lea of a string that starts with `prefix` (LeaOfPrefix)."""
        i = self.rdata.find(prefix.encode())
        if i < 0:
            return 0
        s = self.rb + i
        for m in re.finditer(rb'[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]', self.text):
            k = m.start()
            if self.tb + k + 7 + struct.unpack_from('<i', self.text, k + 3)[0] == s:
                return self.tb + k
        return 0

    def b(self, rva, n=1):
        return self.img.read_rva(rva, n)

    def u32(self, rva):
        return struct.unpack('<I', self.b(rva, 4))[0]

    def func(self, rva):
        return code.function_bounds(self.img, rva)


def sessions(I):
    out = {'online': 0, 'player': 0, 'owners': 0, 'spawnBeside': 0}
    l = I.lea_of('not in this session')
    if l:
        for i in range(max(l - 0x40, 0), l):
            g = I.b(i, 7)
            if g[0] == 0x80 and (g[1] & 0xF8) == 0xB8 and g[6] == 0:
                out['online'] = I.u32(i + 2)
                break
        for i in range(l, l + 0x200):
            g = I.b(i, 7)
            if g[0] == 0x41 and g[1] == 0x8B and (g[2] & 0xF8) == 0x90:
                out['player'] = I.u32(i + 3)
                break
            if g[0] == 0x8B and (g[1] & 0xF8) == 0x90 and g[1] != 0x94:
                out['player'] = I.u32(i + 2)
                break
    l = I.lea_of(': asked of its simulator')
    if l:
        for i in range(max(l - 0x40, 0), l - 7):
            g = I.b(i, 3)
            if g[0] in (0x48, 0x49) and g[1] == 0x8B and (g[2] & 0xF8) == 0x88:
                if I.u32(i + 3) == out['player'] + 4:
                    out['owners'] = I.u32(i + 3)
                    break
    l = I.lea_of('spawn beside: %s asked of the host')
    f = l and I.func(l)
    if f and I.b(f[0], 14) == bytes([0x53, 0x48, 0x83, 0xEC, 0x40, 0x49, 0x89, 0xCA, 0x49, 0x89, 0xD3, 0x4C, 0x89, 0xC3]):
        out['spawnBeside'] = f[0]
    return out


def last_disp(I, lo, hi, pat):
    found = 0
    for i in range(lo, hi - len(pat) - 4):
        g = I.b(i, len(pat))
        if all(p == 0x100 or g[k] == p for k, p in enumerate(pat)):
            found = I.u32(i + len(pat))
    return found


def weather(I):
    out = {}
    lea = I.lea_of('weather: tick %d, %s, temperature')
    if not lea:
        return {'error': 'weather line not found'}
    lo = lea - 0xA0
    pats = {'temp': [0xC5, 0xFA, 0x10, 0x93], 'rain': [0xC5, 0xFA, 0x10, 0x83], 'snow': [0xC5, 0xFA, 0x10, 0x8B],
            'wet': [0xC5, 0x100, 0x5A, 0x9B], 'season': [0x0F, 0xB6, 0x83]}
    for k, p in pats.items():
        out[k] = last_disp(I, lo, lea, p)
    f = I.func(lea)
    best, bn = 0, 0
    data = I.b(f[0], f[1] - f[0])
    from collections import Counter
    c = Counter(struct.unpack_from('<I', data, i + 2)[0] for i in range(len(data) - 6) if data[i] == 0x8B and data[i + 1] == 0x93)
    if c:
        out['tick'] = c.most_common(1)[0][0]
    ml = I.lea_of('sell: %splayer %d sold')
    out['money'] = 0
    for i in range(max(ml - 0x80, 0), ml):
        g = I.b(i, 8)
        if g[0] == 0xC5 and g[1] == 0xFB and g[2] == 0x11 and (g[3] & 0xC0) == 0x80 and (g[3] & 7) != 4:
            d = struct.unpack('<I', g[4:8])[0]
            if 0x1000 < d < 0x100000:
                out['money'] = d
                break
    return out


def grid(I):
    head = bytes([0x57, 0x56, 0x53, 0x4C, 0x8B, 0x89])
    tail = bytes([0x89, 0xD0, 0x41, 0x89, 0xD0, 0x31, 0xD2, 0xF7, 0xB1])
    hits = []
    for m in re.finditer(re.escape(head), I.text):
        i = I.tb + m.start()
        if I.b(i + 10, len(tail)) == tail:
            w = I.u32(i + 19)
            if 0x9C <= w <= 0x19C:
                hits.append((i, w - 0x9C))
    return {'getCell candidates (rva, gridShift)': [(hex(a), hex(b)) for a, b in hits]}


def jobs(I):
    l = I.lea_of('mission: task %zu, %s, %s at tick')
    out = {'lea': hex(l)}
    f = I.func(l) if l else None
    if not f:
        return out
    for stride in (0x1E0, 0x168):
        pat = b'\x48\x69\xC2' + struct.pack('<I', stride) + b'\x48\x03\x83'
        for i in range(l, l + 0x30):
            if I.b(i, len(pat)) == pat:
                out['tasks (stride %#x)' % stride] = hex(I.u32(i + len(pat)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--game', default=None)
    a = ap.parse_args()
    I = Img(a.game)
    for name, fn in (('sessions', sessions), ('weather/money', weather), ('terrain', grid), ('jobs', jobs)):
        res = fn(I)
        print('%-14s %s' % (name, {k: (hex(v) if isinstance(v, int) else v) for k, v in res.items()}))


if __name__ == '__main__':
    main()
