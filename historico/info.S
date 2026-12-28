@ info.S - mostra registos no ecra do platina (ARM32, lancado pelo ABL)
.syntax unified
.arm
.equ FB,     0x9D400000
.equ W,      1080
.equ H,      2280
.equ SCALE,  16
.text
.global _start
_start:
    b       main
    .org    0x24
    .word   0x016f2818, 0, _end

main:
    cpsid   if
    adr     sp, stack_top
    mov     r11, r2                 @ ponteiro DTB dado pelo ABL
    ldr     r0, =FB                 @ limpar para preto
    ldr     r1, =0xFF000000
    ldr     r2, =(W*H)
1:  str     r1, [r0], #4
    subs    r2, r2, #1
    bne     1b

    mov     r10, #0                 @ numero da linha
    mrs     r0, cpsr
    bl      line
    mrc     p15, 0, r0, c1, c0, 0   @ SCTLR
    bl      line
    mrc     p15, 0, r0, c0, c0, 0   @ MIDR
    bl      line
    mov     r0, r11                 @ DTB
    bl      line
    adr     r0, _start              @ endereco onde fomos carregados
    bl      line
    mrc     p15, 0, r0, c14, c0, 0  @ CNTFRQ
    bl      line
    dsb     sy
2:  wfe
    b       2b

@ line: "N XXXXXXXX" (N = linha r10, r0 = valor)
line:
    push    {r4-r7, lr}
    mov     r4, r0
    mov     r0, r10
    mov     r1, #0
    bl      glyph
    mov     r5, #28
    mov     r6, #2
3:  lsr     r0, r4, r5
    and     r0, r0, #15
    mov     r1, r6
    bl      glyph
    add     r6, r6, #1
    subs    r5, r5, #4
    bpl     3b
    add     r10, r10, #1
    pop     {r4-r7, pc}

@ glyph: r0 = digito 0..15, r1 = coluna; linha em r10. Letra 3x5.
glyph:
    push    {r4-r9, lr}
    adr     r2, font
    add     r2, r2, r0, lsl #1
    ldrh    r4, [r2]                @ 15 bits, linha de cima primeiro
    mov     r2, #(4*SCALE)
    mul     r5, r1, r2
    add     r5, r5, #64             @ x inicial
    mov     r2, #(7*SCALE)
    mul     r6, r10, r2
    add     r6, r6, #200            @ y inicial
    mov     r7, #14                 @ bit atual
4:  lsr     r2, r4, r7
    tst     r2, #1
    beq     7f
    rsb     r2, r7, #14             @ indice 0..14
    mov     r3, #0                  @ r3 = linha, r2 = coluna
5:  cmp     r2, #3
    subge   r2, r2, #3
    addge   r3, r3, #1
    bge     5b
    mov     r8, #SCALE
    mla     r0, r2, r8, r5          @ px
    mla     r1, r3, r8, r6          @ py
    ldr     r8, =W
    mla     r0, r1, r8, r0
    ldr     r8, =FB
    add     r0, r8, r0, lsl #2
    mvn     r1, #0                  @ branco
    mov     r9, #SCALE
6:  mov     r8, #SCALE
8:  str     r1, [r0], #4
    subs    r8, r8, #1
    bne     8b
    add     r0, r0, #4096           @ (W-SCALE)*4 = 4256
    add     r0, r0, #160
    subs    r9, r9, #1
    bne     6b
7:  subs    r7, r7, #1
    bpl     4b
    pop     {r4-r9, pc}

    .ltorg
    .align  2
font:
    .hword 0x7B6F,0x2C97,0x73E7,0x73CF,0x5BC9,0x79CF,0x79EF,0x7249
    .hword 0x7BEF,0x7BCF,0x7BED,0x6BAE,0x7927,0x6B6E,0x79E7,0x79E4
    .align  3
    .space  256
stack_top:
    .align  3
_end:
