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
        "narration": "现在做环境自检和保护检查。这条命令解析七个ELF文件，打印RELRO、Canary、NX、PIE。Partial RELRO说明GOT可写；No canary说明返回地址没被保护；NX说明数据不能当指令执行；No PIE说明代码地址固定。这四条决定了后面都走ROP：数据不可执行，但可以复用代码段里的指令。判断环境正确看两点：六道三十二位题都是NX加No PIE；ret2shellcode那一行必须有RWX段。",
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
        "narration": "现在发送一百一十二个A，加上secure里调用system前那条mov指令的地址。一百一十二来自缓冲区到ebp的一百零八字节，再加四字节保存的ebp。跳这个位置是因为secure开头要读随机数，而这个位置已经把斜杠bin斜杠sh放到栈顶。屏幕上程序提示之后紧跟着PWNED和uid等于零，说明返回后进入了system，shell真的执行了echo和id。偏移错的话只会看到段错误。",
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
        "narration": "现在把四十四字节shellcode放在开头，补齐到一百一十二字节，最后写buf2的地址。程序会复制前一百字节到bss的buf2，返回地址改成buf2，返回后就从bss执行。这里必须有一块可读可写可执行的内存，checksec里的RWX就是它；官方题依赖旧内核，新内核不会这么做，所以我把数据段权限恢复成可执行，代码和地址没动。判断成功看bye bye之后有没有PWNED和uid等于零。",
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
        "narration": "现在这条链先把eax设成十一，edx和ecx设成零，ebx设成字符串地址，最后跳到中断指令。因为程序没有system、也不能执行shellcode，只能用系统调用。三十二位下execve的调用号是十一，参数在ebx、ecx、edx。gadget弹栈顺序是edx、ecx、ebx，写反就全错。判断做对看中断之后直接出现PWNED和uid等于零；参数错的话execve失败，程序继续执行然后崩溃。",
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
        "narration": "现在构造system的调用栈：一百一十二字节填充、system的PLT地址、四字节占位、字符串地址。三十二位cdecl下system从esp加四取参数，我们ret进去时栈顶是返回地址占位，栈顶加四才是参数。system不区分call还是ret，只按约定读栈。关键是占位不能省，否则system把字符串地址当返回地址，结果报找不到命令或崩溃。出现PWNED和uid等于零，说明参数正确。",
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
        "narration": "现在分两步：先用gets把斜杠bin斜杠sh写到bss的buf2，再用pop ebx弹掉gets的参数，进入system。这题二进制里没有这个字符串，所以要先写一个；gets需要可写内存，bss正好满足。pop是因为gets返回后参数还留在栈上，不清理的话system会把它当返回地址，参数就错位。判断成功看第二行输入被gets读走、system执行它，最后出现PWNED和uid等于零。",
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
        "narration": "现在做两阶段利用。第一阶段执行puts，参数是libc起始函数的GOT项，返回地址设回main。GOT里存的是真实地址，减去本地libc的偏移得到基址，再加上system和字符串的偏移。第二阶段再溢出，注意这次是通过ret回到main，栈少八字节，偏移是一百零四而不是一百一十二，照抄第一阶段就会覆盖错位置。判断做对看三点：基址末三位是零、地址落在libc区间、最后出现PWNED和uid等于零。",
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
        "narration": "现在演示SROP，题目是二零一六春秋杯的smallest，程序只有read、ret和一条syscall。第一步连发三个起始地址，让read读二十四字节后回到read。第二步只发一个字节，把返回地址改成起始地址加三，跳过清零eax；此时eax是上次read的返回值一，程序执行write泄露栈地址。第三步构造第一帧，系统调用号是read，把第二帧写到栈上；发十五字节让read返回十五，触发rt_sigreturn。第四步第二帧设成execve，参数指向斜杠bin斜杠sh，再次触发sigreturn。之所以能成功，是因为信号帧在用户栈上，内核不校验来源。判断做对看三点：泄露地址是七f打头的栈区、两次sigreturn返回零和五十九、最后出现PWNED。两个坑：新版pwntools帧是三百零四字节，字符串位置要动态算；read有多少读多少，发送之间要留间隔。",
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
        "narration": "现在统计七份日志里PWNED的次数，输出是七。每个脚本都向shell发送echo和id，只有命令真的执行才算成功。三点体会：偏移要从真实二进制推导；现代内核和旧writeup有环境差异；多阶段利用要控制发送节奏。完整分析在报告和Git仓库里，谢谢老师。",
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
