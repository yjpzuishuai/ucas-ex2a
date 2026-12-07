"""把 docs/演示视频演讲稿.md 转成 docx（便于打印与提交）。"""
from __future__ import annotations

import os
import re
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
# 可传入任意 md 路径：python tools/make_speech.py docs/xxx.md
SOURCE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(DOCS, "演示视频演讲稿.md")
TARGET = os.path.splitext(SOURCE)[0] + ".docx"

INLINE_RE = re.compile(r"(\*\*.+?\*\*|`[^`]+?`)")


def set_run_font(run, name="Times New Roman", east="宋体", size=None, bold=None, color=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)
    rfonts.set(qn("w:eastAsia"), east)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)


def add_inline(paragraph, text, size=10.5, bold=False, color=None):
    for part in INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, size=size, bold=True, color=color)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, name="Consolas", size=size - 0.5, bold=bold, color="9C2A2A")
        else:
            run = paragraph.add_run(part)
            set_run_font(run, size=size, bold=bold, color=color)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def setup(doc):
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.3)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.4)
    section.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = header.add_run("《软件与系统安全》实验 2A 演示演讲稿")
    set_run_font(run, size=9, color="777777")

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer.add_run("第 ")
    set_run_font(run, size=9, color="666666")
    run = footer.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, text, end):
        run._r.append(node)
    set_run_font(run, size=9, color="666666")
    run = footer.add_run(" 页")
    set_run_font(run, size=9, color="666666")


def add_heading(doc, text, level):
    item = doc.add_heading(level=level)
    item.paragraph_format.space_before = Pt(14 if level <= 2 else 9)
    item.paragraph_format.space_after = Pt(5)
    run = item.add_run(text)
    set_run_font(run, east="黑体", size={1: 19, 2: 15, 3: 12.5}.get(level, 11),
                 bold=True, color="1F3864")


def add_quote(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.9)
    paragraph.paragraph_format.right_indent = Cm(0.4)
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.45
    p_pr = paragraph._p.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "18")
    left.set(qn("w:space"), "10")
    left.set(qn("w:color"), "9DB7D5")
    border.append(left)
    p_pr.append(border)
    add_inline(paragraph, text, size=11, color="1F2937")


def add_code(doc, lines):
    result = doc.add_table(rows=1, cols=1)
    result.style = "Table Grid"
    cell = result.cell(0, 0)
    shade(cell, "F7F7F7")
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.line_spacing = 1.0
    paragraph.paragraph_format.space_after = Pt(0)
    for index, line in enumerate(lines):
        run = paragraph.add_run(line if line else " ")
        set_run_font(run, name="Consolas", size=8.8, color="333333")
        if index < len(lines) - 1:
            run.add_break()
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_table(doc, rows):
    header, body = rows[0], rows[1:]
    result = doc.add_table(rows=1, cols=len(header))
    result.style = "Table Grid"
    result.alignment = WD_TABLE_ALIGNMENT.CENTER
    for index, value in enumerate(header):
        cell = result.rows[0].cells[index]
        shade(cell, "DCE6F1")
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(value)
        set_run_font(run, east="黑体", size=9, bold=True)
    for row in body:
        cells = result.add_row().cells
        for index, value in enumerate(row):
            paragraph = cells[index].paragraphs[0]
            paragraph.paragraph_format.line_spacing = 1.12
            add_inline(paragraph, value, size=9)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_list(doc, text, checkbox=False):
    if checkbox:
        done = text.startswith("[x]") or text.startswith("[X]")
        content = text[4:].strip() if text[:3] in ("[ ]", "[x]", "[X]") else text
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(0.8)
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run("☑ " if done else "☐ ")
        set_run_font(run, size=11)
        add_inline(paragraph, content)
    else:
        paragraph = doc.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(3)
        paragraph.paragraph_format.line_spacing = 1.3
        add_inline(paragraph, text)


def convert():
    lines = open(SOURCE, encoding="utf-8").read().splitlines()
    doc = Document()
    setup(doc)

    i = 0
    in_code = False
    code_buf = []
    table_buf = []
    quote_buf = []

    def flush_quote():
        nonlocal quote_buf
        if quote_buf:
            add_quote(doc, "".join(quote_buf))
            quote_buf = []

    def flush_table():
        nonlocal table_buf
        if table_buf:
            rows = [r for r in table_buf if not re.fullmatch(r"\|[\s:|-]+\|", r.strip())]
            parsed = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
            parsed = [r for r in parsed if any(r)]
            if parsed:
                add_table(doc, parsed)
            table_buf = []

    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_quote()
            if in_code:
                add_code(doc, code_buf)
                code_buf = []
                in_code = False
            else:
                flush_table()
                in_code = True
            i += 1
            continue

        if in_code:
            code_buf.append(raw)
            i += 1
            continue

        if stripped.startswith("|"):
            flush_quote()
            table_buf.append(stripped)
            i += 1
            continue
        flush_table()

        if not stripped:
            flush_quote()
            i += 1
            continue

        # 引用块：">" 空行分段，连续引用行合并为一段
        if stripped.startswith(">"):
            content = stripped[1:].strip()
            if content:
                quote_buf.append(content)
            else:
                flush_quote()
            i += 1
            continue

        flush_quote()

        if stripped == "---":
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(2)
            border = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:color"), "BFBFBF")
            border.append(bottom)
            paragraph._p.get_or_add_pPr().append(border)
            i += 1
            continue

        if stripped.startswith("# "):
            add_heading(doc, stripped[2:].strip(), 1)
        elif stripped.startswith("### "):
            add_heading(doc, stripped[4:].strip(), 3)
        elif stripped.startswith("## "):
            add_heading(doc, stripped[3:].strip(), 2)
        elif stripped.startswith("- [ ]") or stripped.startswith("- [x]") or stripped.startswith("- [X]"):
            add_list(doc, stripped[2:].strip(), checkbox=True)
        elif stripped.startswith("- "):
            add_list(doc, stripped[2:].strip())
        elif re.match(r"^\d+\.\s", stripped):
            paragraph = doc.add_paragraph(style="List Number")
            paragraph.paragraph_format.space_after = Pt(3)
            add_inline(paragraph, re.sub(r"^\d+\.\s", "", stripped))
        else:
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(5)
            paragraph.paragraph_format.line_spacing = 1.38
            paragraph.paragraph_format.first_line_indent = Cm(0.74)
            add_inline(paragraph, stripped)
        i += 1

    if table_buf:
        flush_table()
    if quote_buf:
        flush_quote()
    if code_buf:
        add_code(doc, code_buf)

    doc.save(TARGET)
    return TARGET


if __name__ == "__main__":
    print("written:", convert())
