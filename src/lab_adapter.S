.syntax unified
.arch armv7-a
.arm
.text
@ Only the separate test driver links these names to libc.
.macro libc name
.global fn_\name
.type fn_\name,%function
fn_\name:
 b \name
.endm
libc open
libc close
libc read
libc write
libc fsync
libc syscall
libc remove
.macro frame name
.global \name
.type \name,%function
\name:
 push {r11,lr}
 sub sp,sp,#96
 add r11,sp,#92
.endm
.macro finish
 add sp,sp,#96
 pop {r11,pc}
.endm
frame lab_restore
 str r0,[r11,#-88]
 bl restore_dts
 finish
frame lab_save
 str r0,[r11,#-40]
 b store_dts
.global resume_menu
resume_menu:
 finish
frame lab_reset
 bl clear_dts
 finish
.section .note.GNU-stack,"",%progbits
