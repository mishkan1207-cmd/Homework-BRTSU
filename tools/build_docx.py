# -*- coding: utf-8 -*-
"""Собирает готовую домашнюю работу в формате .docx."""

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from homework_data import (
    EX1, EX2, EX6, EX7, EX9, VERBS, TRANSLATION, VOCAB, RETELLING,
    PAST_EX1, PAST_EX2, PAST_EX3, PAST_EX4, PAST_EX5,
    CONT_PAST_EX1, CONT_PAST_EX2, CONT_PAST_EX3, CONT_PAST_EX4,
    CONT_MIX_EX1, CONT_MIX_EX2, CONT_MIX_EX3,
    RUSSIA_TRANSLATION, RUSSIA_VOCAB, RUSSIA_RETELLING,
)

SITE_INDEX = Path(__file__).resolve().parent.parent / "english.html"
if not SITE_INDEX.exists():
    SITE_INDEX = Path(__file__).resolve().parent.parent / "index.html"
CONTENT_DIR = Path(__file__).resolve().parent / "content"
HARDCODED_IDS = {
    "present-simple", "past-simple", "continuous",
    "irregular", "bratsk", "russia",
}


def site_section_ids():
    """id всех секций сайта в порядке их появления на странице."""
    if not SITE_INDEX.exists():
        return []
    return re.findall(r'<section id="([\w-]+)"', SITE_INDEX.read_text(encoding="utf-8"))


def section_number(sid, default=0):
    """Номер раздела на сайте (1-based), иначе default."""
    ids = site_section_ids()
    return ids.index(sid) + 1 if sid in ids else default


def load_content_specs():
    """Описания новых разделов из tools/content/*.json в порядке сайта."""
    specs = {}
    for path in sorted(CONTENT_DIR.glob("*.json")):
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            print(f"Пропуск {path.name}: {error}")
            continue
        sid = spec.get("id")
        if sid and sid not in HARDCODED_IDS and spec.get("type") in ("text", "exercises"):
            specs[sid] = spec
    order = site_section_ids()
    ids = [sid for sid in order if sid in specs]
    ids += [sid for sid in specs if sid not in order]
    return [(sid, specs[sid]) for sid in ids]

FONT = "Times New Roman"
INK = RGBColor(0x1F, 0x29, 0x33)
GRAY = RGBColor(0x6B, 0x72, 0x80)
ACCENT = RGBColor(0xB4, 0x53, 0x09)
ACCENT_DARK = RGBColor(0x8A, 0x3F, 0x07)
GREEN = RGBColor(0x15, 0x80, 0x3D)
AMBER = RGBColor(0x92, 0x40, 0x0E)
RED = RGBColor(0xB9, 0x1C, 0x1C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

doc = Document()

# Page and base style
section = doc.sections[0]
section.page_width = Cm(21.0)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.0)
section.bottom_margin = Cm(2.0)
section.left_margin = Cm(2.2)
section.right_margin = Cm(2.2)

normal = doc.styles["Normal"]
normal.font.name = FONT
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(6)
rpr = normal.element.get_or_add_rPr()
rfonts = rpr.get_or_add_rFonts()
rfonts.set(qn("w:eastAsia"), FONT)


def add_runs(p, text, *, size=None, color=None, italic=False):
    """Добавляет текст, превращая **...** в жирный фрагмент."""
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if not part:
            continue
        is_bold = part.startswith("**") and part.endswith("**") and len(part) > 4
        content = part[2:-2] if is_bold else part
        run = p.add_run(content)
        if is_bold:
            run.bold = True
        if italic:
            run.italic = True
        if size is not None:
            run.font.size = Pt(size)
        if color is not None:
            run.font.color.rgb = color


