#!/usr/bin/env python
"""Port the loader's per-build tables (kLight, Build) from a known game build to the installed one.

Uses DT_Scanner (set DT_SCANNER, default C:\\Users\\syyyn\\IdeaProjects\\DT_Scanner) for the disassembly,
function matching and alignment. Needs:
  --old   a DumpBlocks dump of the known build's exe (default <DT_SCANNER>/builds/staging4/blocks)
  --from  the loader's id of that build (default c0b48cb517ec; must match the dump)
The installed game (Steam, or --game / DT_GAME_DIR) is the target.

Output: build/port/<id>/kLight.txt, Build.txt, report.txt. Nothing in src/ is changed unless --apply.
Every value carries a confidence. Anything not HIGH needs a look before it ships.
"""
import argparse
import json
import os
import re
import struct
import sys
from collections import Counter
from pathlib import Path

DT = Path(os.environ.get("DT_SCANNER", r"C:\Users\syyyn\IdeaProjects\DT_Scanner"))
sys.path.insert(0, str(DT))
from dtkit import code, compat, port  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def default_old():
    """The dump of the known build's exe. DT_Scanner moved it from out/staging4 to builds/staging4/blocks."""
    for p in (DT / 'builds' / 'staging4' / 'blocks', DT / 'out' / 'staging4'):
        if (p / 'blocks.txt').exists():
            return str(p)
    return str(DT / 'builds' / 'staging4' / 'blocks')
SRC = ROOT / "src"

LIGHT_NAMES = ['id', 'size', 'springs', 'springCall1', 'springCall2', 'drawItem', 'hudSite', 'hudFn', 'lateSite', 'lateFn',
               'lateBefore', 'siteReg', 'mouseSite', 'mouseBytes', 'mouseLen', 'cabCall', 'cabDraw', 'camCall', 'camFn',
               'cabChk1', 'cabChk2', 'footCall', 'footLea', 'addText', 'imgui0', 'imgui1', 'imgui2', 'imgui3', 'imgui4',
               'imgui5', 'siteMachines', 'siteSeat', 'sitePlayer', 'siteWalkers', 'posSlot', 'counted']
LIGHT_OFFS = {'siteMachines', 'siteSeat', 'sitePlayer', 'siteWalkers'}
LIGHT_BYTES = {'lateBefore': 'lateSite', 'mouseBytes': 'mouseSite'}      # string -> the address it was read at
# a site that calls a function: checked in the old build, then in the new one
CALLS = {'springCall1': 'springs', 'springCall2': 'springs', 'hudSite': 'hudFn', 'lateSite': 'lateFn',
         'cabCall': 'cabDraw', 'camCall': 'camFn', 'footCall': 'addText'}

BUILD_OFFS = ['mach', 'seat', 'player', 'walkers', 'tick', 'order', 'avatars', 'control', 'reach', 'owned', 'state', 'owner',
              'heading']
BUILD_ADDRS = ['foot', 'ring', 'put', 'spawn', 'centre', 'rot', 'free', 'station', 'beside', 'pickA', 'pickB', 'footmode',
               'placeat', 'ground', 'findmine', 'sendcheck', 'sendback', 'own', 'setfind', 'unlink', 'strdtor', 'room',
               'ownSetAt', 'ownCountAt', 'isMach', 'mineOk', 'notOther', 'rowof', 'gameOrder', 'catalog', 'catStockAt']
BUILD_HEX = ['foot', 'ring', 'put', 'spawn', 'centre', 'rot', 'free', 'station', 'beside', 'footmode', 'placeat', 'ground',
             'findmine', 'sendcheck', 'sendback', 'own', 'setfind', 'unlink', 'strdtor', 'room', 'ownSetAt', 'ownCountAt',
             'gameOrder', 'catalog', 'catStockAt']
BUILD_NAMES = ['id'] + BUILD_OFFS + BUILD_ADDRS + ['h:' + n for n in BUILD_HEX] + ['counted']

DRAFT = ('// DRAFT from tools/port_build.py. Not verified in the game. Fields still at their old value are ones the tool could\n'
         '// not match (kept on purpose, the loader refuses them). Read report.txt before using this.\n')
