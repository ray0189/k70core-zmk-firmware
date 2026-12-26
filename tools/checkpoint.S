.syntax unified
.thumb
.text
.thumb_func
checkpoint:
    cpsid i
    ldr r0, =0x2000c000
    ldr r1, =0x4b373043
    str r1,[r0]
    mrs r1, ipsr
    str r1,[r0,#4]
    mrs r1, msp
    str r1,[r0,#8]
    mrs r1, psp
    str r1,[r0,#12]
    str lr,[r0,#16]
    ldr r2, =0xe000ed28
    ldr r1,[r2]
    str r1,[r0,#20]
    ldr r1,[r2,#4]
    str r1,[r0,#24]
    ldr r1,[r2,#16]
    str r1,[r0,#28]
    tst lr,#4
    ite eq
    mrseq r1,msp
    mrsne r1,psp
    ldr r2,=0x20000000
    cmp r1,r2
    blo 2f
    ldr r2,=0x2000ffe0
    cmp r1,r2
    bhi 2f
    ldr r2,[r1,#24]
    str r2,[r0,#32]
    ldr r2,[r1,#20]
    str r2,[r0,#36]
2:  movs r0,#0
    msr basepri,r0
    msr control,r0
    isb
    msr msplim,r0
    ldr r1, =0xe000e010
    str r0,[r1]
    ldr r1, =0xe000ed94
    str r0,[r1]
    dsb
    isb
    ldr r0, =0x20010000
    msr msp,r0
    isb
    ldr r1, =0xeb110000
    push {r1,r2}
    mov r0,sp
    ldr r2, =0x1301fe00
    ldr r3,[r2]
    blx r3
1:  b 1b
    .ltorg
