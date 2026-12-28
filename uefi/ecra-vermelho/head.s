.syntax unified
.thumb
.text
blob:
 .hword 0x7B6F,0x2C97,0x73E7,0x73CF,0x5BC9,0x79CF,0x79EF,0x7249
 .hword 0x7BEF,0x7BCF,0x7BED,0x6BAE,0x7927,0x6B6E,0x79E7,0x79E4
@ +0x20: bugcheck (nao volta)
 cpsid if
 push.w {r0,r1,r2,r3,r12,lr}
 mov r1,sp
 adr.w r0,blob
 bl bug
1: wfi
 b 1b
 .balign 4
 .org 0x40
@ +0x40: marca (r0=id, r1=registos guardados); volta
 push {r4,lr}
 mrs r4,cpsr
 cpsid if
 mov r2,r1
 mov r1,r0
 adr.w r0,blob
 bl trace
 msr cpsr_c,r4
 pop {r4,pc}
 .balign 4
 .org 0x60
 .word 0x4B424153