TOKEN = re.compile(r'//[^\n]*|site_field::Via\([^)]*\)|"(?:[^"\\]|\\.)*"|0x[0-9A-Fa-f]+|\b\d+\b|nullptr|\btrue\b|\bfalse\b')


def block(text, start):
    """The {...} that opens at or after `start` -> (open, close+1)."""
    o = text.find('{', start)
    depth, i, instr = 0, o, False
    while i < len(text):
        c = text[i]
        if c == '"' and text[i - 1] != '\\':
            instr = not instr
        elif not instr and c == '{':
            depth += 1
        elif not instr and c == '}':
            depth -= 1
            if depth == 0:
                return o, i + 1
        i += 1
    raise ValueError("unbalanced braces")


def tokens(text, o, c):
    out = []
    for m in TOKEN.finditer(text, o, c):
        t = m.group(0)
        if t.startswith('//'):
            continue
        out.append((m.start(), m.end(), t))
    return out


def val(t):
    if t.startswith('"'):
        return t[1:-1]
    if t in ('nullptr', 'true', 'false'):
        return t
    if t.startswith('site_field::Via'):
        a, b = re.findall(r'0x[0-9A-Fa-f]+|\b\d+\b', t)
        return (int(a, 0), int(b, 0))
    return int(t, 16) if t.lower().startswith('0x') else int(t)


class Item:
    def __init__(self, name, start, end, raw):
        self.name, self.start, self.end, self.raw = name, start, end, raw
        self.old = val(raw)
        self.new = self.old
        self.how = 'kept'
        self.conf = 'HIGH'
        self.note = ''
        self.unmatched = False


