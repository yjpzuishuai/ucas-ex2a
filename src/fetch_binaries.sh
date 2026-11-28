#!/usr/bin/env bash
# 下载 CTF-wiki 官方靶程序与源码（实验 2A）
# 说明：官方 ret2shellcode 依赖旧内核的 RWX 数据段；现代内核按程序头
#       严格映射，因此用 LIEF 仅把其数据 LOAD 段恢复为 RWE，另存为
#       bin/ret2shellcode_rwx，代码与地址完全不变。
set -euo pipefail
cd "$(dirname "$0")"

mkdir -p bin vuln
BASE="https://cdn.jsdelivr.net/gh/ctf-wiki/ctf-challenges@master/pwn/linux/user-mode/stackoverflow"

get() {
    echo "[*] $2"
    curl -sSL --fail -m 60 -o "$2" "$1"
}

get "$BASE/ret2text/bamboofox-ret2text/ret2text"              bin/ret2text
get "$BASE/ret2shellcode/ret2shellcode-example/ret2shellcode" bin/ret2shellcode
get "$BASE/ret2syscall/bamboofox-ret2syscall/rop"             bin/ret2syscall
get "$BASE/ret2libc/ret2libc1/ret2libc1"                      bin/ret2libc1
get "$BASE/ret2libc/ret2libc2/ret2libc2"                      bin/ret2libc2
get "$BASE/ret2libc/ret2libc3/ret2libc3"                      bin/ret2libc3
get "$BASE/ret2libc/ret2libc3/libc.so"                        bin/libc-2.23.so
get "$BASE/srop/2016-360%E6%98%A5%E7%A7%8B%E6%9D%AF-srop/smallest" bin/smallest
chmod +x bin/*

# 恢复官方 ret2shellcode 的 RWX 数据段（模拟旧内核环境）
python3 - <<'PY'
import lief
b = lief.parse("bin/ret2shellcode")
loads = [s for s in b.segments if s.type == lief.ELF.Segment.TYPE.LOAD]
loads[1].flags = (lief.ELF.Segment.FLAGS.R |
                  lief.ELF.Segment.FLAGS.W |
                  lief.ELF.Segment.FLAGS.X)
b.write("bin/ret2shellcode_rwx")
PY
chmod +x bin/ret2shellcode_rwx

echo "[*] done"
file bin/*
