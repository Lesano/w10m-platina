#!/usr/bin/env python3
"""Prepara o arranque do UpdateOS (Windows minimo em RAM) do HP Elite x3.
Uso (em ~/edk2-arm32, depois do painel.py): updateos.py UpdateOS.wim EFIESP.img disk.img"""
import os, re, shutil, struct, subprocess as sp, sys, tempfile

if len(sys.argv) != 4:
    sys.exit(__doc__)
wim, esp, disk = sys.argv[1:4]
MB = 1 << 20

# ---- 1. disco de 48 MiB em vez de 32 no UEFI ----
def patch(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        if new in s:
            continue
        if old not in s:
            sys.exit('%s: nao encontrei "%s"' % (path, old))
        s = s.replace(old, new)
    open(path, 'w').write(s)

boot = 'PlatinaPkg/Library/PlatinaBootLib/PlatinaBoot.c'
patch('PlatinaPkg/Shim/shim.S', [('.equ DISK_SIZE, 0x02000000', '.equ DISK_SIZE, 0x03000000')])
patch('PlatinaPkg/build.sh', [('= 33554432 ]', '= 50331648 ]'), ('nao tem 32 MiB', 'nao tem 48 MiB')])
patch(boot, [('#define DISK_SIZE  0x02000000ULL', '#define DISK_SIZE  0x03000000ULL'),
             ('0xA2000000, 0x0E000000, EFI_MEMORY_WB', '0xA3000000, 0x0D000000, EFI_MEMORY_WB'),
             ('Mais 224 MB', 'Mais 208 MB')])
s = open(boot).read()
open(boot, 'w').write(s.replace('{ 0xA2000000, 0xB0000000 }', '{ 0xA3000000, 0xB0000000 }'))
if 'KeClockInterruptNotify' not in s:
    print('AVISO: o painel nao esta instalado (corre o painel.py antes deste)')

# ---- 2. registo do UpdateOS: desligar o hardware do Snapdragon 820 ----
import hivex

def run(*a, **k):
    sp.run(a, check=True, **k)

tmp = tempfile.mkdtemp()
w = tmp + '/UpdateOS.wim'
shutil.copyfile(wim, w)
os.chmod(w, 0o644)
run('wimextract', w, '1', '/Windows/System32/config/SYSTEM', '--dest-dir=' + tmp, stdout=sp.DEVNULL)
hive = tmp + '/SYSTEM'
os.chmod(hive, 0o644)

def values(h, node):
    return {h.value_key(v).lower(): v for v in h.node_values(node)}

def services(h):
    cur = h.value_dword(values(h, h.node_get_child(h.root(), 'Select'))['default'])
    return h.node_get_child(h.node_get_child(h.root(), 'ControlSet%03d' % cur), 'Services')

h = hivex.Hivex(hive, write=True)
off, on = [], []
for s in h.node_children(services(h)):
    v, name = values(h, s), h.node_name(s)
    if 'start' not in v or h.value_dword(v['start']) not in (0, 1):
        continue
    if name.lower().startswith(('qc', 'ufn', 'storufs')):
        h.node_set_value(s, {'key': h.value_key(v['start']), 't': 4, 'value': struct.pack('<I', 4)})
        off.append(name)
    elif h.value_dword(v['start']) == 0:
        on.append(name)
h.commit(None)
h = hivex.Hivex(hive)
for name in off:
    if h.value_dword(values(h, h.node_get_child(services(h), name))['start']) != 4:
        sys.exit('o registo nao ficou alterado: ' + name)
print('desativados:', ', '.join(off) or 'nenhum')
print('arranque:', ', '.join(on))
run('wimupdate', w, '1', '--check', '--rebuild',
    "--command=add '%s' '/Windows/System32/config/SYSTEM'" % hive)
print('UpdateOS.wim: %.1f MiB' % (os.path.getsize(w) / MB))

# ---- 3. BCD: arrancar a entrada "Boot from WIM" que ja existe ----
run('mcopy', '-s', '-n', '-i', esp, '::/EFI', '::/boot', tmp + '/')
WIMENTRY = '{311b88b5-9b30-491d-bad9-167ca3e2d417}'
sz = ','.join('%02x' % b for b in (WIMENTRY + '\0').encode('utf-16le'))
open(tmp + '/fix.reg', 'w').write(r"""Windows Registry Editor Version 5.00

[-\Objects\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\Elements\24000002]

[-\Objects\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\Elements\14000006]

[-\Objects\{6efb52bf-1766-41db-a6b3-0ee5eff72bd7}\Elements\14000006]

[\Objects\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\Elements\23000003]
"Element"=hex(1):@SZ@

[\Objects\@WIM@\Elements\16000048]
"Element"=hex(3):01

[\Objects\@WIM@\Elements\16000049]
"Element"=hex(3):01
""".replace('@SZ@', sz).replace('@WIM@', WIMENTRY))
run('hivexregedit', '--merge', tmp + '/EFI/Microsoft/boot/BCD', tmp + '/fix.reg')

# ---- 4. disco: EFIESP de 9 MiB + MainOS com o resto ----
P1, P2, END = 2048, 20480, 48 * 2048 - 34
if os.path.getsize(w) > (END - P2) * 512 - 300 * 1024:
    sys.exit('o UpdateOS.wim nao cabe na particao de %.1f MiB' % ((END - P2) / 2048))
open(disk, 'wb').truncate(48 * MB)
run('sgdisk', '-U', 'AE420040-13DD-41F2-AE7F-0DC35854C8D7',
    '-n', '1:%d:%d' % (P1, P2 - 1), '-t', '1:EF00', '-u', '1:8183040A-8B44-4592-92F7-C6D9EE0560F7',
    '-n', '2:%d:%d' % (P2, END), '-t', '2:0700', '-u', '2:A76B8CE2-0187-4C13-8FCA-8651C9B0620A', disk,
    stdout=sp.DEVNULL)
d1, d2 = disk + '@@1M', disk + '@@10M'
run('mformat', '-i', d1, '-T', str(P2 - P1), '-h', '64', '-s', '32', '::')
run('mcopy', '-s', '-i', d1, tmp + '/EFI', tmp + '/boot', '::/')
run('mformat', '-i', d2, '-T', str(END - P2 + 1), '-h', '64', '-s', '32', '::')
run('mmd', '-i', d2, '::/PROGRAMS', '::/PROGRAMS/UpdateOS')
run('mcopy', '-i', d2, w, '::/PROGRAMS/UpdateOS/UpdateOS.wim')
shutil.rmtree(tmp)
print('Pronto:', disk)
