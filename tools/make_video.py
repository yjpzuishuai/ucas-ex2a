"""生成实验 2A 演示视频（终端回放 + 中文旁白）。

依赖：Windows SAPI（Microsoft Huihui Desktop）、WSL 中的 ffmpeg。
"""
from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
LOGS = DOCS / "logs"
AUDIO = DOCS / "audio"
FRAMES = DOCS / "video_frames"
FONT_UI = "C:/Windows/Fonts/msyh.ttc"
FONT_MONO = "C:/Windows/Fonts/consola.ttf"

W, H = 1280, 720
FPS = 5

SCENES = [
    {
        "title": "实验 2A：基于栈溢出的 ROP 利用",
        "narration": "老师好，我是尹京鹏。本次演示是软件与系统安全实验二A，基于栈溢出的ROP利用。包含六道基础题和高级ROP中的SROP，全部在Ubuntu二十二点零四的WSL2里实际跑通，每一题都向拿到的shell发命令验证。",
        "kind": "title",
        "lines": [],
    },
    {
        "title": "实验环境与保护检查",
        "narration": "现在运行保护检查脚本。屏幕上每道题打印一行RELRO、Canary、NX、PIE。六道三十二位题都是Partial RELRO、无Canary、开启NX、无PIE，ret2shellcode那一行还多一个RWX段。为什么这很重要？NX表示栈上的数据不能当指令执行，所以不能直接把shellcode放在栈上；没有PIE表示代码地址固定，可以直接复用程序里已有的指令。这两条合起来，就是后面所有题都走ROP的原因。判断环境正确看两点：六道题都是NX加No PIE；ret2shellcode那一行必须有RWX段。",
        "kind": "term",
        "cmd": "python3 src/tools/checksec_all.py",
        "lines": [
            "ret2text        Partial RELRO  No canary  NX enabled  No PIE",
            "ret2shellcode   Partial RELRO  No canary  RWX: Has RWX segments",
            "ret2syscall     Partial RELRO  No canary  NX enabled  No PIE",
            "ret2libc1/2/3   Partial RELRO  No canary  NX enabled  No PIE",
            "smallest        No RELRO       No canary  NX enabled  No PIE",
        ],
    },
    {
        "title": "ret2text",
        "narration": "现在运行ret2text的脚本。屏幕上先出现程序自己的提示，紧接着是PWNED和uid等于零。为什么会有这两行？因为输入太长，把main的返回地址覆盖了，程序返回时没有回到原来的调用者，而是跳到secure里调用system的那段代码；system启动了一个shell，脚本提前把echo和id送进去，shell执行后就打印了PWNED和uid。如果偏移算错，返回地址会指向无效内存，屏幕上只会看到段错误，不会有这两行。",
        "kind": "term",
        "cmd": "python3 exp/exp_ret2text.py",
        "lines": [
            "[*] bin/ret2text  Arch: i386  NX enabled  No PIE",
            "[+] payload = 'A'*112 + p32(0x0804863a)",
            "Maybe I will tell you next time !PWNED_2A",
            "uid=0(root) gid=0(root) groups=0(root)",
        ],
    },
    {
        "title": "ret2shellcode",
        "narration": "现在运行ret2shellcode的脚本。屏幕上先出现程序自己的bye bye，后面紧跟PWNED和uid等于零。为什么？因为程序会把输入复制到一块固定地址，而这块内存被设置为可执行；返回地址改成这块地址后，CPU直接执行我们写进去的机器码，机器码的作用就是启动shell。如果那块内存不可执行，跳过去会立刻段错误，只能看到bye bye，不会有后面两行。",
        "kind": "term",
        "cmd": "python3 exp/exp_ret2shellcode.py",
        "lines": [
            "[*] bin/ret2shellcode_rwx  RWX: Has RWX segments",
            "[+] shellcode 44 bytes + 0x90 padding to 112",
            "[+] return -> 0x0804a080 (buf2)",
            "bye bye ~PWNED_2A",
            "uid=0(root) gid=0(root) groups=0(root)",
        ],
    },
    {
        "title": "ret2syscall",
        "narration": "现在运行ret2syscall的脚本。屏幕上程序提示之后直接出现PWNED和uid等于零，没有别的输出。为什么？因为程序里没有system，我们就直接让程序发起execve系统调用：把调用号和三个参数放进寄存器，再执行中断指令进入内核，内核把当前进程替换成shell，脚本提前送进去的echo和id就被执行了。如果寄存器顺序写错，execve会失败，进程继续执行后面的指令然后崩溃，看不到shell。",
        "kind": "term",
        "cmd": "python3 exp/exp_ret2syscall.py",
        "lines": [
            "[*] bin/ret2syscall  static  NX enabled  No PIE",
            "[+] pop eax; ret            = 0x080bb196",
            "[+] pop edx; pop ecx; pop ebx; ret = 0x0806eb90",
            "[+] int 0x80               = 0x08049421",
            "[+] eax=11  ebx='/bin/sh'  ecx=0  edx=0",
            "PWNED_2A",
            "uid=0(root) gid=0(root) groups=0(root)",
        ],
    },
    {
        "title": "ret2libc1",
        "narration": "屏幕上出现PWNED和uid等于零。为什么？程序里虽然有system，但原本传给它的不是我们想要的命令；我们在栈上手工摆出system需要的位置：一个占位的返回地址，后面才是命令字符串的地址。system不关心自己是被正常调用还是被返回进入的，它只按约定从栈上取参数，所以取到的正好是shell命令。如果把占位那四个字节省掉，参数就会错位，system会去执行一个不存在的命令。",
        "kind": "term",
        "cmd": "python3 exp/exp_ret2libc1.py",
        "lines": [
            "[*] system@plt = 0x08048460",
            "[*] '/bin/sh'  = 0x08048720",
            "[+] payload = 'A'*112 + system + 0xdeadbeef + binsh",
            "PWNED_2A",
            "uid=0(root) gid=0(root) groups=0(root)",
        ],
    },
    {
        "title": "ret2libc2",
        "narration": "屏幕上出现PWNED和uid等于零。为什么？这个程序里没有现成的命令字符串，所以脚本先用gets把命令写进一块可写的数据区，再调用system执行它。中间还插了一条弹栈指令，因为gets返回后它的参数还留在栈上；不清理的话，system会把这个参数误当成返回地址，参数就错位了。判断成功看第二行输入被gets读走、system执行它，最后出现这两行。",
        "kind": "term",
        "cmd": "python3 exp/exp_ret2libc2.py",
        "lines": [
            "[*] gets@plt = 0x08048460  system@plt = 0x08048490",
            "[*] pop ebx; ret = 0x0804843d  buf2 = 0x0804a080",
            "[+] gets(buf2) -> pop ebx -> system(buf2)",
            "PWNED_2A",
            "uid=0(root) gid=0(root) groups=0(root)",
        ],
    },
    {
        "title": "ret2libc3",
        "narration": "屏幕上先打印几个十六进制地址，然后才出现PWNED和uid等于零。为什么先有地址？因为程序里既没有system也没有命令字符串，只能先让它把libc里一个已知函数的真实地址打印出来；用这个地址减去本地libc的偏移，得到libc的加载基址，再加上system和字符串的偏移，就得到它们的运行时地址。之后脚本再溢出一次，调用system。判断泄露成功看三点：基址末尾是零、地址落在libc区间、最后出现PWNED和uid。",
        "kind": "term",
        "cmd": "python3 exp/exp_ret2libc3.py",
        "lines": [
            "[+] __libc_start_main = 0xf7da0560",
            "[+] libc base         = 0xf7d7f000",
            "[+] system            = 0xf7dc6cd0",
            "[+] /bin/sh           = 0xf7f380d5",
            "PWNED_2A",
            "uid=0(root) gid=0(root) groups=0(root)",
        ],
    },
    {
        "title": "高级 ROP：SROP",
        "narration": "屏幕上先出现泄露的栈地址，然后出现PWNED和uid等于零。为什么？这个程序只会读输入和返回，但它在收到信号时可以执行sigreturn。我们先利用read的返回值控制系统调用号，让它执行write把栈地址打印出来；再伪造一个信号帧，让sigreturn按我们的意愿恢复寄存器：第一次恢复成read，把第二帧写进来；第二次恢复成execve，直接启动shell。内核不会校验这个帧是不是它自己写的，所以这个方法是可行的。判断做对看三点：泄露地址是栈区、两次sigreturn的返回值正确、最后出现PWNED和uid。",
        "kind": "term",
        "cmd": "python3 exp/exp_srop.py",
        "lines": [
            "[*] bin/smallest  x86-64  static  NX  No PIE (0x400000)",
            "[+] start = 0x4000b0  syscall;ret = 0x4000be",
            "[+] leaked stack pointer = 0x7ffd...158b",
            "[+] frame base            = 0x7ffd...1580",
            "[+] rt_sigreturn -> read(0, stack, 0x400)",
            "[+] execve('/bin/sh', NULL, NULL)",
            "PWNED_2A",
            "uid=0(root) gid=0(root) groups=0(root)",
        ],
    },
    {
        "title": "总结",
        "narration": "屏幕上输出七。为什么是七？因为每个脚本都向shell发送echo和id，只有命令真的执行、输出PWNED和uid，日志里才会出现这一行。这七次不是靠程序有没有崩溃来判断的。三点体会：偏移要从真实二进制推导；现代内核和旧writeup有环境差异；多阶段利用要控制发送节奏。完整分析在报告和Git仓库里，谢谢老师。",
        "kind": "title",
        "lines": [
            "ret2text / ret2shellcode / ret2syscall",
            "ret2libc1 / ret2libc2 / ret2libc3",
            "SROP (smallest)",
            "",
            "全部实测通过：PWNED_2A",
        ],
    },
]