def add_text_paragraph(text, *, size=12, color=None, italic=False, bold=False,
                       align=None, space_before=0, space_after=6,
                       left_indent=None, first_line_indent=None,
                       keep_with_next=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if left_indent is not None:
        pf.left_indent = Cm(left_indent)
    if first_line_indent is not None:
        pf.first_line_indent = Cm(first_line_indent)
    if align is not None:
        p.alignment = align
    pf.keep_with_next = keep_with_next

    if bold:
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(size)
        if italic:
            run.italic = True
        if color is not None:
            run.font.color.rgb = color
    else:
        add_runs(p, text, size=size, color=color, italic=italic)
    return p


def add_bottom_border(p, color="B45309", sz=8):
    p_pr = p._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    spacing = p_pr.find(qn("w:spacing"))
    if spacing is not None:
        spacing.addprevious(p_bdr)
    else:
        p_pr.append(p_bdr)


def heading(text, *, size=15, color=INK, space_before=18, space_after=8, border=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = color
    if border:
        add_bottom_border(p)
    return p


def exercise_heading(number, instruction):
    heading(f"Упражнение {number}", size=12.5, color=ACCENT_DARK,
            space_before=14, space_after=4)
    add_text_paragraph(instruction, size=11, color=GRAY, italic=True,
                       space_after=8)


def numbered_item(number, text, *, space_after=4):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.8)
    pf.first_line_indent = Cm(-0.8)
    pf.space_after = Pt(space_after)
    run = p.add_run(f"{number}. ")
    run.bold = True
    add_runs(p, text)
    return p


# Title block
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
run = p.add_run("ДОМАШНЯЯ РАБОТА")
run.bold = True
run.font.size = Pt(20)
run.font.color.rgb = INK

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(4)
run = p.add_run("по английскому языку")
run.italic = True
run.font.size = Pt(13)
run.font.color.rgb = GRAY

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(10)
run = p.add_run("Present Simple · Past Simple · Continuous · Irregular Verbs · Bratsk · Russia")
run.font.size = Pt(10.5)
run.font.color.rgb = ACCENT

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(14)
add_bottom_border(p, "B45309", 10)

add_text_paragraph("ФИО: ________________________________________________", space_after=4)
add_text_paragraph("Группа: ______________________          Дата: ________________", space_after=18)

# 1. Present Simple
heading(f"{section_number('present-simple', 1)}. Present Simple", size=16, border=True, space_before=6, space_after=10)

exercise_heading(
    1,
    "Переведите предложения. Поставьте глаголы в утвердительную, "
    "вопросительную и отрицательную формы Present Simple.",
)

for i, (ru, forms) in enumerate(EX1, 1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(7)
    pf.space_after = Pt(2)
    pf.keep_with_next = True
    run = p.add_run(f"{i}. ")
    run.bold = True
    run = p.add_run(ru)
    run.italic = True
    run.font.color.rgb = GRAY

    labels = (("+", GREEN), ("?", AMBER), ("–", RED))
    for index, ((label, color), sentence) in enumerate(zip(labels, forms)):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.8)
        pf.space_after = Pt(1)
        pf.keep_with_next = index < 2
        run = p.add_run(f"{label}  ")
        run.bold = True
        run.font.color.rgb = color
        p.add_run(sentence)

exercise_heading(2, "Раскройте скобки, употребляя глаголы в Present Simple.")
for i, sentence in enumerate(EX2, 1):
    numbered_item(i, sentence)

exercise_heading(
    6,
    "Замените местоимение I на he или she по образцу. Не забудьте изменить "
    "форму глагола и притяжательное местоимение.",
)
for i, (original, result) in enumerate(EX6, 1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.8)
    pf.first_line_indent = Cm(-0.8)
    pf.space_after = Pt(4)
    run = p.add_run(f"{i}. ")
    run.bold = True
    run = p.add_run(original)
    run.italic = True
    run.font.color.rgb = GRAY
    run = p.add_run("  →  ")
    run.font.color.rgb = ACCENT
    add_runs(p, result)

exercise_heading(
    7,
    "Допишите окончания глаголов (-s или -es) там, где это нужно.",
)
for i, (sentence, note) in enumerate(EX7, 1):
    p = numbered_item(i, sentence)
    if note:
        run = p.add_run(f"  ({note})")
        run.italic = True
        run.font.size = Pt(10)
        run.font.color.rgb = GRAY

exercise_heading(9, "Заполните пропуски, используя don't или doesn't.")
for i, sentence in enumerate(EX9, 1):
    numbered_item(i, sentence)

add_text_paragraph(
    "Men и people — множественное число (a man — men, a person — people), "
    "поэтому с ними используется don't.",
    size=10.5, color=GRAY, italic=True, space_before=6, space_after=6,
)

def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, *, bold=False, color=None, size=10.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = color


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)


