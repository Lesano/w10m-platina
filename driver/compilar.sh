#!/usr/bin/env bash
# Compila o pltouch.sys e volta a gerar cartao/instalar-toque.ps1 com o driver dentro.
# Precisa de: clang lld llvm python3
set -euo pipefail
cd "$(dirname "$0")"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
DLLTOOL="$(command -v llvm-dlltool || ls /usr/bin/llvm-dlltool-* 2>/dev/null | tail -1)"
LINK="$(command -v lld-link || ls /usr/bin/lld-link-* 2>/dev/null | tail -1)"
for l in ntoskrnl hal hidclass; do "$DLLTOOL" -m arm -d defs/$l.def -l "$T/$l.lib"; done
clang --target=thumbv7-pc-windows-msvc -mcpu=cortex-a15 -O2 -ffreestanding -fno-builtin \
  -fno-stack-protector -mno-implicit-float -Wall -Wextra -Werror -c pltouch.c -o "$T/pltouch.obj"
"$LINK" /machine:arm /subsystem:native,10.00 /driver /entry:DriverEntry \
  /nodefaultlib /base:0x10000 /align:0x1000 /filealign:0x200 \
  /tsaware:no /largeaddressaware /release /timestamp:1798431059 /out:pltouch.sys "$T/pltouch.obj" \
  "$T/ntoskrnl.lib" "$T/hal.lib" "$T/hidclass.lib"
python3 gerar.py
