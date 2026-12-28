#!/usr/bin/env bash
# Corre o codigo do driver no PC contra um chip de toque e um PMIC a fingir.
set -euo pipefail
cd "$(dirname "$0")"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
python3 - "$T/t.c" <<'P'
import sys
s = open('../pltouch.c').read()
i = s.index('static void clock_up(PL_EXT *d) {')
j = s.index('static void pl_thread(PVOID ctx) {')
c = s[i:s.index('\n}\n', j) + 3]
for a, b in (('PsTerminateSystemThread(STATUS_SUCCESS);', 'return;'),
             ('ch[0] = (1U << 27)', 'ch[2] = 0; ch[0] = (1U << 27)'),
             ('__asm__ volatile("dsb sy" ::: "memory");', '')):
    assert a in c, a
    c = c.replace(a, b)
open(sys.argv[1], 'w').write(open('chip.inc').read() + c + open('fim.inc').read())
P
clang -fshort-wchar -w -O1 "$T/t.c" -o "$T/t"
timeout 100 "$T/t"
