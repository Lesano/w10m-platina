#!/usr/bin/env python3
"""Apresenta ao Windows um ecra de 1080x1920, que ele conhece. Uso (em ~/edk2-arm32, depois do cartao6.py):
 cartao7.py        1080x1920, 128 linhas abaixo do topo (fora do recorte)
 cartao7.py fim    volta a 1080x2280"""
import re, sys

GOP = 'PlatinaPkg/Drivers/FbGopDxe/FbGopDxe.c'
BOOT = 'PlatinaPkg/Library/PlatinaBootLib/PlatinaBoot.c'

def main():
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != 'fim'):
        sys.exit(__doc__)
    on = len(sys.argv) == 1
    g, b = open(GOP).read(), open(BOOT).read()
    # 128 linhas x 4320 bytes = 0x87000, multiplo de uma pagina
    g, n1 = re.subn(r'#define FB_BASE +0x9D4\w+U', '#define FB_BASE    ' + ('0x9D487000U' if on else '0x9D400000U'), g)
    g, n2 = re.subn(r'#define FB_HEIGHT +\d+U', '#define FB_HEIGHT  ' + ('1920U' if on else '2280U'), g)
    # limpar o ecra todo antes de o Windows desenhar
    b, n3 = re.subn(r'for \(I = 1080 \* \d+; I < 1080 \* \d+; I\+\+\)', 'for (I = 1080 * 0; I < 1080 * 2280; I++)', b)
    if (n1, n2, n3) != (1, 1, 1) or 'Fb[I] = 0xFF000000;' not in b:
        sys.exit('Ficheiros diferentes do esperado: corre primeiro o cartao6.py')
    open(GOP, 'w').write(g)
    open(BOOT, 'w').write(b)
    print('Ecra: ' + ('1080x1920' if on else '1080x2280'))

main()
