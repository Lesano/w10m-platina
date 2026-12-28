@ O ABL carrega isto em 0x80008000. Copia o UEFI para 0x80200000 e salta.
.syntax unified
.arm
.equ FD_DEST, 0x80200000
.equ FD_SIZE, 0x00200000
.equ PAD,     0x400
.equ DISK_DEST, 0xA0000000
.equ DISK_SIZE, 0x03000000
.text
.global _start
_start:
    b       main
    .org    0x24
    .word   0x016f2818, 0, PAD + FD_SIZE    @ o DTB fica a seguir
main:
    cpsid   if
    @ procurar "linux,initrd-start" no DTB que o ABL entrega em r2
    mov     r11, r2
    mov     r9, #0
    ldr     r0, [r11]
    rev     r0, r0
    ldr     r1, =0xd00dfeed
    cmp     r0, r1
    bne     8f
    ldr     r4, [r11, #8]
    rev     r4, r4
    add     r4, r4, r11                     @ estrutura
    ldr     r5, [r11, #12]
    rev     r5, r5
    add     r5, r5, r11                     @ nomes
2:  ldr     r0, [r4], #4
    rev     r0, r0
    cmp     r0, #1                          @ inicio de no
    bne     3f
4:  ldr     r0, [r4], #4                    @ saltar o nome
    tst     r0, #0xff
    tstne   r0, #0xff00
    tstne   r0, #0xff0000
    tstne   r0, #0xff000000
    bne     4b
    b       2b
3:  cmp     r0, #3                          @ propriedade
    bne     5f
    ldr     r6, [r4], #4
    rev     r6, r6                          @ tamanho
    ldr     r7, [r4], #4
    rev     r7, r7
    add     r7, r7, r5
    adr     r8, prop
6:  ldrb    r0, [r7], #1
    ldrb    r1, [r8], #1
    cmp     r0, r1
    bne     7f
    cmp     r0, #0
    bne     6b
    add     r0, r4, r6
    ldr     r9, [r0, #-4]
    rev     r9, r9
    b       8f
7:  add     r4, r4, r6
    add     r4, r4, #3
    bic     r4, r4, #3
    b       2b
5:  cmp     r0, #9                          @ fim
    bne     2b
8:  ldr     r1, =0x9E000010                 @ guardar para o UEFI mostrar
    str     r9, [r1]
    ldr     r1, =DISK_DEST
    mov     r0, #0
    str     r0, [r1, #512]                  @ apagar restos de arranques antigos
    cmp     r9, #0
    beq     9f
    mov     r0, r9
    ldr     r2, =DISK_SIZE
0:  ldmia   r0!, {r3-r10}
    stmia   r1!, {r3-r10}
    subs    r2, r2, #32
    bne     0b
9:
    adr     r0, _start
    add     r0, r0, #PAD
    add     r0, r0, #FD_SIZE                @ fim da origem
    ldr     r1, =(FD_DEST + FD_SIZE)
    ldr     r2, =FD_SIZE
1:  ldmdb   r0!, {r3-r10}                   @ de tras para a frente (ha sobreposicao)
    stmdb   r1!, {r3-r10}
    subs    r2, r2, #32
    bne     1b
    ldr     r0, =0x9E000000                 @ limpar o estado da consola
    mov     r1, #0
    str     r1, [r0]
    dsb     sy
    mcr     p15, 0, r1, c7, c5, 0           @ invalidar I-cache
    dsb     sy
    isb     sy
    ldr     pc, =FD_DEST
    .ltorg
prop:
    .asciz  "linux,initrd-start"
    .align  2
    .org    PAD