def make_ps1():
    AUDIO.mkdir(parents=True, exist_ok=True)
    lines = [
        "Add-Type -AssemblyName System.Speech",
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer",
        "$s.SelectVoice('Microsoft Huihui Desktop')",
        "$s.Rate = 1",
        "$s.Volume = 100",
    ]
    for i, scene in enumerate(SCENES):
        out = (AUDIO / f"scene_{i:02d}.wav").as_posix()
        text = scene["narration"].replace("'", "''")
        lines.append(f"$s.SetOutputToWaveFile('{out}')")
        lines.append(f"$s.Speak('{text}')")
    lines.append("$s.Dispose()")
    script = DOCS / "tts.ps1"
    script.write_text("\n".join(lines), encoding="utf-8-sig")
    return script


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / float(handle.getframerate())


def concat_wavs(paths: list[Path], out: Path):
    with wave.open(str(paths[0]), "rb") as first:
        params = first.getparams()
    with wave.open(str(out), "wb") as dst:
        dst.setparams(params)
        for path in paths:
            with wave.open(str(path), "rb") as src:
                dst.writeframes(src.readframes(src.getnframes()))


def wrap_cn(text: str, width: int) -> list[str]:
    result, line = [], ""
    for ch in text:
        if ch == "\n":
            result.append(line)
            line = ""
            continue
        line += ch
        if len(line) >= width:
            result.append(line)
            line = ""
    if line:
        result.append(line)
    return result


