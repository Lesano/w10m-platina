#!/usr/bin/env bash
# Compila o ecra vermelho (corre no lugar do bugcheck do Windows) e mete-o no PlatinaBoot.c
set -euo pipefail
cd "$(dirname "$0")"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
F="-target thumbv7a-none-eabi -mthumb -mcpu=cortex-a15 -mfloat-abi=soft"
clang $F -Oz -ffreestanding -fno-builtin -fno-jump-tables -fropi -fno-unwind-tables -fno-exceptions -Wall -c live.c -o "$T/live.o"
clang $F -c head.s -o "$T/head.o"
printf 'SECTIONS { . = 0; .text : { %s(.text) *(.text*) *(.rodata*) } /DISCARD/ : { *(.ARM.exidx*) *(.ARM.attributes) } }\n' "*head.o" > "$T/l.ld"
ld.lld -T "$T/l.ld" "$T/head.o" "$T/live.o" -o "$T/all.elf"
llvm-objcopy -O binary -j .text "$T/all.elf" "$T/live.bin"
truncate -s %4 "$T/live.bin"
python3 - "$T/live.bin" <<'P'
import re, struct, sys
b = open(sys.argv[1], 'rb').read()
assert len(b) + 24 <= 3024, 'nao cabe no espaco livre do HAL: %d' % len(b)
w = ['0x%08X' % x for x in struct.unpack('<%dI' % (len(b) // 4), b)]
t = ''.join('  ' + ', '.join(w[i:i + 8]) + ',\n' for i in range(0, len(w), 8))
p = '../PlatinaPkg/Library/PlatinaBootLib/PlatinaBoot.c'
s = open(p).read()
n, k = re.subn(r'(STATIC CONST UINT32  mLive\[\] = \{\n).*?(\};)', lambda m: m[1] + t + m[2], s, flags=re.S)
assert k == 1
print('igual ao que ja la estava' if n == s else 'PlatinaBoot.c atualizado', len(b), 'bytes')
open(p, 'w').write(n)
P
