.syntax unified
.arm
.arch_extension sec
    cpsid   aif
    mov     r9, r0
    mrc     p15, 0, r1, c0, c0, 5
    mrc     p15, 0, r2, c0, c0, 0
    mrs     r3, cpsr
    mrc     p15, 0, r4, c1, c0, 0
    mrc     p15, 0, r5, c14, c0, 0
    isb     sy
    mrrc    p15, 1, r6, r7, c14
    str     r1, [r9, #4]
    str     r2, [r9, #8]
    str     r3, [r9, #12]
    str     r4, [r9, #16]
    str     r5, [r9, #20]
    str     r6, [r9, #24]
    dsb     sy
    ldr     r8, =0x4E55434C
    str     r8, [r9]
    dsb     sy
    mov     r1, #0
    mov     r2, #0
    mov     r3, #0
    mov     r4, #0
    mov     r5, #0
    mov     r6, #0
    mov     r7, #0
    ldr     r0, =0x84000002
    smc     #0
    str     r0, [r9, #28]
    dsb     sy
1:  wfi
    b       1b
    .ltorg