class Porter:
    def __init__(self, old_dir, game, cache):
        self.old = port.OldImage(old_dir)
        self.new = port.load_new(game)
        self.m, self.ot, self.nt = port.load_cache(cache)
        self._fn, self._dv = {}, {}

    # ---- helpers
    def sec(self, rva):
        for name, (base, data) in self.old.blocks.items():
            if base <= rva < base + len(data) and name != 'Headers':
                return name
        return None

    def func_start(self, of):
        """New start of the function that starts at old `of`: (rva|None, how, conf)."""
        if of in self._fn:
            return self._fn[of]
        a = self.m.get(of)
        r = port.port_rva(self.old, self.new, of)['new']
        if a and r and a != r:
            res = (a, 'hash match (signature says %#x)' % r, 'MEDIUM')
        elif a and r:
            res = (a, 'hash + signature', 'HIGH')
        elif a:
            res = (a, 'hash match', 'HIGH')
        elif r:
            res = (r, 'signature', 'HIGH')
        else:
            fz = port.fuzzy(self.m, self.ot, self.nt, of, top=3)
            sug = ', '.join('%#x (%.2f)' % (b, s) for s, b, _ in fz)
            res = (None, 'no match; closest by shared callees: ' + (sug or 'none'), 'LOW')
        self._fn[of] = res
        return res

    def addr(self, rva):
        """-> (new, how, conf, note)"""
        s = self.sec(rva)
        if s != '.text':
            n = self.m.get(rva)
            return (n, 'data/rdata via matched references', 'HIGH', '') if n else (None, 'data address not mapped', 'LOW', '')
        of = self.old.function_bounds(rva)
        if not of:
            r = port.port_rva(self.old, self.new, rva)
            return r['new'], r['method'], 'LOW', 'no .pdata entry'
        ns, how, conf = self.func_start(of[0])
        if ns is None:
            return None, how, 'LOW', 'function not matched'
        if rva == of[0]:
            return ns, how, conf, ''
        nf = code.function_bounds(self.new, ns)
        if not nf:
            return None, 'new function has no bounds', 'LOW', ''
        pairs, na, nb = port.align(self.old, of, self.new, nf)
        for x, y in pairs:
            if x.address - self.old.base == rva:
                cov = len(pairs) / max(na, nb)
                c = 'HIGH' if cov > 0.9 and conf == 'HIGH' else 'MEDIUM' if cov > 0.5 else 'LOW'
                return y.address - self.new.base, 'aligned in %#x (%d%% of instructions paired)' % (ns, cov * 100), c, ''
        r = port.port_rva(self.old, self.new, rva)
        return r['new'], 'local signature (' + str(r['method']) + ')', 'LOW', ''

    def call_target(self, img, rva):
        b = img.read_rva(rva, 5)
        return rva + 5 + struct.unpack('<i', b[1:])[0] if b[0] == 0xE8 else None

    def recover_call(self, old_site, new_fn):
        """The call to new_fn inside the new function that matches the old site's function, by call order."""
        of = self.old.function_bounds(old_site)
        if not of:
            return None
        ns = self.func_start(of[0])[0]
        nf = ns and code.function_bounds(self.new, ns)
        if not nf:
            return None
        old_fn = self.call_target(self.old, old_site)
        nth = [s for s in range(of[0], of[1]) if self.call_target_safe(self.old, s) == old_fn]
        cand = [s for s in range(nf[0], nf[1]) if self.call_target_safe(self.new, s) == new_fn]
        if old_site in nth and len(cand) == len(nth):
            return cand[nth.index(old_site)]
        return cand[0] if len(cand) == 1 else None

    def call_target_safe(self, img, rva):
        try:
            return self.call_target(img, rva)
        except Exception:
            return None

    def disp(self, d):
        """Struct offset d in the old build -> (new offset, how, conf): votes over aligned instructions of matched functions."""
        if d in self._dv:
            return self._dv[d]
        base, data = self.old.blocks['.text']
        pat, votes, seen, i = struct.pack('<I', d), Counter(), set(), 0
        while len(seen) < 80:
            i = data.find(pat, i)
            if i < 0:
                break
            i += 1
            of = self.old.function_bounds(base + i - 1)
            if not of or of[0] in seen:
                continue
            ns = self.m.get(of[0])
            nf = ns and code.function_bounds(self.new, ns)
            if not nf or nf[1] - nf[0] > 20000:
                continue
            seen.add(of[0])
            pairs, _, _ = port.align(self.old, of, self.new, nf)
            for x, y in pairs:
                for a, b in zip(port._disps(x), port._disps(y)):
                    if a == d:
                        votes[b] += 1
        if not votes:
            res = (None, 'no aligned use found', 'LOW')
        else:
            (top, n), tot = votes.most_common(1)[0], sum(votes.values())
            share = n / tot
            conf = 'HIGH' if share >= 0.9 and n >= 3 else 'MEDIUM' if share >= 0.6 and n >= 2 else 'LOW'
            res = (top, 'voted %d of %d aligned uses in %d functions' % (n, tot, len(seen)), conf)
        self._dv[d] = res
        return res

    def bytes_at(self, img, rva, n):
        return img.read_rva(rva, n).hex()


def port_items(P, items, names_calls=None, offs=(), bytes_of=None):
    by = {it.name: it for it in items}
    # addresses and offsets
    for it in items:
        if it.name in offs and isinstance(it.old, int):
            n, how, conf = P.disp(it.old)
            if n is not None:
                it.new, it.how, it.conf = n, how, conf
            else:
                it.how, it.conf = how, 'LOW'
        elif it.name in offs:
            pass
    return by


def port_addr(P, it):
    if not isinstance(it.old, int) or it.old == 0:
        return
    n, how, conf, note = P.addr(it.old)
    it.new, it.how, it.conf, it.note = (n if n is not None else it.old), how, conf, note
    if n is None:
        it.conf = 'LOW'
        it.unmatched = True


def check_calls(P, by, calls):
    for site, fn in calls.items():
        s, f = by.get(site), by.get(fn)
        if not s or not f or not s.old or not f.old:
            continue
        if P.call_target_safe(P.old, s.old) != f.old:
            continue                                  # the old build's site is not a plain call: nothing to compare
        if P.call_target_safe(P.new, s.new) == f.new:
            s.how += ' + call target checked'
            if s.conf == 'LOW':
                s.conf = 'MEDIUM'
            continue
        r = P.recover_call(s.old, f.new)
        if r:
            s.new, s.how, s.conf = r, 'recovered: same-order call to %#x in the matched function' % f.new, 'MEDIUM'
        else:
            s.conf, s.note = 'LOW', 'CALL CHECK FAILED: new site does not call %#x' % f.new


