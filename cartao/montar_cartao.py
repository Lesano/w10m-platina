#!/usr/bin/env python3
"""Monta o disco do Windows 10 Mobile (HP Elite x3) para o microSD.
Uso: montar_cartao.py imagem.ffu saida.bin
A saida e gravada no cartao pelo gravar-cartao.ps1."""
import os, struct, subprocess as sp, sys, tempfile, uuid, zlib

class Ffu:
    def __init__(s, path):
        s.f = f = open(path, 'rb')
        al = lambda n, a: (n + a - 1) // a * a
        cb, sig, ck, _, cat, hsh = struct.unpack('<I12sIIII', f.read(32))
        if sig != b'SignedImage ':
            sys.exit('nao e uma FFU')
        ck *= 1024
        pos = al(cb + cat + hsh, ck)
        f.seek(pos)
        cb, sig, man, _ = struct.unpack('<I12sII', f.read(24))
        pos = al(pos + cb + man, ck)
        f.seek(pos)
        h = f.read(248)
        if struct.unpack_from('<H', h, 4)[0] != 1:
            sys.exit('versao de FFU nao suportada')
        s.bs, wc, wl, _, vl = struct.unpack_from('<5I', h, 204)
        f.seek(pos + 248 + vl)
        d, src, o, s.map, s.new = f.read(wl), al(pos + 248 + vl + wl, s.bs), 0, {}, {}
        for _ in range(wc):
            nl, nb = struct.unpack_from('<II', d, o)
            o += 8
            for _ in range(nl):
                m, ix = struct.unpack_from('<II', d, o)
                o += 8
                if m == 0:
                    for i in range(nb):
                        s.map[ix + i] = src + i * s.bs
            src += nb * s.bs

    def block(s, b):
        if b in s.new:
            return bytes(s.new[b])
        if b in s.map:
            s.f.seek(s.map[b])
            return s.f.read(s.bs)
        return bytes(s.bs)

    def read(s, off, n):
        out = b''.join(s.block(b) for b in range(off // s.bs, (off + n - 1) // s.bs + 1))
        return out[off % s.bs:off % s.bs + n]

    def write(s, off, data):
        i = 0
        while i < len(data):
            b, k = divmod(off + i, s.bs)
            n = min(s.bs - k, len(data) - i)
            if b not in s.new:
                s.new[b] = bytearray(s.block(b))
            s.new[b][k:k + n] = data[i:i + n]
            i += n

class Ntfs:
    def __init__(s, disk, start):
        s.d, s.o = disk, start
        b = disk.read(start, 512)
        if b[3:7] != b'NTFS':
            sys.exit('particao NTFS inesperada')
        s.cl = struct.unpack_from('<H', b, 11)[0] * b[13]
        c = struct.unpack_from('<b', b, 64)[0]
        s.rs = s.cl * c if c > 0 else 1 << -c
        s.mft = [(struct.unpack_from('<Q', b, 48)[0] * s.cl, s.rs)]
        s.mft = s.runs(s.data(s.rec(0)))

    def rec(s, n):
        r = bytearray(s.get(s.mft, n * s.rs, s.rs))
        if r[:4] != b'FILE':
            return None
        u, c = struct.unpack_from('<HH', r, 4)
        for i in range(1, c):
            if r[i * 512 - 2:i * 512] != r[u:u + 2]:
                sys.exit('registo NTFS danificado')
            r[i * 512 - 2:i * 512] = r[u + 2 * i:u + 2 * i + 2]
        return bytes(r)

    @staticmethod
    def attrs(r):
        o = struct.unpack_from('<H', r, 20)[0]
        while True:
            t, l = struct.unpack_from('<II', r, o)
            if t == 0xFFFFFFFF or not l:
                return
            yield t, r[o:o + l]
            o += l

    def data(s, r):
        a = [a for t, a in s.attrs(r) if t == 0x80 and a[9] == 0]
        if len(a) != 1 or not a[0][8]:
            sys.exit('ficheiro NTFS num formato inesperado')
        return a[0]

    def runs(s, a):
        o, lcn, out = struct.unpack_from('<H', a, 32)[0], 0, []
        while a[o]:
            x, y = a[o] & 15, a[o] >> 4
            n = int.from_bytes(a[o + 1:o + 1 + x], 'little')
            if not y:
                sys.exit('ficheiro com buracos')
            lcn += int.from_bytes(a[o + 1 + x:o + 1 + x + y], 'little', signed=True)
            out.append((lcn * s.cl, n * s.cl))
            o += 1 + x + y
        return out

    def spans(s, runs, off, n):
        for p, l in runs:
            if n and off < l:
                k = min(n, l - off)
                yield s.o + p + off, k
                n, off = n - k, 0
            else:
                off -= l if n else 0
        if n:
            sys.exit('leitura fora do ficheiro')

    def get(s, runs, off, n):
        return b''.join(s.d.read(p, k) for p, k in s.spans(runs, off, n))

    def file(s, path):
        want, n = path.lower().split('/'), 5
        kids = {}
        for i in range(sum(l for _, l in s.mft) // s.rs):
            if s.get(s.mft, i * s.rs, 4) != b'FILE':
                continue
            r = s.rec(i)
            if not r[22] & 1 or struct.unpack_from('<Q', r, 32)[0]:
                continue
            for t, a in s.attrs(r):
                if t == 0x30:
                    v = a[struct.unpack_from('<H', a, 20)[0]:]
                    kids[(int.from_bytes(v[:6], 'little'), v[66:66 + 2 * v[64]].decode('utf-16le').lower())] = i
        for w in want:
            n = kids[(n, w)]
        a = s.data(s.rec(n))
        return s.runs(a), struct.unpack_from('<Q', a, 48)[0]

class Hive:
    def __init__(s, d):
        if d[:4] != b'regf' or d[4:8] != d[8:12]:
            sys.exit('registo SYSTEM inesperado')
        s.d, s.root = d, struct.unpack_from('<I', d, 36)[0]

    def cell(s, o):
        o += 4096
        return s.d[o + 4:o - struct.unpack_from('<i', s.d, o)[0]]

    def list(s, o):
        k, r = s.cell(o), []
        for i in range(struct.unpack_from('<H', k, 2)[0]):
            if k[:2] in (b'lf', b'lh'):
                r.append(struct.unpack_from('<I', k, 4 + 8 * i)[0])
            elif k[:2] == b'li':
                r.append(struct.unpack_from('<I', k, 4 + 4 * i)[0])
            else:
                r += s.list(struct.unpack_from('<I', k, 4 + 4 * i)[0])
        return r

    def keys(s, o):
        out, k = {}, s.cell(o)
        for x in s.list(struct.unpack_from('<I', k, 28)[0]) if struct.unpack_from('<I', k, 20)[0] else []:
            c = s.cell(x)
            nm = c[76:76 + struct.unpack_from('<H', c, 72)[0]]
            out[nm.decode('latin1' if c[2] & 32 else 'utf-16le').lower()] = x
        return out

    def dwords(s, o):
        """nome -> (valor, posicao no ficheiro)"""
        k, out = s.cell(o), {}
        n, l = struct.unpack_from('<II', k, 36)
        for i in range(n):
            vo = struct.unpack_from('<I', s.cell(l), 4 * i)[0]
            v = s.cell(vo)
            nl, sz, val, t, fl = struct.unpack_from('<HIIIH', v, 2)
            if t == 4 and sz == 0x80000004:
                out[v[20:20 + nl].decode('latin1' if fl & 1 else 'utf-16le').lower()] = (val, 4096 + vo + 12)
        return out

BCD = r"""Windows Registry Editor Version 5.00

[-\Objects\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\Elements\24000002]

[-\Objects\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\Elements\14000006]

[-\Objects\{6efb52bf-1766-41db-a6b3-0ee5eff72bd7}\Elements\14000006]

[\Objects\{7619dcc9-fafe-11d9-b411-000476eba25f}\Elements\16000048]
"Element"=hex(3):01

[\Objects\{7619dcc9-fafe-11d9-b411-000476eba25f}\Elements\16000049]
"Element"=hex(3):01
"""

def services(disk, start):
    fs = Ntfs(disk, start)
    runs, size = fs.file('Windows/System32/config/SYSTEM')
    h = Hive(fs.get(runs, 0, size))
    want, off, on = [], [], []
    sel = h.dwords(h.keys(h.root)['select'])['default'][0]
    for n, o in h.keys(h.keys(h.keys(h.root)['controlset%03d' % sel])['services']).items():
        v = h.dwords(o).get('start')
        if v and v[0] in (0, 1) and n.startswith(('qc', 'ufn', 'storufs')):
            want.append((v[1], 4)); off.append(n)
        elif v and n in ('sdbus', 'sdstor'):
            want.append((v[1], 0)); on.append(n)
    if sorted(on) != ['sdbus', 'sdstor'] or 'storufs' not in off:
        sys.exit('servicos em falta no registo')
    for pos, val in want:
        (p, k), = fs.spans(runs, pos, 4)
        disk.write(p, struct.pack('<I', val))
    if h.__class__(fs.get(runs, 0, size)).d == h.d:
        sys.exit('o registo nao ficou alterado')
    print('desativados:', ', '.join(sorted(off)))
    print('no arranque:', ', '.join(sorted(on)))
    return fs

def bcd(disk, start, size):
    env = dict(os.environ, MTOOLS_SKIP_CHECK='1')
    with tempfile.TemporaryDirectory() as t:
        open(t + '/e.img', 'wb').write(disk.read(start, size))
        open(t + '/f.reg', 'w').write(BCD)
        w = '::/EFI/Microsoft/boot/BCD'
        sp.run(['mcopy', '-n', '-i', t + '/e.img', w, t + '/BCD'], check=True, env=env)
        sp.run(['hivexregedit', '--merge', t + '/BCD', t + '/f.reg'], check=True)
        sp.run(['mcopy', '-o', '-i', t + '/e.img', t + '/BCD', w], check=True, env=env)
        disk.write(start, open(t + '/e.img', 'rb').read())
    print('BCD ajustada')

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    disk = Ffu(sys.argv[1])
    g = disk.read(512, 512)
    last, ent, cnt, sz = (struct.unpack_from('<Q', g, 32)[0], *struct.unpack_from('<QII', g, 72))
    if g[:8] != b'EFI PART' or uuid.UUID(bytes_le=g[56:72]) != uuid.UUID('ae420040-13dd-41f2-ae7f-0dc35854c8d7'):
        sys.exit('GPT inesperada')
    tab, part = disk.read(ent * 512, cnt * sz), {}
    for i in range(cnt):
        a, b = struct.unpack_from('<QQ', tab, i * sz + 32)
        if b:
            part[tab[i * sz + 56:i * sz + 128].decode('utf-16le').rstrip('\0')] = (a * 512, (b - a + 1) * 512)

    vols = [services(disk, part['MainOS'][0]), Ntfs(disk, part['Data'][0])]
    bcd(disk, *part['EFIESP'])

    # copia da GPT no fim do disco
    t = last - 32
    h = bytearray(g[:92])
    struct.pack_into('<QQ', h, 24, last, 1)
    struct.pack_into('<Q', h, 72, t)
    struct.pack_into('<I', h, 16, 0)
    struct.pack_into('<I', h, 16, zlib.crc32(bytes(h)))
    disk.write(t * 512, tab)
    disk.write(last * 512, bytes(h) + bytes(420))

    # zonas que a FFU nao traz mas que tem de ficar a zeros
    todo, extra = set(disk.map) | set(disk.new) | set(range(part['MainOS'][0] // disk.bs)), 0
    for fs in vols:
        a = [a for t, a in fs.attrs(fs.rec(6)) if t == 0x80 and a[9] == 0][0]
        bm = fs.get(fs.runs(a), 0, struct.unpack_from('<Q', a, 48)[0])
        per = disk.bs // fs.cl // 8
        for i in range(0, len(bm), per):
            b = fs.o // disk.bs + i // per
            if b not in todo and any(bm[i:i + per]):
                todo.add(b); extra += 1
    todo = sorted(todo)
    print('%d blocos a zeros acrescentados; %d blocos, %.2f GB' % (extra, len(todo), len(todo) * disk.bs / 1e9))
    head = b'W10MSD01' + struct.pack('<II', disk.bs, len(todo)) + struct.pack('<%dI' % len(todo), *todo)
    if len(head) > disk.bs:
        sys.exit('indice grande demais')
    with open(sys.argv[2], 'wb') as o:
        o.write(head.ljust(disk.bs, b'\0'))
        for i, b in enumerate(todo):
            o.write(disk.block(b))
            if i % 500 == 0:
                print('\r  %3d%%' % (100 * i // len(todo)), end='', flush=True)
    print('\rPronto: %s (%.2f GB)' % (sys.argv[2], os.path.getsize(sys.argv[2]) / 1e9))

main()