def draw_title(draw, scene):
    draw.rectangle([0, 0, W, H], fill="#0f172a")
    title_font = ImageFont.truetype(FONT_UI, 52)
    sub_font = ImageFont.truetype(FONT_UI, 26)
    draw.text((W // 2, 250), scene["title"], font=title_font, fill="#f8fafc", anchor="mm")
    y = 350
    for line in scene.get("lines", []):
        draw.text((W // 2, y), line, font=sub_font, fill="#93c5fd", anchor="mm")
        y += 44
    draw.text((W // 2, 640), "尹京鹏  202628015059026  中国科学院大学",
              font=ImageFont.truetype(FONT_UI, 20), fill="#94a3b8", anchor="mm")


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。；])", text)
    return [p.strip() for p in parts if p.strip()]


def draw_terminal(draw, scene, visible: int, progress: float):
    draw.rectangle([0, 0, W, H], fill="#1e1e1e")
    draw.rectangle([0, 0, W, 46], fill="#323233")
    for i, color in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        draw.ellipse([18 + i * 26, 16, 34 + i * 26, 32], fill=color)
    # 标题栏含中文，必须用中文字体，Consolas 没有中文字形
    draw.text((120, 12), scene["title"] + " — bash", font=ImageFont.truetype(FONT_UI, 19),
              fill="#e5e7eb")
    mono = ImageFont.truetype(FONT_MONO, 21)
    y = 76
    draw.text((36, y), "$ " + scene["cmd"], font=mono, fill="#4ade80")
    y += 40
    for line in scene["lines"][:visible]:
        color = "#d4d4d4"
        if "PWNED" in line or "uid=" in line:
            color = "#4ade80"
        elif line.startswith("[+]"):
            color = "#93c5fd"
        elif line.startswith("[*]"):
            color = "#fbbf24"
        draw.text((36, y), line, font=mono, fill=color)
        y += 32
    # 字幕：按旁白进度逐句显示，避免长文本被截断
    sentences = split_sentences(scene["narration"])
    idx = min(len(sentences) - 1, int(progress * len(sentences)))
    caption = sentences[idx]
    j = idx + 1
    while j < len(sentences) and len(caption) + len(sentences[j]) <= 110:
        caption += sentences[j]
        j += 1
    draw.rectangle([0, H - 132, W, H], fill="#111827")
    cap_font = ImageFont.truetype(FONT_UI, 20)
    y = H - 116
    for line in wrap_cn(caption, 48)[:3]:
        draw.text((36, y), line, font=cap_font, fill="#e5e7eb")
        y += 30


def render_frames(durations: list[float]):
    if FRAMES.exists():
        shutil.rmtree(FRAMES)
    FRAMES.mkdir(parents=True)
    index = 0
    for scene, duration in zip(SCENES, durations):
        frames = max(int(math.ceil(duration * FPS)), FPS)
        for k in range(frames):
            img = Image.new("RGB", (W, H), "#1e1e1e")
            draw = ImageDraw.Draw(img)
            if scene["kind"] == "title":
                draw_title(draw, scene)
            else:
                progress = min(1.0, (k / max(frames - 1, 1)) / 0.65)
                visible = int(math.ceil(progress * len(scene["lines"]))) if scene["lines"] else 0
                draw_terminal(draw, scene, visible, progress)
            img.save(FRAMES / f"frame_{index:05d}.png")
            index += 1
    return index


def main():
    script = make_ps1()
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(script)], check=True)
    wavs = [AUDIO / f"scene_{i:02d}.wav" for i in range(len(SCENES))]
    durations = [wav_duration(p) + 0.8 for p in wavs]
    total = sum(durations)
    print("total seconds:", round(total, 1))
    concat_wavs(wavs, DOCS / "narration.wav")
    count = render_frames(durations)
    print("frames:", count)
    # 用 WSL 中的 ffmpeg 编码
    cmd = (
        "cd '/mnt/g/国科大课程/软件系统安全/ex2a/docs' && "
        f"ffmpeg -y -framerate {FPS} -i video_frames/frame_%05d.png "
        "-i narration.wav -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p "
        "-c:a aac -b:a 128k -shortest 演示视频.mp4"
    )
    subprocess.run(["wsl", "-d", "Ubuntu-22.04", "--", "bash", "-lc", cmd], check=True)
    print("video written:", DOCS / "演示视频.mp4")


if __name__ == "__main__":
    main()
