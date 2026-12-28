#!/usr/bin/env python3
"""Extrai de uma imagem NTFS (MainOS.img) os ficheiros de arranque, descomprimindo
os que estao em formato WOF (XPRESS). Uso: wofx.py MainOS.img pasta_de_saida [caminho ...]
Com caminhos (ex.: Windows/System32/hal.dll) extrai so esses."""
import ctypes, os, re, struct, subprocess as sp, sys, tempfile

CSRC = r'''
#include <stdint.h>
#include <string.h>
/* MS-XCA, LZ77+Huffman, um so bloco (ate 64 KiB) */
int xh(const uint8_t *in, uint32_t n, uint8_t *out, uint32_t size) {
  static __thread uint16_t tab[32768];
  uint8_t len[512]; uint32_t p = 256, o = 0, next = 0, code = 0;
  if (n < 260) return -1;
  for (int i = 0; i < 256; i++) { len[2*i] = in[i] & 15; len[2*i+1] = in[i] >> 4; }
  for (int l = 1; l <= 15; l++)
    for (int s = 0; s < 512; s++) if (len[s] == l) {
      uint32_t c = 1u << (15 - l);
      if (code + c > 32768) return -2;
      for (uint32_t k = 0; k < c; k++) tab[code + k] = (uint16_t)s;
      code += c;
    }
  if (code != 32768) return -3;
  int extra = 16;
#define RD16() (p + 2 <= n ? (p += 2, (uint32_t)(in[p-2] | in[p-1] << 8)) : (p += 2, 0u))
#define EAT(k) do { int q = (k); next = q ? next << q : next; extra -= q; if (extra < 0) { next |= RD16() << -extra; extra += 16; } } while (0)
  next = RD16() << 16; next |= RD16();
  while (o < size) {
    uint32_t s = tab[next >> 17]; EAT(len[s]);
    if (s < 256) { out[o++] = (uint8_t)s; continue; }
    s -= 256; uint32_t ml = s & 15, ob = s >> 4;
    if (ml == 15) {
      if (p >= n) return -4;
      ml = in[p++];
      if (ml == 255) { ml = RD16(); if (ml < 15) return -5; ml -= 15; }
      ml += 15;
    }
    ml += 3;
    uint32_t off = (ob ? next >> (32 - ob) : 0) + (1u << ob); EAT(ob);
    if (off > o || ml > size - o) return -6;
    while (ml--) { out[o] = out[o - off]; o++; }
  }
  return 0;
}
'''

def build():
    d = tempfile.mkdtemp()
    open(d + '/x.c', 'w').write(CSRC)
    sp.run(['gcc', '-O2', '-shared', '-fPIC', '-o', d + '/x.so', d + '/x.c'], check=True)
    f = ctypes.CDLL(d + '/x.so').xh
    f.argtypes = [ctypes.c_char_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32]
    return f

xh = build()