def check_same_function(P, by, pairs):
    """Two addresses that share a function in the old build must share one in the new build."""
    for a, b in pairs:
        x, y = by.get(a), by.get(b)
        if not x or not y or not x.old or not y.old:
            continue
        if P.old.function_bounds(x.old) != P.old.function_bounds(y.old):
            continue
        fa, fb = code.function_bounds(P.new, x.new), code.function_bounds(P.new, y.new)
        if fa == fb and fa:
            if y.conf == 'LOW' and (y.new - x.new) == (y.old - x.old) and x.conf != 'LOW':
                y.conf, y.how = 'MEDIUM', y.how + ' + same distance from %s as before' % x.name
            elif x.conf == 'LOW' and (y.new - x.new) == (y.old - x.old) and y.conf != 'LOW':
                x.conf, x.how = 'MEDIUM', x.how + ' + same distance from %s as before' % y.name
            continue
        # trust the one found by the call check; redo the other by aligning inside that function
        anchor, other = (x, y) if 'call target checked' in x.how or x.how.startswith('recovered') else (y, x)
        nf = code.function_bounds(P.new, anchor.new)
        of = P.old.function_bounds(other.old)
        if nf and of:
            pr, _, _ = port.align(P.old, of, P.new, nf)
            for p, q in pr:
                if p.address - P.old.base == other.old:
                    other.new, other.how, other.conf = q.address - P.new.base, 'aligned inside %s\'s function' % anchor.name, 'MEDIUM'
                    break
            else:
                other.conf, other.note = 'LOW', 'was in the same function as %s before; not any more' % anchor.name


def fix_bytes(P, it, addr_item, length_bytes):
    """A byte string the loader compares at (or just before) an address: re-read it from the new image."""
    if addr_item.unmatched or not isinstance(it.old, str):
        return                                       # keep the old bytes: the loader's check then refuses the old address
    old_hex = it.old
    n = len(old_hex) // 2
    for k in [0] + [-j for j in range(1, 40)] + list(range(1, 8)):
        try:
            if P.bytes_at(P.old, addr_item.old + k, n) == old_hex.lower():
                new_hex = P.bytes_at(P.new, addr_item.new + k, n)
                it.new = new_hex
                same = new_hex == old_hex.lower()
                it.how = 'read at new %#x%+d: %s' % (addr_item.new, k, 'identical to the old build' if same else 'differs from the old build')
                trusted = addr_item.conf in ('HIGH', 'MANUAL')
                it.conf = addr_item.conf if same else ('MEDIUM' if trusted else 'LOW')
                return
        except Exception:
            continue
    it.conf, it.note = 'LOW', 'the old string was not found at the old address; left unchanged'


def render(text, items, newid, new_name=None):
    out, last = [], 0
    for it in items:
        out.append(text[last:it.start])
        if isinstance(it.new, tuple):
            out.append('site_field::Via(0x%X, 0x%X)' % it.new)
        elif isinstance(it.new, str) and it.raw.startswith('"'):
            out.append('"%s"' % it.new)
        elif isinstance(it.new, int) and it.raw.lower().startswith('0x'):
            out.append('0x%X' % it.new)
        else:
            out.append(str(it.new) if not isinstance(it.new, str) else it.new)
        last = it.end
    out.append(text[last:])
    return ''.join(out)


def build_items(text, o, c, names):
    toks = tokens(text, o, c)
    if len(toks) != len(names):
        raise SystemExit('expected %d fields, found %d: the table layout changed, update the name list in port_build.py'
                         % (len(names), len(toks)))
    return [Item(n, s, e, t) for n, (s, e, t) in zip(names, toks)]


