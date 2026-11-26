/* Linux AArch64 process entry: argc, argv[], NULL, envp[] on the stack. */
.section .text
.global _start
_start:
    mov x19, sp
    ldr x9, [x19]
    add x20, x19, x9, lsl #3
    add x20, x20, #16               /* envp */
    sub sp, sp, #4096
    sub sp, sp, #32

    mov x8, #78                     /* readlinkat(AT_FDCWD, path, buf, size) */
    mov x0, #-100
    adr x1, .Lexe
    mov x2, sp
    mov x3, #4096
    svc #0
    cmp x0, #0
    b.le .Lerror
    cmp x0, #4096
    b.hs .Lerror
    strb wzr, [sp, x0]

    /* Prepend sh, -c, command. The executable path becomes shell $0. */
    adr x0, .Lsh
    adr x9, .Lopt
    stp x0, x9, [x19, #-16]
    adr x9, .Lcommand
    mov x10, sp
    stp x9, x10, [x19]
    sub x1, x19, #16
    mov x2, x20
    mov x8, #221                    /* execve */
    svc #0
.Lerror:
    mov x8, #64                     /* write(2, error, length) */
    mov x0, #2
    adr x1, .Lmsg
    mov x2, #(.Lend-.Lmsg)
    svc #0
    mov x8, #93                     /* exit(1) */
    mov x0, #1
    svc #0
.Lexe: .asciz "/proc/self/exe"
.Lsh: .asciz "/bin/sh"
.Lopt: .asciz "-c"
.Lcommand: .asciz "exec /bin/sh \"${0%/*}/Pi-Atolyesi.sh\" \"$@\""
.Lmsg: .ascii "Pi Atolyesi: sh Pi-Atolyesi.sh\n"
.Lend:
.section .note.GNU-stack,"",%progbits
