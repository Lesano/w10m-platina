import base64,textwrap
B={k:'\n'.join(textwrap.wrap(base64.b64encode(open('t%d.bin'%k,'rb').read()).decode(),110)) for k in(1,2,3)}
s='''#!/usr/bin/env python3
"""Teste minimo do PSCI no Mi 8 Lite, sem UEFI. So usa a RAM: nao grava nada no telemovel.
Uso (WSL):  python3 psci.py ~/platina.dtb
Cria teste1.img, teste2.img e teste3.img em C:\\\\platform-tools"""
import base64, os, struct, subprocess, sys, tempfile

T = {
'''+''.join("    %d: '''%s''',\n"%(k,v) for k,v in B.items())+'''}

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dtb = open(sys.argv[1], 'rb').read()
    if dtb[:4] != b'\\xd0\\x0d\\xfe\\xed':
        sys.exit('Isso nao e um DTB')
    out = '/mnt/c/platform-tools'
    if not os.path.isdir(out):
        out = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        rd = os.path.join(d, 'ramdisk')
        open(rd, 'wb').write(bytes(4096))
        for n, b in T.items():
            code = base64.b64decode(b)
            code += bytes(-len(code) % 4)
            # o cabecalho diz onde comeca o DTB
            code = code[:0x2C] + struct.pack('<I', len(code)) + code[0x30:]
            k = os.path.join(d, 'kernel')
            open(k, 'wb').write(code + dtb)
            img = os.path.join(d, 'teste%d.img' % n)
            subprocess.run(['abootimg', '--create', img, '-k', k, '-r', rd], check=True)
            open(os.path.join(out, 'teste%d.img' % n), 'wb').write(open(img, 'rb').read())
    print('Criados teste1.img, teste2.img e teste3.img em ' + out)

main()
'''
open('../psci.py','w').write(s)
