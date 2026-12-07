#!/usr/bin/env bash
# 依次运行 6 个基础 ROP 与 1 个高级 ROP（SROP），日志写入 docs/logs/
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ../docs/logs

fail=0
for name in ret2text ret2shellcode ret2syscall ret2libc1 ret2libc2 ret2libc3 srop; do
    echo "[*] running $name ..."
    # 用 if 包住，避免 set -e 在失败时静默退出
    if python3 "exp/exp_${name}.py" > "../docs/logs/${name}.log" 2>&1 \
       && grep -q "PWNED_2A" "../docs/logs/${name}.log"; then
        echo "    OK (shell obtained)"
    else
        echo "    FAILED，日志末尾："
        tail -n 6 "../docs/logs/${name}.log" | sed 's/^/      /'
        fail=1
    fi
done

if [ "$fail" -ne 0 ]; then
    echo "[!] 存在失败题目，见上方日志"
    exit 1
fi

python3 tools/checksec_all.py > ../docs/logs/protections.log 2>&1
echo "[*] all exploits succeeded"
