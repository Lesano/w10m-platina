.syntax unified
.arch_extension sec
.arch_extension virt
.section .head,"ax"
.arm
.global _start
_start:
    b       go
    .org    0x24
    .word   0x016f2818, 0, _end - _start
go: cpsid   aif
    ldr     sp, =stack_top
    ldr     r0, =vec
    mcr     p15, 0, r0, c12, c0, 0
    isb     sy
    bl      main
1:  wfe
    b       1b
    .balign 32
vec:
    b       .
    b       u1
    b       u2
    b       u3
    b       u4
    b       u5
    b       u6
    b       u7
.macro H n
u\n: ldr    sp, =stack_top
    mov     r0, #\n
    mov     r1, lr
    mrs     r2, spsr
    b       fault
.endm
    H 1
    H 2
    H 3
    H 4
    H 5
    H 6
    H 7
.global sec_entry
sec_entry:
.incbin "sec.bin"
.balign 4
.global sec_end
sec_end:
    .ltorg
@ u32 call(fn,a1,a2,a3)
.macro CALL name, ins
.global \name
.type \name,%function
\name:
    push    {r4-r11, lr}
    mov     r4, #0
    mov     r5, #0
    mov     r6, #0
    mov     r7, #0
    dsb     sy
    \ins    #0
    pop     {r4-r11, pc}
.endm
.arm
.balign 4
CALL smc_arm, smc
CALL hvc_arm, hvc
.thumb
.balign 4
.thumb_func
CALL smc_thumb, smc
.arm
.bss
.balign 8
    .space 4096
stack_top:
