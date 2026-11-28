/*
 * smallest: CTF-wiki SROP 示例的最小可执行程序（x86-64 静态、无 libc）
 * 只做一件事：read(0, rsp, 0x400); ret
 * 编译：gcc -nostdlib -static -no-pie -fno-pic smallest.S -o smallest
 */
    .global _start
    .section .text
_start:
    xor     %rax, %rax          /* rax = 0 (SYS_read) */
    mov     $0x400, %edx        /* rdx = 0x400 */
    mov     %rsp, %rsi          /* rsi = rsp */
    mov     %rax, %rdi          /* rdi = 0 (stdin) */
    syscall                     /* 读入数据，返回值写入 rax */
    ret                         /* 返回地址来自栈 */