def cant_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def set_col_widths(table, widths):
    table.autofit = False
    tbl_w = table._tbl.tblPr.find(qn("w:tblW"))
    if tbl_w is not None:
        tbl_w.set(qn("w:w"), str(int(sum(widths) * 567)))
        tbl_w.set(qn("w:type"), "dxa")
    for idx, width in enumerate(widths):
        table.columns[idx].width = Cm(width)
    for row in table.rows:
        for idx, width in enumerate(widths):
            row.cells[idx].width = Cm(width)


def add_vocab_table(vocab):
    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for i, title in enumerate(("Слово / выражение", "Перевод")):
        cell = table.rows[0].cells[i]
        set_cell_text(cell, title, bold=True, color=WHITE, size=10)
        shade_cell(cell, "1F2933")
    cant_split(table.rows[0])
    repeat_header(table.rows[0])

    for index, (word, translation) in enumerate(vocab):
        row = table.add_row()
        set_cell_text(row.cells[0], word, bold=True, size=10.5, color=INK)
        set_cell_text(row.cells[1], translation, size=10.5, color=GRAY)
        if index % 2 == 1:
            for cell in row.cells:
                shade_cell(cell, "FBF7EF")
        cant_split(row)

    set_col_widths(table, [7.6, 9.0])


def add_translation(blocks):
    for block in blocks:
        if isinstance(block, tuple):
            kind, text = block
        else:
            kind, text = "p", block
        if kind == "h":
            heading(text, size=12.5, color=ACCENT_DARK, space_before=10, space_after=4)
        else:
            add_text_paragraph(
                text,
                align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                first_line_indent=1.25,
                space_after=6,
            )


def add_pairs(pairs):
    for i, (original, result) in enumerate(pairs, 1):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.8)
        pf.first_line_indent = Cm(-0.8)
        pf.space_after = Pt(4)
        run = p.add_run(f"{i}. ")
        run.bold = True
        run = p.add_run(original)
        run.italic = True
        run.font.color.rgb = GRAY
        run = p.add_run("  →  ")
        run.font.color.rgb = ACCENT
        add_runs(p, result)


# 2. Past Simple
heading(f"{section_number('past-simple', 2)}. Past Simple", size=16, border=True, space_before=20, space_after=10)

exercise_heading(1, "Раскройте скобки, употребляя глаголы в Past Simple.")
for i, sentence in enumerate(PAST_EX1, 1):
    numbered_item(i, sentence)

exercise_heading(
    2,
    "Поставьте глагол в нужную форму Past Simple. Обратите внимание, в какой "
    "форме должно стоять предложение — утвердительной, вопросительной или "
    "отрицательной.",
)
for i, sentence in enumerate(PAST_EX2, 1):
    numbered_item(i, sentence)

exercise_heading(3, "Вставьте глагол to be в требуемой форме Past Simple.")
for i, sentence in enumerate(PAST_EX3, 1):
    numbered_item(i, sentence)

exercise_heading(4, "Переведите предложения на английский язык.")
add_pairs(PAST_EX4)

exercise_heading(5, "Раскройте скобки, употребляя глаголы в Present Simple или Past Simple.")
for i, sentence in enumerate(PAST_EX5, 1):
    numbered_item(i, sentence)
add_text_paragraph(
    "Маркеры yesterday, last week, ago указывают на Past Simple, а usually, "
    "every day, as a rule — на Present Simple.",
    size=10.5, color=GRAY, italic=True, space_before=6, space_after=6,
)

# 3. Continuous
heading(f"{section_number('continuous', 3)}. Continuous", size=16, border=True, space_before=20, space_after=10)

heading("Past Continuous", size=13, color=ACCENT_DARK, space_before=4, space_after=4)

exercise_heading(1, "Раскройте скобки, употребляя глаголы в форме Past Continuous.")
for i, sentence in enumerate(CONT_PAST_EX1, 1):
    numbered_item(i, sentence)

exercise_heading(2, "Раскройте скобки, употребляя глаголы в Present Continuous или Past Continuous.")
for i, sentence in enumerate(CONT_PAST_EX2, 1):
    numbered_item(i, sentence)

exercise_heading(3, "Раскройте скобки, употребляя глаголы в форме Past Simple или Past Continuous.")
for i, sentence in enumerate(CONT_PAST_EX3, 1):
    numbered_item(i, sentence)

