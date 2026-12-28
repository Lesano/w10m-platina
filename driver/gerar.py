"""Acerta o pltouch.sys (seccoes nao paginadas, soma de verificacao) e mete-o no instalador."""
import base64, hashlib, struct, textwrap

b = bytearray(open('pltouch.sys', 'rb').read())
pe = struct.unpack_from('<I', b, 0x3C)[0]
sec = pe + 24 + struct.unpack_from('<H', b, pe + 20)[0]
for i in range(struct.unpack_from('<H', b, pe + 6)[0]):
    o = sec + i * 40
    if b[o:o + 8].rstrip(b'\0') in (b'.text', b'.rdata', b'.data'):
        struct.pack_into('<I', b, o + 36, struct.unpack_from('<I', b, o + 36)[0] | 0x08000000)
struct.pack_into('<I', b, pe + 88, 0)
s = 0
for i in range(0, len(b), 2):
    s += b[i] | (b[i + 1] << 8 if i + 1 < len(b) else 0)
    s = (s & 0xFFFF) + (s >> 16)
struct.pack_into('<I', b, pe + 88, s + len(b))
open('pltouch.sys', 'wb').write(b)
sha = hashlib.sha256(b).hexdigest().upper()
t = open('instalar-toque.modelo.ps1').read()
t = t.replace('@@B64@@', '\n'.join(textwrap.wrap(base64.b64encode(b).decode(), 120))).replace('@@SHA@@', sha)
t.encode('ascii')
open('../cartao/instalar-toque.ps1', 'w').write(t)
print('pltouch.sys', len(b), 'bytes', sha)