class Ntfs:
    def __init__(self, path):
        self.f = open(path, 'rb')
        bs = self.f.read(4096)
        if bs[3:7] != b'NTFS':
            sys.exit('nao e uma imagem NTFS')
        self.clus = struct.unpack_from('<H', bs, 11)[0] * bs[13]
        c = struct.unpack_from('<b', bs, 0x40)[0]
        self.rec = self.clus * c if c > 0 else 1 << -c
        self.f.seek(struct.unpack_from('<Q', bs, 0x30)[0] * self.clus)
        r0 = self.fix(self.f.read(self.rec))
        self.mft = b''
        self.mft = self.stream([a for a in self.attrs(r0) if a[0] == 0x80 and a[1] == ''])
        self.names, self.kids = {}, {}
        for n in range(len(self.mft) // self.rec):
            r = self.record(n)
            if r is None or not struct.unpack_from('<H', r, 0x16)[0] & 1:
                continue
            base = struct.unpack_from('<Q', r, 0x20)[0] & 0xFFFFFFFFFFFF
            for t, _, a in self.attrs(r):
                if t == 0x30:
                    v = a[struct.unpack_from('<H', a, 0x14)[0]:]
                    if v[0x41] != 2:
                        par = struct.unpack_from('<Q', v)[0] & 0xFFFFFFFFFFFF
                        name = v[0x42:0x42 + 2 * v[0x40]].decode('utf-16le')
                        self.kids.setdefault(par, {})[name.lower()] = (name, base or n)

    @staticmethod
    def fix(r):
        if r[:4] != b'FILE':
            return None
        r = bytearray(r)
        uo, uc = struct.unpack_from('<HH', r, 4)
        for i in range(1, uc):
            e = i * 512 - 2
            if e + 2 > len(r):
                break
            if r[e:e + 2] != r[uo:uo + 2]:
                return None
            r[e:e + 2] = r[uo + 2 * i:uo + 2 * i + 2]
        return bytes(r)

    def record(self, n):
        return self.fix(self.mft[n * self.rec:(n + 1) * self.rec])

    @staticmethod
    def attrs(r):
        o, out = struct.unpack_from('<H', r, 0x14)[0], []
        while o + 8 <= len(r):
            t, l = struct.unpack_from('<II', r, o)
            if t == 0xFFFFFFFF or not l:
                break
            a = r[o:o + l]
            no = struct.unpack_from('<H', a, 10)[0]
            out.append((t, a[no:no + 2 * a[9]].decode('utf-16le'), a))
            o += l
        return out

    def all_attrs(self, n):
        out = self.attrs(self.record(n))
        lst = [a for a in out if a[0] == 0x20]
        if lst:
            d, seen, o = self.stream(lst), {n}, 0
            while o + 26 <= len(d):
                l = struct.unpack_from('<H', d, o + 4)[0]
                ref = struct.unpack_from('<Q', d, o + 16)[0] & 0xFFFFFFFFFFFF
                if ref not in seen:
                    seen.add(ref)
                    out += self.attrs(self.record(ref))
                o += l or 1 << 30
        return out

    def stream(self, parts):
        a = parts[0][2]
        if not a[8]:
            l, o = struct.unpack_from('<IH', a, 16)
            return a[o:o + l]
        parts = sorted((p[2] for p in parts), key=lambda x: struct.unpack_from('<Q', x, 16)[0])
        size, valid = struct.unpack_from('<QQ', parts[0], 0x30)
        if any(struct.unpack_from('<H', p, 12)[0] & 0x4001 for p in parts):
            raise ValueError('compressao NTFS classica nao suportada')
        out = bytearray()
        for a in parts:
            o, lcn = struct.unpack_from('<H', a, 0x20)[0], 0
            while o < len(a) and a[o]:
                ls, os_ = a[o] & 15, a[o] >> 4
                cnt = int.from_bytes(a[o + 1:o + 1 + ls], 'little')
                take = max(0, min(cnt * self.clus, size - len(out)))
                if os_:
                    lcn += int.from_bytes(a[o + 1 + ls:o + 1 + ls + os_], 'little', signed=True)
                    self.f.seek(lcn * self.clus)
                    out += self.f.read(take)
                else:
                    out += bytes(take)
                o += 1 + ls + os_
        out = out[:size]
        if valid < size:
            out[valid:] = bytes(size - valid)
        return bytes(out)

    def find(self, path):
        n, real = 5, []
        for part in path.replace('\\', '/').strip('/').split('/'):
            if part.lower() not in self.kids.get(n, {}):
                return None
            name, n = self.kids[n][part.lower()]
            real.append(name)
        return '/'.join(real), n

    def read(self, n):
        at = self.all_attrs(n)
        data = [a for a in at if a[0] == 0x80 and a[1] == '']
        wof = [a for a in at if a[0] == 0x80 and a[1] == 'WofCompressedData']
        if not wof:
            return self.stream(data) if data else b''
        rp = self.stream([a for a in at if a[0] == 0xC0])
        alg = struct.unpack_from('<I', rp, 20)[0]
        chunk = {0: 4096, 2: 8192, 3: 16384}.get(alg)
        if not chunk:
            raise ValueError('formato LZX nao suportado')
        size = min(struct.unpack_from('<Q', a[2], 0x30)[0] for a in data
                   if struct.unpack_from('<Q', a[2], 16)[0] == 0)
        c = self.stream(wof)
        cnt = (size + chunk - 1) // chunk
        tab = [0] + list(struct.unpack_from('<%dI' % (cnt - 1), c)) + [len(c) - 4 * (cnt - 1)]
        base, out = 4 * (cnt - 1), []
        for i in range(cnt):
            u, x = min(chunk, size - i * chunk), c[base + tab[i]:base + tab[i + 1]]
            if len(x) != u:
                buf = ctypes.create_string_buffer(u)
                e = xh(x, len(x), buf, u)
                if e:
                    raise ValueError('bloco %d corrompido (%d)' % (i, e))
                x = buf.raw
            out.append(x)
        return b''.join(out)

def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    fs, dst = Ntfs(sys.argv[1]), sys.argv[2]
    todo, bad = sys.argv[3:], 0
    if not todo:
        top = re.compile(r'(ntoskrnl\.exe|hal.*\.dll|kd.*\.dll|pshed\.dll|bootvid\.dll|ci\.dll|'
                         r'apisetschema\.dll|mcupdate.*\.dll|.*\.nls|.*\.sys|winload.*|winresume.*)$')
        for d, rx in (('Windows/System32', top), ('Windows/System32/drivers', None),
                      ('Windows/System32/config', None), ('Windows/System32/Boot', None),
                      ('Windows/System32/CodeIntegrity', None), ('Windows/AppPatch', None),
                      ('Windows/INF', re.compile(r'errata\.inf$')), ('Windows/Fonts', re.compile(r'vgaoem|.*\.fon$'))):
            r = fs.find(d)
            for k, (name, n) in sorted(fs.kids.get(r[1], {}).items() if r else []):
                if n not in fs.kids and (rx is None or rx.match(k)):
                    todo.append(r[0] + '/' + name)
    total = done = 0
    for p in todo:
        r = fs.find(p)
        if not r:
            print('nao existe:', p); bad += 1
            continue
        try:
            b = fs.read(r[1])
        except (ValueError, IndexError, struct.error) as e:
            print('falhou:', p, e); bad += 1
            continue
        o = os.path.join(dst, r[0])
        os.makedirs(os.path.dirname(o), exist_ok=True)
        open(o, 'wb').write(b)
        total += len(b); done += 1
    print('%d ficheiros, %.1f MiB, %d problemas' % (done, total / 1048576, bad))

main()
