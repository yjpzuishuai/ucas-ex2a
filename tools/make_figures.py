"""生成实验 2A 报告所需的示意图与终端截图。"""
from __future__ import annotations

import os
import re
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
FIG = DOCS / "figures"
LOGS = DOCS / "logs"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

C_BG = "#ffffff"
C_BOX = "#eef3fb"
C_BOX2 = "#fdf1e7"
C_BOX3 = "#eaf7ee"
C_EDGE = "#2f5597"
C_TEXT = "#1f2937"


def box(ax, x, y, w, h, text, fc=C_BOX, ec=C_EDGE, fs=11, bold=False):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.03",
                       linewidth=1.4, edgecolor=ec, facecolor=fc)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=C_TEXT, fontweight="bold" if bold else "normal",
            wrap=True)


def arrow(ax, xy1, xy2, color="#b45309"):
    ax.add_patch(FancyArrowPatch(xy1, xy2, arrowstyle="-|>", mutation_scale=16,
                                 linewidth=1.6, color=color,
                                 connectionstyle="arc3,rad=0"))


def stack_layout():
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    ax.text(5, 9.55, "32 位栈溢出布局（ret2text / ret2syscall / ret2libc）",
            ha="center", fontsize=14, fontweight="bold", color="#111827")
    # low -> high
    rows = [
        (7.9, 1.1, "char s[100]\n（gets 写入，0x6c 字节到 ebp）", C_BOX),
        (6.7, 0.8, "saved ebp（4 字节）", C_BOX2),
        (5.5, 0.8, "main 的返回地址（4 字节）", C_BOX3),
        (4.3, 0.8, "ROP 链第 1 项", C_BOX),
        (3.1, 0.8, "ROP 链第 2 项", C_BOX),
        (1.9, 0.8, "……", C_BOX),
    ]
    for y, h, text, fc in rows:
        box(ax, 2.2, y, 5.6, h, text, fc=fc, fs=10.5)
    ax.annotate("", xy=(1.75, 1.9), xytext=(1.75, 8.9),
                arrowprops=dict(arrowstyle="-|>", color="#6b7280", lw=1.4))
    ax.text(1.25, 8.9, "高地址", rotation=90, va="top", ha="center", fontsize=10, color="#6b7280")
    ax.text(1.25, 1.9, "低地址", rotation=90, va="bottom", ha="center", fontsize=10, color="#6b7280")
    ax.text(8.2, 5.9, "填充 112 字节\n(0x6c + 4)", fontsize=10, color="#b91c1c")
    ax.annotate("", xy=(7.95, 5.9), xytext=(8.15, 5.9),
                arrowprops=dict(arrowstyle="<|-", color="#b91c1c", lw=1.2))
    ax.text(5, 0.9, "返回地址被覆盖后，ret 直接跳入 ROP 链",
            ha="center", fontsize=10.5, color="#374151")
    fig.tight_layout()
    fig.savefig(FIG / "stack_layout.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def syscall_chain():
    fig, ax = plt.subplots(figsize=(10.6, 3.6))
    ax.set_xlim(0, 12); ax.set_ylim(0, 5); ax.axis("off")
    ax.text(6, 4.55, "ret2syscall 利用链", ha="center", fontsize=14,
            fontweight="bold", color="#111827")
    items = [
        ("填充\n112 B", C_BOX2),
        ("pop eax\nret", C_BOX),
        ("11\nSYS_execve", C_BOX3),
        ("pop edx\npop ecx\npop ebx\nret", C_BOX),
        ("0", C_BOX3),
        ("0", C_BOX3),
        ("addr\n'/bin/sh'", C_BOX3),
        ("int 0x80", C_BOX2),
    ]
    x = 0.35
    for text, fc in items:
        box(ax, x, 2.1, 1.28, 1.55, text, fc=fc, fs=8.8)
        x += 1.44
    ax.text(6, 1.35, "edx=0   ecx=0   ebx='/bin/sh'   eax=11  →  int 0x80  →  execve('/bin/sh',0,0)",
            ha="center", fontsize=10.5, color="#374151")
    fig.tight_layout()
    fig.savefig(FIG / "ret2syscall_chain.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def system_frame():
    fig, ax = plt.subplots(figsize=(7.6, 3.8))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
    ax.text(5, 4.55, "ret2libc1：调用 system 时的栈帧", ha="center",
            fontsize=14, fontweight="bold", color="#111827")
    box(ax, 1.2, 3.0, 7.6, 0.9, "[esp]  = 占位返回地址（0xdeadbeef）", fc=C_BOX2, fs=11)
    box(ax, 1.2, 1.8, 7.6, 0.9, "[esp+4] = addr('/bin/sh')  →  system 的参数", fc=C_BOX3, fs=11)
    ax.annotate("", xy=(0.8, 3.45), xytext=(0.8, 2.25),
                arrowprops=dict(arrowstyle="-", color="#6b7280", lw=1.2))
    ax.text(0.45, 2.85, "esp", fontsize=10, color="#6b7280")
    ax.text(5, 0.95, "system 不知道自己是 call 进入还是 ret 进入，只按 cdecl 读取 [esp+4]",
            ha="center", fontsize=10.5, color="#374151")
    fig.tight_layout()
    fig.savefig(FIG / "system_frame.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def plt_got():
    fig, ax = plt.subplots(figsize=(9.6, 3.6))
    ax.set_xlim(0, 12); ax.set_ylim(0, 5); ax.axis("off")
    ax.text(6, 4.55, "延迟绑定：PLT / GOT 与 libc 基址泄露", ha="center",
            fontsize=14, fontweight="bold", color="#111827")
    box(ax, 0.4, 2.1, 2.1, 1.3, "代码段\ncall puts@plt", fc=C_BOX, fs=10)
    box(ax, 3.1, 2.1, 2.2, 1.3, "puts@plt\n(GOT[puts] 跳转)", fc=C_BOX2, fs=10)
    box(ax, 6.0, 2.1, 2.5, 1.3, "GOT[puts]\n运行时填入 libc 地址", fc=C_BOX3, fs=10)
    box(ax, 9.2, 2.1, 2.4, 1.3, "libc.so.6\nputs 的真实地址", fc=C_BOX, fs=10)
    arrow(ax, (2.55, 2.75), (3.05, 2.75))
    arrow(ax, (5.35, 2.75), (5.95, 2.75))
    arrow(ax, (8.55, 2.75), (9.15, 2.75))
    ax.text(6, 1.15, "泄露 puts@got 的值 → libc_base = puts_addr - puts_offset → system = libc_base + system_offset",
            ha="center", fontsize=10, color="#374151")
    fig.tight_layout()
    fig.savefig(FIG / "plt_got.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def srop_frame():
    fields = [
        ("r8", 0x00), ("r9", 0x08), ("r10", 0x10), ("r11", 0x18),
        ("r12", 0x20), ("r13", 0x28), ("r14", 0x30), ("r15", 0x38),
        ("rdi", 0x40), ("rsi", 0x48), ("rbp", 0x50), ("rbx", 0x58),
        ("rdx", 0x60), ("rax", 0x68), ("rcx", 0x70), ("rsp", 0x78),
        ("rip", 0x80), ("eflags", 0x88), ("cs/gs/fs", 0x90), ("err/trapno", 0x98),
        ("oldmask", 0xa0), ("cr2", 0xa8), ("fpstate", 0xb0), ("reserved[8]", 0xb8),
    ]
    fig, ax = plt.subplots(figsize=(8.6, 7.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 13); ax.axis("off")
    ax.text(5, 12.55, "x86-64 Signal Frame（sigcontext）关键字段",
            ha="center", fontsize=14, fontweight="bold", color="#111827")
    highlight = {"rdi", "rsi", "rdx", "rax", "rsp", "rip"}
    for i, (name, off) in enumerate(fields):
        col = i // 8
        row = i % 8
        x = 0.6 + col * 3.2
        y = 11.1 - row * 1.25
        fc = C_BOX3 if name in highlight else C_BOX
        ec = "#15803d" if name in highlight else C_EDGE
        box(ax, x, y, 2.9, 0.85, f"{name}\n+0x{off:02x}", fc=fc, ec=ec, fs=9.2,
            bold=name in highlight)
    ax.text(5, 0.55, "sigreturn 会按该布局恢复寄存器：rax=系统调用号，rdi/rsi/rdx=参数，rsp/rip=栈与指令指针",
            ha="center", fontsize=10.2, color="#374151")
    fig.tight_layout()
    fig.savefig(FIG / "srop_frame.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def srop_flow():
    fig, ax = plt.subplots(figsize=(11.2, 5.4))
    ax.set_xlim(0, 14); ax.set_ylim(0, 8); ax.axis("off")
    ax.text(7, 7.55, "smallest + SROP 四阶段控制流", ha="center",
            fontsize=14, fontweight="bold", color="#111827")
    stages = [
        (0.4, 5.2, "① 读入 3 个 start\n令 rsp 逐级上移", C_BOX),
        (3.7, 5.2, "② 低字节改为 start+3\nwrite(1, rsp, 0x400)\n泄露栈地址", C_BOX2),
        (7.0, 5.2, "③ sigreturn 构造\nread(0, stack, 0x400)", C_BOX3),
        (10.3, 5.2, "④ 第二帧\nexecve('/bin/sh',0,0)", C_BOX2),
    ]
    for x, y, text, fc in stages:
        box(ax, x, y, 3.0, 1.65, text, fc=fc, fs=10)
    arrow(ax, (3.45, 6.0), (3.65, 6.0))
    arrow(ax, (6.75, 6.0), (6.95, 6.0))
    arrow(ax, (10.05, 6.0), (10.25, 6.0))
    ax.text(7, 3.9, "关键：read 的返回值就是 rax；rax=1 → write；rax=15 → rt_sigreturn；rax=59 → execve",
            ha="center", fontsize=11, color="#b91c1c")
    ax.text(7, 2.8, "Signal Frame 位于用户栈，内核不校验其来源；sigreturn 直接按帧恢复上下文",
            ha="center", fontsize=10.5, color="#374151")
    ax.text(7, 1.7, "pwntools: SigreturnFrame() 负责生成 0x130 字节的帧",
            ha="center", fontsize=10.5, color="#374151")
    fig.tight_layout()
    fig.savefig(FIG / "srop_flow.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def strip_log(text: str) -> list[str]:
    keep = []
    for line in text.splitlines():
        if "Receiving all data" in line:
            continue
        line = line.replace("/mnt/g/国科大课程/软件系统安全/ex2a/src/bin/", "bin/")
        line = line.replace("/mnt/g/国科大课程/软件系统安全/ex2a/src/exp/", "exp/")
        keep.append(line)
    return keep


def terminal_shot(log_path: Path, out_path: Path, title: str):
    lines = strip_log(log_path.read_text(encoding="utf-8", errors="replace"))
    # 只保留前 46 行，避免图片过长
    lines = lines[:46]
    wrapped = []
    for line in lines:
        wrapped.extend(textwrap.wrap(line, width=108) or [""])
    h = 74 + len(wrapped) * 23 + 18
    img = Image.new("RGB", (1400, h), "#1e1e1e")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 1400, 46], fill="#323233")
    draw.text((18, 13), title, fill="#e5e7eb", font=ImageFont.truetype("consola.ttf", 20))
    for i, line in enumerate(wrapped):
        color = "#d4d4d4"
        if "PWNED_2A" in line or "uid=" in line:
            color = "#4ade80"
        elif line.startswith("[+]") or line.startswith("[*]"):
            color = "#93c5fd"
        elif line.startswith("[!]"):
            color = "#f87171"
        draw.text((18, 60 + i * 23), line, fill=color, font=ImageFont.truetype("consola.ttf", 17))
    img.save(out_path)


def main():
    stack_layout()
    syscall_chain()
    system_frame()
    plt_got()
    srop_frame()
    srop_flow()
    for name in ["ret2text", "ret2shellcode", "ret2syscall",
                 "ret2libc1", "ret2libc2", "ret2libc3", "srop"]:
        log = LOGS / f"{name}.log"
        if log.exists():
            terminal_shot(log, FIG / f"term_{name}.png", f"$ python3 exp_{name}.py")
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
