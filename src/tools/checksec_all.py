import os
from pwn import *
BASE = "/mnt/g/国科大课程/软件系统安全/ex2a/src"
for n in ["ret2text","ret2shellcode","ret2syscall","ret2libc1","ret2libc2","ret2libc3","smallest"]:
    e = ELF(os.path.join(BASE,"bin",n), checksec=False)
    print("="*70); print(n); print(e.checksec())
    print("symbols:", {k:hex(v) for k,v in e.symbols.items() if k in ("main","secure","buf2","system","gets","puts","_start")})
    print("plt:", {k:hex(v) for k,v in e.plt.items() if k in ("system","gets","puts")})
    print("binsh:", [hex(x) for x in e.search(b"/bin/sh")][:3])