def cross_check_ref(kb, by, ref_id):
    """The same function keeps (almost) the same first bytes across builds. Compare the new prologues with a newer known build."""
    rn = 'k' + ref_id[0].upper() + ref_id[1:4]
    key = 'const Build %s = {' % rn
    if key not in kb:
        return
    o, c = block(kb, kb.index(key))
    ref = {it.name: it for it in build_items(kb, o, c, BUILD_NAMES)}
    for n in BUILD_HEX:
        it, r = by.get('h:' + n), ref.get('h:' + n)
        if not it or not r or not isinstance(it.new, str) or not isinstance(r.old, str):
            continue
        same = it.new[:24] == r.old[:24]
        it.how += ' | first 12 bytes %s %s' % ('equal to' if same else 'differ from', rn)
        if same and it.conf in ('LOW', 'MEDIUM'):
            it.conf = 'HIGH'
        elif not same and it.conf == 'HIGH':
            it.conf = 'MEDIUM'


def apply_overrides(by, section, newid):
    """Hand-found values (tools/port_overrides/<id>.json) replace what the automatic port could not get."""
    path = ROOT / 'tools' / 'port_overrides' / (newid + '.json')
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding='utf-8')).get(section, {})
    applied = []
    for name, o in data.items():
        it = by.get(name)
        if not it:
            continue
        if 'addr' in o:
            it.new = int(o['addr'], 16)
        elif 'via' in o:
            it.new = (int(o['via'][0], 16), int(o['via'][1], 16))
        it.conf, it.how, it.note, it.unmatched = 'MANUAL', 'override: ' + o['evidence'][:110] + '...', '', False
        applied.append(name)
    return applied


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--old', default=default_old())
    ap.add_argument('--from', dest='frm', default='c0b48cb517ec')
    ap.add_argument('--cache', default=None, help='match.pkl for old -> installed (default <old>/match.pkl)')
    ap.add_argument('--game', default=None)
    ap.add_argument('--ref', default='778e4f870e24', help='a newer known build whose Build entry is used to cross-check the new prologues')
    ap.add_argument('--id', default=None, help='the new build id (default: from DT_Scanner dt_compat.json)')
    a = ap.parse_args()

    ident = compat.identity(a.game)
    newid = a.id
    if not newid:
        st = compat.status(a.game)
        newid = (st.get('build') or {}).get('commit')
    if not newid:
        raise SystemExit('Unknown build id for this exe (sha256 %s). Pass --id <12 hex> (the id in the loader log).' % ident['sha256'])
    if ('"%s"' % newid) in (SRC / 'kit.cpp').read_text(encoding='utf-8'):
        print('Build %s is already in kit.cpp: nothing to port.' % newid)
        return
    P = Porter(a.old, a.game, a.cache or str(Path(a.old) / 'match.pkl'))
    outdir = ROOT / 'build' / 'port' / newid
    outdir.mkdir(parents=True, exist_ok=True)
    report = ['port %s -> %s (exe %d bytes, sha256 %s...)' % (a.frm, newid, ident['size'], ident['sha256'][:12]), '']

    # ---- kLight
    kit = (SRC / 'kit.cpp').read_text(encoding='utf-8')
    at = kit.index('{ "%s",' % a.frm)
    o, c = block(kit, at)
    items = build_items(kit, o, c, LIGHT_NAMES)
    by = {it.name: it for it in items}
    for it in items:
        if it.name in LIGHT_OFFS:
            port_items(P, [it], offs=LIGHT_OFFS)
        elif isinstance(it.old, int) and it.name not in ('size', 'siteReg', 'mouseLen', 'posSlot') and it.old:
            port_addr(P, it)
    check_calls(P, by, CALLS)
    check_same_function(P, by, [('footCall', 'footLea'), ('cabChk1', 'cabChk2'), ('cabCall', 'cabChk1')])
    for s, a_ in LIGHT_BYTES.items():
        fix_bytes(P, by[s], by[a_], None)
    by['id'].new, by['id'].how = newid, 'new build'
    by['size'].new, by['size'].how = ident['size'], 'size of dirttown.exe'
    for n in ('siteReg', 'posSlot', 'mouseLen'):
        by[n].how, by[n].conf = 'kept: verify in game (chk_posslot / which register holds the site)', 'MEDIUM'
    if by['lateBefore'].new != by['lateBefore'].old:
        # the late call passes the site in rdx: `mov rdx, <reg>` is the last 3 bytes (0 r15, 1 rdi, 2 r12, 3 r14)
        regs = {'4c89fa': 0, '4889fa': 1, '4c89e2': 2, '4c89f2': 3}
        r = regs.get(by['lateBefore'].new[-6:])
        if r is not None:
            by['siteReg'].new, by['siteReg'].conf = r, 'MEDIUM'
            by['siteReg'].how = 'read from the new bytes before the late call (mov rdx, reg)'
            by['lateBefore'].conf = 'MEDIUM'
        else:
            by['siteReg'].conf, by['siteReg'].note = 'LOW', 'the bytes before the late call changed: check which register holds the site'
    light = render(kit, items, newid)[o:o + (c - o) + (len(render(kit, items, newid)) - len(kit))]
    (outdir / 'kLight.txt').write_text(DRAFT + '    ' + light + ',\n', encoding='utf-8')
    report += ['== kLight (kit.cpp)'] + describe(items)

    # ---- Build
    kb = (SRC / 'kit_bring.cpp').read_text(encoding='utf-8')
    name = 'k' + a.frm[0].upper() + a.frm[1:4]
    at = kb.index('const Build %s = {' % name)
    o, c = block(kb, at)
    items = build_items(kb, o, c, BUILD_NAMES)
    by = {it.name: it for it in items}
    for it in items:
        if it.name in BUILD_OFFS:
            port_items(P, [it], offs=set(BUILD_OFFS))
        elif it.name in BUILD_ADDRS and it.old:
            port_addr(P, it)
    apply_overrides(by, 'Build', newid)
    # the loader's own "is it a plain call" knowledge is not in the table: calls are checked where the old build agrees
    for it in items:
        if it.name.startswith('h:') and isinstance(it.old, str):
            fix_bytes(P, it, by[it.name[2:]], None)
    cross_check_ref(kb, by, a.ref)
    by['id'].new, by['id'].how = newid, 'new build'
    newname = 'k' + newid[0].upper() + newid[1:4]
    text = render(kb, items, newid)
    delta = len(text) - len(kb)
    entry = text[o:c + delta].replace('{', '{', 1)
    decl = 'const Build %s = %s;\n' % (newname, entry)
    (outdir / 'Build.txt').write_text(DRAFT + decl, encoding='utf-8')
    report += ['', '== Build (kit_bring.cpp), name %s' % newname] + describe(items)

    # ---- manual leftovers
    report += ['', '== Not generated (hand-written per build; the loader still treats this build as unsupported where these are missing)']
    for f in sorted(SRC.glob('*.[ch]*')):
        for n, line in enumerate(f.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            if (a.frm in line or name in line) and not re.search(r'const Build ' + name, line):
                report.append('  %s:%d: %s' % (f.name, n, line.strip()[:110]))
    low = sum(1 for l in report if l.startswith('  LOW') or ' LOW ' in l[:12])
    report.insert(1, 'LOW-confidence fields: %d (see the lines marked LOW). Output: %s' % (low, outdir))
    (outdir / 'report.txt').write_text('\n'.join(report), encoding='utf-8')
    print('\n'.join(report))


def describe(items):
    out = []
    for it in items:
        if it.name in ('id',) or (it.old == it.new and it.how == 'kept' and not it.note):
            continue
        o = '%#x' % it.old if isinstance(it.old, int) else str(it.old)[:24]
        n = '%#x' % it.new if isinstance(it.new, int) else ('Via(%#x, %#x)' % it.new if isinstance(it.new, tuple) else str(it.new)[:24])
        out.append('  %-6s %-13s %-26s -> %-26s %s%s' % (it.conf, it.name, o, n, it.how, ('  !! ' + it.note) if it.note else ''))
    return out


if __name__ == '__main__':
    main()
