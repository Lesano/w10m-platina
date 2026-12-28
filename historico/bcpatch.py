#!/usr/bin/env python3
"""Altera o ntoskrnl.exe dentro do disk.img: um bugcheck passa a esperar
<codigo & 0xFF> segundos e a reiniciar o telemovel (PSCI SYSTEM_RESET)."""
import os, struct, subprocess as sp, sys

disk = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/w10m/disk.img') + '@@6M'
inside, tmp = '::/Windows/System32/ntoskrnl.exe', '/tmp/ntoskrnl.patch'
sp.run(['mcopy', '-o', '-i', disk, inside, tmp], check=True, input=b'y\n')
d = bytearray(open(tmp, 'rb').read())

u16 = lambda o: struct.unpack_from('<H', d, o)[0]
u32 = lambda o: struct.unpack_from('<I', d, o)[0]
pe = u32(0x3c)
opt = pe + 24
table = opt + u16(pe + 20)
secs = [table + 40 * i for i in range(u16(pe + 6))]

def off(rva):
    for s in secs:
        vsize, va, rsize, raw = struct.unpack_from('<IIII', d, s + 8)
        if va <= rva < va + max(vsize, rsize):
            return rva - va + raw
    sys.exit('RVA fora das seccoes: %x' % rva)

exp = off(u32(opt + 96))
nnames = u32(exp + 24)
funcs, names, ords = off(u32(exp + 28)), off(u32(exp + 32)), off(u32(exp + 36))
want = {}
for i in range(nnames):
    n = off(u32(names + 4 * i))
    name = bytes(d[n:d.index(0, n)]).decode()
    if name in ('KeBugCheck', 'KeBugCheckEx'):
        want[name] = u32(funcs + 4 * u16(ords + 2 * i)) & ~1
if len(want) != 2:
    sys.exit('Nao encontrei KeBugCheck/KeBugCheckEx')

# Thumb-2: esperar (r0 & 0xFF) segundos pelo temporizador (19,2 MHz) e reiniciar
stub = struct.pack('<%dH' % 29,
    0xB673,                     # cpsid if
    0xF000, 0x04FF,             # and   r4, r0, #0xFF
    0xF64F, 0x0500,             # movw  r5, #0xF800
    0xF2C0, 0x1524,             # movt  r5, #0x0124
    0xFB04, 0xF405,             # mul   r4, r4, r5
    0xEC53, 0x2F0E,             # mrrc  p15, 0, r2, r3, c14
    0xEC57, 0x6F0E,             # 1: mrrc p15, 0, r6, r7, c14
    0x1AB0,                     # subs  r0, r6, r2
    0x42A0,                     # cmp   r0, r4
    0xD3FA,                     # blo   1b
    0xF240, 0x0009,             # movw  r0, #9
    0xF2C8, 0x4000,             # movt  r0, #0x8400
    0xF7F0, 0x8000,             # smc   #0
    0xE7FE,                     # b .
    0xBF00, 0xBF00, 0xBF00, 0xBF00, 0xBF00, 0xBF00)
if bytes(stub) in d:
    sys.exit('Este disco ja esta alterado')

for s in secs:                  # espaco livre no fim de uma seccao de codigo
    vsize, va, rsize, raw = struct.unpack_from('<IIII', d, s + 8)
    start = (vsize + 3) & ~3
    end = start + len(stub)
    if (u32(s + 36) & 0x20000000 and end <= rsize and end <= ((vsize + 0xFFF) & ~0xFFF)
            and not any(d[raw + start:raw + end])):
        break
else:
    sys.exit('Sem espaco livre no codigo do kernel')
d[raw + start:raw + end] = stub
struct.pack_into('<I', d, s + 8, end)
cave = va + start

def branch(site, dest):
    o = dest - (site + 4)
    sb, i1, i2 = (o >> 24) & 1, (o >> 23) & 1, (o >> 22) & 1
    j1, j2 = (i1 ^ sb) ^ 1, (i2 ^ sb) ^ 1
    return struct.pack('<HH', 0xF000 | (sb << 10) | ((o >> 12) & 0x3FF),
                       0x9000 | (j1 << 13) | (j2 << 11) | ((o >> 1) & 0x7FF))

for name, rva in want.items():
    p = off(rva)
    d[p:p + 4] = branch(rva, cave)
    print('alterado %s em %x -> %x' % (name, rva, cave))

# o winload confirma a soma de verificacao do ficheiro
struct.pack_into('<I', d, opt + 64, 0)
total = 0
for (w,) in struct.iter_unpack('<H', bytes(d) + b'\0' * (len(d) & 1)):
    total += w
    total = (total & 0xFFFF) + (total >> 16)
struct.pack_into('<I', d, opt + 64, ((total & 0xFFFF) + (total >> 16)) + len(d))
open(tmp, 'wb').write(d)
sp.run(['mcopy', '-o', '-i', disk, tmp, inside], check=True)
print('Pronto')
