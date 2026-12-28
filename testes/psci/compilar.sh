#!/usr/bin/env bash
# Compila as tres variantes do teste PSCI (sem UEFI) e volta a gerar testes/psci.py
set -euo pipefail
cd "$(dirname "$0")"
C="clang -target armv7a-none-eabi"
$C -c sec.s -o sec.o
llvm-objcopy -O binary -j .text sec.o sec.bin
$C -c e.s -o e.o
for m in 1 2 3; do
  $C -DMODO=$m -marm -mfloat-abi=soft -mno-unaligned-access -ffreestanding -fno-builtin -fno-stack-protector -Os -Wall -Wextra -Werror -c m.c -o m$m.o
  ld.lld -T l.ld e.o m$m.o -o t$m.elf
  llvm-objcopy -O binary -j .head -j .text -j .data t$m.elf t$m.bin
done
python3 gen.py
rm -f *.o *.elf *.bin
