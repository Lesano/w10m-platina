#!/usr/bin/env python3
"""Cria disk.img (32 MiB, GPT) com o arranque do W10M do HP Elite x3.
Uso: mkdisk_x3.py pasta_do_wofx EFIESP.img disk.img"""
import os, shutil, struct, subprocess as sp, sys, tempfile
import hivex

if len(sys.argv) != 4:
    sys.exit(__doc__)
mnt, esp, disk = sys.argv[1:4]
S = 'Windows/System32/'
files, missing = {}, set()

def find(path):
    cur = mnt
    for part in path.replace('\\', '/').strip('/').split('/'):
        names = {n.lower(): n for n in os.listdir(cur)} if os.path.isdir(cur) else {}
        if part.lower() not in names:
            return None
        cur = os.path.join(cur, names[part.lower()])
    return cur

def imports(d):
    try:
        pe = struct.unpack_from('<I', d, 0x3c)[0]
        nsec, optsize = struct.unpack_from('<H', d, pe + 6)[0], struct.unpack_from('<H', d, pe + 20)[0]
        opt = pe + 24
        secs = [struct.unpack_from('<IIII', d, opt + optsize + 40 * i + 8) for i in range(nsec)]
        def off(r):
            for vs, va, rs, ro in secs:
                if va <= r < va + max(vs, rs):
                    return r - va + ro
            raise ValueError
        out, o = [], off(struct.unpack_from('<I', d, opt + 104)[0])
        while True:
            name = struct.unpack_from('<I', d, o + 12)[0]
            if not name:
                return out
            n = off(name)
            out.append(d[n:d.index(b'\0', n)].decode())
            o += 20
    except (ValueError, struct.error):
        return []

def add(path, needed=True):
    key = path.lower()
    if key in files:
        return
    real = find(path)
    if not real or not os.path.isfile(real):
        if needed:
            missing.add(path)
        return
    data = open(real, 'rb').read()
    files[key] = (path, real)
    if data[:2] == b'MZ':
        for dll in imports(data):
            if dll.lower().startswith(('api-', 'ext-')):
                continue
            for d in (S, S + 'drivers/'):
                if find(d + dll):
                    add(d + dll)
                    break
            else:
                missing.add('import ' + dll)

# registo: copia de trabalho
tmp = tempfile.mkdtemp()
hive = tmp + '/SYSTEM'
shutil.copyfile(find(S + 'config/SYSTEM'), hive)
os.chmod(hive, 0o644)
h = hivex.Hivex(hive, write=True)
def values(node):
    return {h.value_key(v).lower(): v for v in h.node_values(node)}
def sub(node, *names):
    for n in names:
        node = h.node_get_child(node, n)
    return node
cur = 'ControlSet%03d' % h.value_dword(values(sub(h.root(), 'Select'))['default'])
services, off_, boot = sub(h.root(), cur, 'Services'), [], []
for s in h.node_children(services):
    v, name = values(s), h.node_name(s)
    if 'start' not in v or 'type' not in v or h.value_dword(v['start']) != 0:
        continue
    if name.lower().startswith(('qc', 'ufn', 'storufs')):      # hardware do Snapdragon 820
        h.node_set_value(s, {'key': h.value_key(v['start']), 't': 4, 'value': struct.pack('<I', 4)})
        off_.append(name)
        continue
    img = h.value_string(v['imagepath']) if 'imagepath' in v else 'System32\\drivers\\%s.sys' % name
    img = img.replace('\\', '/')
    for prefix in ('/??/c:/windows/', '/systemroot/'):
        if img.lower().startswith(prefix):
            img = img[len(prefix):]
    boot.append((name, img))
nls = sub(h.root(), cur, 'Control', 'Nls')
def strings(node):
    return {h.value_key(x).lower(): h.value_string(x) for x in h.node_values(node) if h.value_type(x)[0] in (1, 2)}
cp, lang = strings(sub(nls, 'CodePage')), strings(sub(nls, 'Language'))
h.commit(None)