exercise_heading(4, "Раскройте скобки, употребляя глаголы в форме Past Simple или Past Continuous.")
for i, sentence in enumerate(CONT_PAST_EX4, 1):
    numbered_item(i, sentence)
add_text_paragraph(
    "Длинное действие — Past Continuous, короткое действие, которое его "
    "прервало, — Past Simple.",
    size=10.5, color=GRAY, italic=True, space_before=6, space_after=6,
)

heading(
    "Present, Past и Future Continuous",
    size=13, color=ACCENT_DARK, space_before=14, space_after=4,
)

exercise_heading(
    1,
    "Раскройте скобки, употребив глагол в форме Present Continuous, "
    "Past Continuous или Future Continuous.",
)
for i, sentence in enumerate(CONT_MIX_EX1, 1):
    numbered_item(i, sentence)

exercise_heading(
    2,
    "Поставьте правильную форму глагола to be, чтобы употребить Present, "
    "Past или Future Continuous.",
)
for i, sentence in enumerate(CONT_MIX_EX2, 1):
    numbered_item(i, sentence)

exercise_heading(
    3,
    "Поставьте глагол в нужную форму: Present Simple, Past Simple, Future "
    "Simple, Present Continuous, Past Continuous или Future Continuous.",
)
for i, sentence in enumerate(CONT_MIX_EX3, 1):
    numbered_item(i, sentence)
add_text_paragraph(
    "Смотрите на указатель времени: every week → Present Simple, yesterday → "
    "Past Simple, tomorrow → Future Simple, now → Present Continuous, "
    "at four o'clock yesterday → Past Continuous, from five till eight "
    "tomorrow → Future Continuous.",
    size=10.5, color=GRAY, italic=True, space_before=6, space_after=6,
)

# 4. Irregular Verbs
heading(f"{section_number('irregular', 4)}. Irregular Verbs", size=16, border=True, space_before=20, space_after=10)
add_text_paragraph(
    "Три формы неправильных глаголов с переводом.",
    size=11, color=GRAY, italic=True, space_after=8,
)

verbs_table = doc.add_table(rows=1, cols=4)
verbs_table.style = "Table Grid"
verbs_table.alignment = WD_TABLE_ALIGNMENT.CENTER

headers = ["Infinitive (V1)", "Past Simple (V2)", "Participle II (V3)", "Перевод"]
for i, title in enumerate(headers):
    cell = verbs_table.rows[0].cells[i]
    set_cell_text(cell, title, bold=True, color=WHITE, size=9.5)
    shade_cell(cell, "1F2933")
cant_split(verbs_table.rows[0])
repeat_header(verbs_table.rows[0])

for index, (v1, v2, v3, translation) in enumerate(VERBS):
    row = verbs_table.add_row()
    values = (v1, v2, v3, translation)
    for i, value in enumerate(values):
        cell = row.cells[i]
        set_cell_text(cell, value, bold=(i == 0), size=10.5,
                      color=(GRAY if i == 3 else INK))
        if index % 2 == 1:
            shade_cell(cell, "FBF7EF")
    cant_split(row)

set_col_widths(verbs_table, [3.8, 4.2, 4.2, 4.2])

add_text_paragraph(
    "Подсказка: в формах V2 и V3 глагол read читается как /red/, а не /riːd/.",
    size=10.5, color=GRAY, italic=True, space_before=6, space_after=6,
)

# 5. Bratsk
heading(f"{section_number('bratsk', 5)}. Bratsk", size=16, border=True, space_before=20, space_after=10)
heading("Перевод текста", size=13, color=ACCENT_DARK, space_before=4, space_after=6)

add_translation(TRANSLATION)

heading("Словарь", size=13, color=ACCENT_DARK, space_before=16, space_after=6)

add_vocab_table(VOCAB)

heading(
    "Краткий пересказ текста (для устного ответа)",
    size=13, color=ACCENT_DARK, space_before=16, space_after=4,
)
add_text_paragraph(
    "12 предложений по тексту «Bratsk».",
    size=10.5, color=GRAY, italic=True, space_after=8,
)
for i, sentence in enumerate(RETELLING, 1):
    numbered_item(i, sentence)

