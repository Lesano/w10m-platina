#!/usr/bin/env python3
"""Cria disk.img (32 MiB, GPT) com o arranque do W10M. Uso: mkdisk.py MainOS_montada EFIESP.img disk.img"""
import os, shutil, struct, subprocess as sp, sys, tempfile
import hivex

mnt, esp, disk = sys.argv[1:4]

def find(path):
    cur = mnt
    for part in path.replace('\\', '/').split('/'):
        if not part:
            continue
        names = {n.lower(): n for n in os.listdir(cur)} if os.path.isdir(cur) else {}
        if part.lower() not in names:
            return None
        cur = os.path.join(cur, names[part.lower()])
    return cur

def imports(data):
    try:
        pe = struct.unpack_from('<I', data, 0x3c)[0]
        nsec, optsize = struct.unpack_from('<H', data, pe + 6)[0], struct.unpack_from('<H', data, pe + 20)[0]
        opt = pe + 24
        rva = struct.unpack_from('<I', data, opt + 104)[0]   # PE32: tabela de imports
        secs = [struct.unpack_from('<IIII', data, opt + optsize + 40 * i + 8) for i in range(nsec)]
        def off(r):
            for vs, va, rs, ro in secs:
                if va <= r < va + max(vs, rs):
                    return r - va + ro
            raise ValueError
        out, o = [], off(rva)
        while True:
            name = struct.unpack_from('<I', data, o + 12)[0]
            if not name:
                return out
            n = off(name)
            out.append(data[n:data.index(b'\0', n)].decode())
            o += 20
    except (ValueError, struct.error):
        return []

files, missing = {}, []

def add(path, needed=True):
    key = path.lower()
    if key in files:
        return
    real = find(path)
    if not real or not os.path.isfile(real):
        if needed:
            missing.append(path)
        return
    data = open(real, 'rb').read()
    files[key] = (path, real)
    if data[:2] != b'MZ':
        return
    for dll in imports(data):
        if dll.lower().startswith(('api-', 'ext-')):
            continue
        for d in ('Windows/System32/', 'Windows/System32/drivers/'):
            if find(d + dll):
                add(d + dll)
                break
        else:
            missing.append('import ' + dll)

S = 'Windows/System32/'
for n in ('config/SYSTEM', 'ntoskrnl.exe', 'hal.dll', 'Boot/winload.efi', 'c_1252.nls', 'c_437.nls', 'l_intl.nls'):
    add(S + n)
for n in ('kdcom.dll', 'kd.dll', 'kdstub.dll', 'kdusb.dll', 'pshed.dll', 'bootvid.dll', 'ci.dll', 'apisetschema.dll', 'CodeIntegrity/driver.stl'):
    add(S + n, False)
add('Windows/AppPatch/drvmain.sdb', False)
for n in ('werkernel', 'clfs', 'tm', 'msrpc', 'ksecdd', 'fastfat', 'cng', 'clipsp', 'cmimcext', 'ntosext'):
    add(S + 'drivers/%s.sys' % n, False)
for n in os.listdir(find(S + 'drivers')):
    if n.lower().startswith(('ufn', 'ufx')) and n.lower().endswith('.sys'):
        add(S + 'drivers/' + n, False)
add('Windows/INF/errata.inf', False)

h = hivex.Hivex(find(S + 'config/SYSTEM'))
def values(node):
    return {h.value_key(v).lower(): v for v in h.node_values(node)}
root = h.root()
cur = h.value_dword(values(h.node_get_child(root, 'Select'))['default'])
services = h.node_get_child(h.node_get_child(root, 'ControlSet%03d' % cur), 'Services')
count = 0
for s in h.node_children(services):
    v = values(s)
    if 'start' not in v or 'type' not in v or h.value_dword(v['start']) != 0 or h.value_dword(v['type']) not in (1, 2):
        continue
    img = h.value_string(v['imagepath']) if 'imagepath' in v else 'System32\\drivers\\%s.sys' % h.node_name(s)
    img = img.replace('\\', '/')
    for prefix in ('/??/c:/windows/', '/systemroot/'):
        if img.lower().startswith(prefix):
            img = img[len(prefix):]
    count += 1
    add('Windows/' + img, False)

# drivers do Snapdragon 810: desativados na copia do registo
tmpsys = tempfile.mktemp()
key = (S + 'config/SYSTEM').lower()
shutil.copyfile(files[key][1], tmpsys)
w = hivex.Hivex(tmpsys, write=True)
svc = w.node_get_child(w.node_get_child(w.root(), 'ControlSet%03d' % cur), 'Services')
for name in ('qcpep', 'qcPILC', 'qcpmic', 'qcscm', 'qcspmi', 'QcTrEE', 'QcUsbFnSSFilter'):
    n = w.node_get_child(svc, name)
    if n:
        w.node_set_value(n, {'key': 'Start', 't': 4, 'value': struct.pack('<I', 4)})
        print('desativado:', name)
w.commit(None)
files[key] = (S + 'config/SYSTEM', tmpsys)

total = sum(os.path.getsize(r) for _, r in files.values())
print('%d drivers de arranque, %d ficheiros, %.1f MiB' % (count, len(files), total / 1048576))
for m in sorted(set(missing)):
    print('  em falta:', m)

def run(*a):
    sp.run(a, check=True)

tmp = tempfile.mkdtemp()
run('mcopy', '-s', '-n', '-i', esp, '::/EFI', tmp + '/')
open(tmp + '/fix.reg', 'w').write("""Windows Registry Editor Version 5.00

[-\\Objects\\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\\Elements\\24000002]

[-\\Objects\\{9dea862c-5cdd-4e70-acc1-f32b344d4795}\\Elements\\14000006]

[-\\Objects\\{6efb52bf-1766-41db-a6b3-0ee5eff72bd7}\\Elements\\14000006]

[\\Objects\\{7619dcc9-fafe-11d9-b411-000476eba25f}\\Elements\\16000048]
"Element"=hex(3):01

[\\Objects\\{7619dcc9-fafe-11d9-b411-000476eba25f}\\Elements\\16000049]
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