# confirmar que ficou mesmo escrito
h = hivex.Hivex(hive)
services = sub(h.root(), cur, 'Services')
for name in off_:
    if h.value_dword(values(sub(services, name))['start']) != 4:
        sys.exit('o registo nao ficou alterado: ' + name)
print('desativados:', ', '.join(off_))

files[(S + 'config/SYSTEM').lower()] = (S + 'config/SYSTEM', hive)
for n in ('ntoskrnl.exe', 'hal.dll', 'Boot/winload.efi', 'l_intl.nls'):
    add(S + n)
for n in ('kdcom.dll', 'kd.dll', 'kdstub.dll', 'pshed.dll', 'bootvid.dll', 'ci.dll', 'apisetschema.dll',
          'CodeIntegrity/driver.stl', 'CodeIntegrity/driversipolicy.p7b'):
    add(S + n, False)
for n in ('werkernel', 'clfs', 'tm', 'msrpc', 'ksecdd', 'fastfat', 'cng', 'clipsp', 'cmimcext', 'ntosext', 'cea'):
    add(S + 'drivers/%s.sys' % n, False)
for n in ('Windows/AppPatch/drvmain.sdb', 'Windows/INF/errata.inf'):
    add(n, False)
for n in (cp.get(cp.get('acp')), cp.get(cp.get('oemcp')), cp.get('oemhal'), lang.get(lang.get('default', '').lower())):
    if n:
        add(('Windows/Fonts/' if n.lower().endswith('.fon') else S) + n)
for name, img in boot:
    add('Windows/' + img)

total = sum(os.path.getsize(r) for _, r in files.values())
print('%d drivers de arranque, %d ficheiros, %.1f MiB' % (len(boot), len(files), total / 1048576))
for m in sorted(missing):
    print('  em falta:', m)
if total > 25 << 20:
    print('Grande demais para o disco (25 MiB). Maiores:')
    for s, p in sorted(((os.path.getsize(r), p) for p, r in files.values()), reverse=True)[:15]:
        print('  %8d %s' % (s, p))
    sys.exit(1)

def run(*a):
    sp.run(a, check=True)

run('mcopy', '-s', '-n', '-i', esp, '::/EFI', tmp + '/')
open(tmp + '/fix.reg', 'w').write(r"""Windows Registry Editor Version 5.00

[-\Objects\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\Elements\24000002]

[-\Objects\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\Elements\14000006]

[-\Objects\{6efb52bf-1766-41db-a6b3-0ee5eff72bd7}\Elements\14000006]

[\Objects\{7619dcc9-fafe-11d9-b411-000476eba25f}\Elements\16000048]
"Element"=hex(3):01

[\Objects\{7619dcc9-fafe-11d9-b411-000476eba25f}\Elements\16000049]
"Element"=hex(3):01
""")
run('hivexregedit', '--merge', tmp + '/EFI/Microsoft/boot/BCD', tmp + '/fix.reg')

open(disk, 'wb').truncate(32 << 20)
sp.run(['sgdisk', '-U', 'AE420040-13DD-41F2-AE7F-0DC35854C8D7',
        '-n', '1:2048:+10240', '-t', '1:EF00', '-u', '1:8183040A-8B44-4592-92F7-C6D9EE0560F7',
        '-n', '2:12288:65470', '-t', '2:0700', '-u', '2:A76B8CE2-0187-4C13-8FCA-8651C9B0620A', disk],
       check=True, stdout=sp.DEVNULL)
p1, p2 = disk + '@@1M', disk + '@@6M'
run('mformat', '-i', p1, '-T', '10240', '-h', '64', '-s', '32', '::')
run('mcopy', '-s', '-i', p1, tmp + '/EFI', '::/')
run('mformat', '-i', p2, '-T', '53183', '-h', '64', '-s', '32', '::')
made = set()
for _, (path, real) in sorted(files.items()):
    parts = path.split('/')
    for i in range(1, len(parts)):
        d = '/'.join(parts[:i])
        if d.lower() not in made:
            run('mmd', '-i', p2, '::/' + d)
            made.add(d.lower())
    run('mcopy', '-i', p2, real, '::/' + path)
print('Pronto:', disk)