# 6. Russia
heading(f"{section_number('russia', 6)}. Russia", size=16, border=True, space_before=20, space_after=10)
heading("Перевод текста", size=13, color=ACCENT_DARK, space_before=4, space_after=6)

add_translation(RUSSIA_TRANSLATION)

heading("Словарь", size=13, color=ACCENT_DARK, space_before=16, space_after=6)

add_vocab_table(RUSSIA_VOCAB)

heading(
    "Краткий пересказ текста (для устного ответа)",
    size=13, color=ACCENT_DARK, space_before=16, space_after=4,
)
add_text_paragraph(
    "12 предложений по тексту «Russia».",
    size=10.5, color=GRAY, italic=True, space_after=8,
)
for i, sentence in enumerate(RUSSIA_RETELLING, 1):
    numbered_item(i, sentence)

# 7+. Sections described in tools/content/*.json (added via add_section.py)
for offset, (sid, spec) in enumerate(load_content_specs()):
    title = spec.get("title", sid)
    number = section_number(sid) or (7 + offset)
    heading(f"{number}. {title}", size=16, border=True, space_before=20, space_after=10)

    if spec.get("type") == "text":
        blocks = []
        for pair in spec.get("pairs", []):
            if "heading" in pair:
                blocks.append(("h", pair["heading"]["ru"]))
            elif "ru" in pair:
                blocks.append(pair["ru"])
        if blocks:
            heading("Перевод текста", size=13, color=ACCENT_DARK,
                    space_before=4, space_after=6)
            add_translation(blocks)

        vocab = spec.get("vocab") or []
        if vocab:
            heading("Словарь", size=13, color=ACCENT_DARK,
                    space_before=16, space_after=6)
            add_vocab_table(vocab)

        sentences = (spec.get("retelling") or {}).get("sentences") or []
        if sentences:
            heading(
                "Краткий пересказ текста (для устного ответа)",
                size=13, color=ACCENT_DARK, space_before=16, space_after=4,
            )
            add_text_paragraph(
                f"{len(sentences)} предложений по тексту «{title}».",
                size=10.5, color=GRAY, italic=True, space_after=8,
            )
            for i, sentence in enumerate(sentences, 1):
                numbered_item(i, sentence)
    else:
        for group in spec.get("groups", []):
            if group.get("heading"):
                heading(group["heading"], size=13, color=ACCENT_DARK,
                        space_before=14, space_after=4)
            if group.get("note"):
                add_text_paragraph(group["note"], size=10.5, color=GRAY,
                                   italic=True, space_after=6)
            for position, exercise in enumerate(group.get("exercises", []), 1):
                exercise_heading(
                    exercise.get("number", position),
                    exercise.get("instruction", ""),
                )
                pairs = exercise.get("pairs")
                if pairs:
                    add_pairs([(p.get("ru", ""), p.get("en", "")) for p in pairs])
                for i, item in enumerate(exercise.get("items", []), 1):
                    numbered_item(i, item)
                if exercise.get("hint"):
                    add_text_paragraph(exercise["hint"], size=10.5, color=GRAY,
                                       italic=True, space_before=6, space_after=6)

# Footer with page number
footer = section.footer
p = footer.paragraphs[0]
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Домашняя работа по английскому языку · стр. ")
run.font.size = Pt(9)
run.font.color.rgb = GRAY

run = p.add_run()
run.font.size = Pt(9)
run.font.color.rgb = GRAY
fld_begin = OxmlElement("w:fldChar")
fld_begin.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText")
instr.set(qn("xml:space"), "preserve")
instr.text = "PAGE"
fld_end = OxmlElement("w:fldChar")
fld_end.set(qn("w:fldCharType"), "end")
run._r.append(fld_begin)
run._r.append(instr)
run._r.append(fld_end)

doc.core_properties.title = "Домашняя работа по английскому языку"
doc.core_properties.subject = (
    "Present Simple, Past Simple, Continuous, Irregular Verbs, "
    "Bratsk, Russia, The USA, The United Kingdom"
)
doc.core_properties.author = ""

out = Path(__file__).resolve().parent.parent / "english-homework.docx"
out.parent.mkdir(parents=True, exist_ok=True)
doc.save(out)
print(f"Saved: {out.resolve()}")

