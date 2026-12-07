"""实验 2A 公共工具：启动靶进程、验证 shell、提取 ELF 信息。"""
import time
import warnings
from pathlib import Path

from pwn import ELF, args, context, process

warnings.filterwarnings("ignore", category=BytesWarning)

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin"
LIBC32 = Path("/lib32/libc.so.6")

context.log_level = args.LOG or "info"
context.arch = "i386"


def target(name: str) -> ELF:
    """加载 bin/ 下的靶程序（带 checksec 信息）。"""
    return ELF(str(BIN / name), checksec=True)


def start(name: str):
    """启动靶程序；INTERACTIVE=1 时保留交互。"""
    return process(str(BIN / name))


def prove_shell(sh, marker: bytes = b"PWNED_2A", delay: float = 0.4) -> bytes:
    """向拿到的 shell 发送命令，返回完整输出；失败则抛异常。

    delay 不能省：gets 使用 stdio 缓冲，一次 read 可能把管道里已到达的数据
    全部预读到 4KB 缓冲区。若 shell 命令发得太快，会被 gets 连同 payload
    一起读走；随后 system('/bin/sh') 或 execve 启动的 shell 只能读到 EOF
    并立即退出。等待片刻，确保 gets 已经返回、命令仍留在内核管道里。
    """
    time.sleep(delay)
    sh.sendline(b"echo " + marker + b"; id; exit")
    out = sh.recvall(timeout=5)
    if args.INTERACTIVE:
        return out
    if marker not in out:
        raise SystemExit("[!] exploit failed, output:\n" + out.decode("latin-1"))
    return out


def show(out: bytes) -> None:
    text = out.decode("latin-1", errors="replace")
    print(text)
