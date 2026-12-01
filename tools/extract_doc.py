#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Извлекает текст из .docx или .rtf в Markdown.

Примеры:
    python tools/extract_doc.py "C:/Downloads/Text.docx"
    python tools/extract_doc.py "C:/Downloads/Text.rtf" -o text.md
"""

import argparse
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

BOLD_OPEN = "\x01"
BOLD_CLOSE = "\x02"


# --------------------------------------------------------------------------
# DOCX
# --------------------------------------------------------------------------

def _styles(z):
    try:
        root = ET.fromstring(z.read("word/styles.xml"))
    except KeyError:
        return {}
    result = {}
    for style in root.iter(W + "style"):
        style_id = style.get(W + "styleId")
        name = style.find(W + "name")
        if style_id and name is not None:
            result[style_id] = name.get(W + "val", "")
    return result


def _heading_level(style_id, styles):
    name = styles.get(style_id, "")
    match = re.search(r"(\d+)", name)
    if not name:
        return 0
    if name.lower().startswith(("heading", "заголовок")):
        return min(int(match.group(1)), 6) if match else 1
    return 0


def _run_markdown(run):
    text = []
    for node in run:
        if node.tag == W + "t":
            text.append(node.text or "")
        elif node.tag == W + "tab":
            text.append("\t")
        elif node.tag == W + "br":
            text.append("\n")
    value = "".join(text)
    if not value.strip():
        return value

    props = run.find(W + "rPr")
    bold = props is not None and props.find(W + "b") is not None
    italic = props is not None and props.find(W + "i") is not None
    if bold:
        value = BOLD_OPEN + value + BOLD_CLOSE
    if italic:
        value = "*" + value + "*" if not bold else value
    return value


def _paragraph_markdown(paragraph):
    pieces = [_run_markdown(run) for run in paragraph.findall(W + "r")]
    text = "".join(pieces)

    # «склеиваем» соседние жирные куски: \x01a\x02\x01b\x02 -> \x01ab\x02
    text = re.sub(
        re.escape(BOLD_CLOSE) + r"(\s*)" + re.escape(BOLD_OPEN),
        r"\1",
        text,
    )
    text = re.sub(BOLD_OPEN + r"(.*?)" + BOLD_CLOSE, r"**\1**", text)
    text = text.replace(BOLD_OPEN, "").replace(BOLD_CLOSE, "")
    return text.rstrip()


def _table_markdown(table):
    rows = []
    for row in table.findall(W + "tr"):
        cells = []
        for cell in row.findall(W + "tc"):
            paragraphs = [_paragraph_markdown(p).strip() for p in cell.findall(W + "p")]
            cells.append("<br>".join(p for p in paragraphs if p).replace("|", "\\|"))
        rows.append(cells)
    if not rows:
        return ""

    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]
    lines = ["| " + " | ".join(rows[0]) + " |"]
    lines.append("|" + "|".join([" --- "] * width) + "|")
    for row in rows[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def docx_to_markdown(path):
    with zipfile.ZipFile(path) as z:
        styles = _styles(z)
        root = ET.fromstring(z.read("word/document.xml"))

    body = root.find(W + "body")
    if body is None:
        return ""

    blocks = []

    def walk(element):
        for child in element:
            if child.tag == W + "p":
                style = child.find(W + "pPr/" + W + "pStyle")
                level = _heading_level(style.get(W + "val") if style is not None else "", styles)
                text = _paragraph_markdown(child)
                if not text.strip():
                    continue
                blocks.append(("#" * level + " " + text) if level else text)
            elif child.tag == W + "tbl":
                table = _table_markdown(child)
                if table:
                    blocks.append(table)
            elif child.tag in (W + "sdt", W + "sdtContent"):
                walk(child)

    walk(body)
    return "\n\n".join(blocks).strip() + "\n"


# --------------------------------------------------------------------------
# RTF
# --------------------------------------------------------------------------

DROP_GROUPS = (
    "fonttbl", "colortbl", "stylesheet", "info", "pict", "object",
    "header", "footer", "headerl", "headerr", "footerl", "footerr",
    "themedata", "datastore", "latentstyles", "listtable",
    "listoverridetable", "rsidtbl", "generator", "xmlnstbl", "filetbl",
    "revtbl", "blipuid", "objdata", "shpinst", "sp",
)


def _drop_group(text, name):
    """Удаляет группу {...\\name ...} вместе со вложенными фигурными скобками."""
    opener = "{\\" + name
    result = []
    index = 0
    while True:
        start = text.find(opener, index)
        if start == -1:
            result.append(text[index:])
            break
        result.append(text[index:start])
        depth = 0
        pos = start
        while pos < len(text):
            if text[pos] == "{":
                depth += 1
            elif text[pos] == "}":
                depth -= 1
                if depth == 0:
                    pos += 1
                    break
            pos += 1
        index = pos
    return "".join(result)


def _drop_destinations(text):
    """Удаляет непечатаемые группы {\\* ...}."""
    result = []
    index = 0
    while True:
        start = text.find("{\\*", index)
        if start == -1:
            result.append(text[index:])
            break
        result.append(text[index:start])
        depth = 0
        pos = start
        while pos < len(text):
            if text[pos] == "{":
                depth += 1
            elif text[pos] == "}":
                depth -= 1
                if depth == 0:
                    pos += 1
                    break
            pos += 1
        index = pos
    return "".join(result)


def rtf_to_markdown(path):
    data = Path(path).read_bytes().decode("latin-1")

    codepage = re.search(r"\\ansicpg(\d+)", data)
    cp = "cp" + (codepage.group(1) if codepage else "1252")

    for name in DROP_GROUPS:
        data = _drop_group(data, name)
    data = _drop_destinations(data)

    out = []
    index = 0
    length = len(data)
    uc = 1  # сколько fallback-символов пропускать после \uN
    while index < length:
        char = data[index]
        if char == "\\":
            index += 1
            if index >= length:
                break
            code = data[index]
            if code in "\\{}":
                out.append(code)
                index += 1
            elif code == "'":
                hex_value = data[index + 1:index + 3]
                try:
                    out.append(bytes([int(hex_value, 16)]).decode(cp, errors="replace"))
                except ValueError:
                    pass
                index += 3
            elif code == "*":
                index += 1
            elif code == "u" and index + 1 < length and (
                data[index + 1] == "-" or data[index + 1].isdigit()
            ):
                match = re.match(r"(-?\d+)", data[index + 1:])
                value = int(match.group(1))
                if value < 0:
                    value += 65536
                out.append(chr(value))
                index += 1 + len(match.group(1))
                # пропускаем fallback-символы (по умолчанию один)
                skip = uc
                while skip > 0 and index < length:
                    if data[index] == "\\":
                        if index + 1 < length and data[index + 1] == "'":
                            index += 4
                        else:
                            control = re.match(r"\\([a-zA-Z]+)(-?\d+)? ?", data[index:])
                            index += control.end() if control else 2
                    else:
                        index += 1
                    skip -= 1
            else:
                match = re.match(r"([a-zA-Z]+)(-?\d+)? ?", data[index:])
                if not match:
                    index += 1
                    continue
                word = match.group(1)
                index += match.end()
                if word == "uc":
                    uc = int(match.group(2) or 1)
                if word in ("par", "line"):
                    out.append("\n")
                elif word == "tab":
                    out.append("\t")
                elif word in ("cell", "row"):
                    out.append("\t")
                elif word == "emdash":
                    out.append("—")
                elif word == "endash":
                    out.append("–")
                elif word == "lquote":
                    out.append("‘")
                elif word == "rquote":
                    out.append("’")
                elif word == "ldblquote":
                    out.append("“")
                elif word == "rdblquote":
                    out.append("”")
                elif word == "bullet":
                    out.append("•")
        elif char in "{}":
            index += 1
        elif char in "\r\n":
            index += 1
        else:
            out.append(char)
            index += 1

    text = "".join(out).replace("\r", "")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


# --------------------------------------------------------------------------

def extract(path):
    suffix = Path(path).suffix.lower()
    if suffix == ".docx":
        return docx_to_markdown(path)
    if suffix == ".rtf":
        return rtf_to_markdown(path)
    raise SystemExit(f"Поддерживаются только .docx и .rtf, получено: {suffix}")


def main():
    parser = argparse.ArgumentParser(description="Извлечь текст из .docx/.rtf в Markdown")
    parser.add_argument("file", help="путь к .docx или .rtf")
    parser.add_argument("-o", "--output", help="куда сохранить (по умолчанию — на экран)")
    args = parser.parse_args()

    text = extract(args.file)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Сохранено: {Path(args.output).resolve()}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)


if __name__ == "__main__":
    main()
