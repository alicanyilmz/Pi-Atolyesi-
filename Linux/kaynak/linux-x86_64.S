/* Linux x86-64 process entry: argc, argv[], NULL, envp[] on the stack. */
.section .text
.global _start
_start:
    mov %rsp, %rbx
    mov (%rbx), %rax
    lea 16(%rbx,%rax,8), %r12       /* envp */
    sub $4128, %rsp

    mov $89, %eax                   /* readlink("/proc/self/exe", buf, 4096) */
    lea .Lexe(%rip), %rdi
    mov %rsp, %rsi
    mov $4096, %edx
    syscall
    test %rax, %rax
    jle .Lerror
    cmp $4096, %rax
    jae .Lerror
    movb $0, (%rsp,%rax)

    /* Prepend sh, -c, command. The executable path becomes shell $0. */
    lea .Lsh(%rip), %rdi
    mov %rdi, -16(%rbx)
    lea .Lopt(%rip), %rax
    mov %rax, -8(%rbx)
    lea .Lcommand(%rip), %rax
    mov %rax, 0(%rbx)
    mov %rsp, 8(%rbx)
    lea -16(%rbx), %rsi
    mov %r12, %rdx
    mov $59, %eax                   /* execve */
    syscall
.Lerror:
    mov $1, %eax                    /* write(2, error, length) */
    mov $2, %edi
    lea .Lmsg(%rip), %rsi
    mov $.Lend-.Lmsg, %edx
    syscall
    mov $60, %eax                   /* exit(1) */
    mov $1, %edi
    syscall
.Lexe: .asciz "/proc/self/exe"
.Lsh: .asciz "/bin/sh"
.Lopt: .asciz "-c"
.Lcommand: .asciz "exec /bin/sh \"${0%/*}/Pi-Atolyesi.sh\" \"$@\""
.Lmsg: .ascii "Pi Atolyesi: sh Pi-Atolyesi.sh\n"
.Lend:
.section .note.GNU-stack,"",@progbits
