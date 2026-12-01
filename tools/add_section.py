#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Добавляет или обновляет раздел сайта из JSON.

Что делает автоматически:
  * собирает HTML секции (текст с переводом или упражнения);
  * вставляет её в index.html (в конец или перед указанным разделом);
  * добавляет ссылку в меню и карточку на главной;
  * пересчитывает нумерацию «Задание 01…», номера карточек и подпись в футере.

Примеры:
    python tools/add_section.py tools/content/russia.json
    python tools/add_section.py tools/content/past-simple.json --dry-run
"""

import argparse
import html
import json
import re
import sys
import tempfile
from pathlib import Path

from validate_content import validate

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PAGE = ROOT / "english.html"
SUBJECTS_FILE = ROOT / "tools" / "subjects.json"
EMPTY_START = "<!-- empty-section:start -->"
EMPTY_END = "<!-- empty-section:end -->"


# --------------------------------------------------------------------------
# Текст и разметка
# --------------------------------------------------------------------------

def esc(value):
    return html.escape(str(value), quote=False)


def md(value):
    """Экранирует HTML и превращает **текст** в <strong>текст</strong>."""
    text = esc(value)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def plural(number, one, few, many):
    if number % 10 == 1 and number % 100 != 11:
        return one
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return few
    return many


def vocab_chip(count):
    return f"{count} {plural(count, 'слово', 'слова', 'слов')}"


# --------------------------------------------------------------------------
# Секции
# --------------------------------------------------------------------------

def render_text_body(spec):
    lines = []

    if spec.get("task_note"):
        lines.append(f'        <p class="task-note">{md(spec["task_note"])}</p>')

    pairs = spec.get("pairs") or []
    if pairs:
        lines.append('        <div class="text-card">')
        for pair in pairs:
            if "heading" in pair:
                en = md(pair["heading"]["en"])
                ru = md(pair["heading"]["ru"])
                lines.append(f"""          <div class="text-pair">
            <div class="text-col en">
              <span class="lang">EN</span>
              <p><strong>{en}</strong></p>
            </div>
            <div class="text-col ru">
              <span class="lang">RU</span>
              <p><strong>{ru}</strong></p>
            </div>
          </div>""")
            else:
                en = md(pair["en"])
                ru = md(pair["ru"])
                lines.append(f"""          <div class="text-pair">
            <div class="text-col en">
              <span class="lang">EN</span>
              <p>{en}</p>
            </div>
            <div class="text-col ru">
              <span class="lang">RU</span>
              <p>{ru}</p>
            </div>
          </div>""")
        lines.append("        </div>")

    vocab = spec.get("vocab") or []
    if vocab:
        lines.append("""        <div class="subhead">
          <div>
            <h3>Словарь</h3>
            <p>Незнакомые слова и выражения из текста.</p>
          </div>
          <span class="chip vocab-count">%s</span>
        </div>
        <div class="toolbar">
          <label class="search">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.5-3.5"></path></svg>
            <span class="sr-only">Поиск по словарю</span>
            <input type="search" class="vocab-search" placeholder="Найти слово или перевод…" autocomplete="off">
          </label>
        </div>
        <ul class="vocab-grid">""" % vocab_chip(len(vocab)))
        for word, translation in vocab:
            lines.append(
                f'          <li class="vocab-item"><span class="vocab-en">{esc(word)}</span>'
                f'<span class="vocab-ru">{esc(translation)}</span></li>'
            )
        lines.append("        </ul>")
        lines.append(
            '        <p class="empty-state vocab-empty" hidden>'
            "Ничего не найдено. Попробуйте другое слово.</p>"
        )

    retelling = spec.get("retelling")
    if retelling:
        sentences = retelling.get("sentences") or []
        badge = esc(retelling.get("badge", "Бонус для зачёта"))
        title = esc(retelling.get("title", "Краткий пересказ текста"))
        lines.append(f"""        <details class="retelling" open>
          <summary><span>{badge}</span> {title}</summary>
          <ol class="answer-list">""")
        for sentence in sentences:
            lines.append(f"            <li>{md(sentence)}</li>")
        lines.append("          </ol>")
        if retelling.get("intro"):
            lines.append(f'          <p class="hint">{md(retelling["intro"])}</p>')
        lines.append("        </details>")

    return "\n".join(lines)


def render_exercise(exercise):
    number = exercise.get("number")
    instruction = exercise.get("instruction", "")
    chip = exercise.get("chip", "")
    items = exercise.get("items") or []
    pairs = exercise.get("pairs") or []
    hint = exercise.get("hint")

    lines = ["        <article class=\"exercise\">",
             "          <div class=\"exercise-head\">",
             "            <div>",
             f"              <h3>Упражнение {number}</h3>",
             f"              <p>{md(instruction)}</p>",
             "            </div>"]
    if chip:
        lines.append(f'            <span class="chip">{esc(chip)}</span>')
    lines += ["          </div>"]

    if pairs:
        lines.append('          <ol class="pair-list">')
        for pair in pairs:
            lines.append(f"""            <li>
              <p class="pair-original">{md(pair["ru"])}</p>
              <span class="pair-arrow" aria-hidden="true">→</span>
              <p class="pair-result">{md(pair["en"])}</p>
            </li>""")
        lines.append("          </ol>")
    else:
        lines.append('          <ol class="answer-list">')
        for item in items:
            lines.append(f"            <li>{md(item)}</li>")
        lines.append("          </ol>")

    if hint:
        lines.append(f'          <p class="hint">{md(hint)}</p>')

    lines.append("        </article>")
    return "\n".join(lines)


def render_exercises_body(spec):
    lines = []
    for group in spec.get("groups") or []:
        if group.get("heading"):
            chip = group.get("chip", "")
            chip_html = f'\n          <span class="chip">{esc(chip)}</span>' if chip else ""
            lines.append(f"""        <div class="subhead">
          <div>
            <h3>{md(group["heading"])}</h3>
            <p>{md(group.get("note", ""))}</p>
          </div>{chip_html}
        </div>""")
        for exercise in group.get("exercises") or []:
            lines.append(render_exercise(exercise))
    return "\n".join(lines)


def render_lab_body(spec):
    """Лабораторная работа: цель, оборудование, ход, результаты, вывод."""
    lines = []

    def block(title, inner):
        lines.append(f"""        <div class="lab-block">
          <h3>{title}</h3>
{inner}
        </div>""")

    goal = spec.get("goal")
    if goal:
        block("Цель работы", f"          <p>{md(goal)}</p>")

    equipment = spec.get("equipment") or []
    if equipment:
        items = "\n".join(f"            <li>{md(item)}</li>" for item in equipment)
        block("Оборудование", f'          <ul class="answer-list">\n{items}\n          </ul>')

    steps = spec.get("steps") or []
    if steps:
        items = "\n".join(f"            <li>{md(item)}</li>" for item in steps)
        block("Ход работы", f'          <ol class="answer-list">\n{items}\n          </ol>')

    results = spec.get("results")
    if isinstance(results, str) and results:
        block("Результаты", f"          <p>{md(results)}</p>")
    elif isinstance(results, list) and results:
        rows = []
        for entry in results:
            if isinstance(entry, dict):
                label = md(entry.get("label", ""))
                value = md(entry.get("value", ""))
                rows.append(f'            <li><span>{label}</span><strong>{value}</strong></li>')
            else:
                rows.append(f'            <li><span></span><strong>{md(entry)}</strong></li>')
        block(
            "Результаты",
            '          <ul class="result-list">\n' + "\n".join(rows) + "\n          </ul>",
        )

    conclusion = spec.get("conclusion")
    if conclusion:
        block("Вывод", f"          <p>{md(conclusion)}</p>")

    return '        <div class="lab-card">\n' + "\n".join(lines) + "\n        </div>"


def render_section(spec, kicker):
    sid = spec["id"]
    title = esc(spec["title"])
    description = md(spec.get("description", ""))
    kind = spec.get("type")
    if kind == "text":
        body = render_text_body(spec)
    elif kind == "lab":
        body = render_lab_body(spec)
    else:
        body = render_exercises_body(spec)
    has_vocab = bool(spec.get("vocab"))
    attr = " data-vocab" if has_vocab else ""

    return f"""    <section id="{sid}" class="section"{attr}>
      <div class="container">
        <div class="section-head">
          <div>
            <p class="section-kicker">{kicker}</p>
            <h2>{title}</h2>
          </div>
          <p class="section-desc">{description}</p>
        </div>
{body}
      </div>
    </section>"""


# --------------------------------------------------------------------------
# Работа с index.html
# --------------------------------------------------------------------------

SECTION_OPEN = re.compile(r'<section\b[^>]*\bid="([^"]+)"[^>]*>')


def find_sections(document):
    """Список (начало, конец, id) для всех section внутри <main>."""
    main_start = document.index("<main")
    main_end = document.index("</main>")
    result = []
    position = main_start
    while True:
        match = SECTION_OPEN.search(document, position, main_end)
        if not match:
            break
        close = document.index("</section>", match.end())
        end = close + len("</section>")
        result.append((match.start(), end, match.group(1)))
        position = end
    return result


def section_title(document, start, end):
    match = re.search(r"<h2>(.*?)</h2>", document[start:end], re.S)
    return re.sub(r"<[^>]+>", "", match.group(1)).strip() if match else ""


def set_section_kickers(document, label="Задание"):
    sections = find_sections(document)
    shifts = 0
    for index, (start, end, _sid) in enumerate(sections, 1):
        start += shifts
        end += shifts
        block = document[start:end]
        new_block, count = re.subn(
            r'(<p class="section-kicker">)[^<]*(</p>)',
            rf"\g<1>{label} {index:02d}\g<2>",
            block,
            count=1,
        )
        if count:
            document = document[:start] + new_block + document[end:]
            shifts += len(new_block) - len(block)
    return document


def card_html(spec, number):
    sid = spec["id"]
    card = spec.get("card") or {}
    description = card.get("description") or spec.get("description", "")
    default_meta = {
        "text": "Перевод + словарь",
        "lab": "Лабораторная работа",
    }.get(spec.get("type"), "Упражнения")
    meta = card.get("meta") or default_meta
    return f"""          <a class="hero-card" href="#{sid}">
            <span class="num">{number:02d}</span>
            <h3>{esc(spec['title'])}</h3>
            <p>{md(description)}</p>
            <span class="meta">{esc(meta)}</span>
          </a>"""


def sync_nav(document, specs, sections):
    nav_match = re.search(r'(<nav class="nav"[^>]*>)(.*?)(</nav>)', document, re.S)
    if not nav_match:
        return document

    existing = {}
    for match in re.finditer(r'<a href="#([^"]+)"[^>]*>(.*?)</a>', nav_match.group(2), re.S):
        existing[match.group(1)] = match.group(2).strip()

    labels = {spec["id"]: spec.get("nav") or spec["title"] for spec in specs}
    links = []
    for _start, _end, sid in sections:
        label = labels.get(sid) or existing.get(sid)
        if not label:
            continue
        links.append(f'        <a href="#{sid}">{esc(label)}</a>')

    new_nav = nav_match.group(1) + "\n" + "\n".join(links) + "\n      " + nav_match.group(3)
    return document[:nav_match.start()] + new_nav + document[nav_match.end():]


def sync_cards(document, specs, sections):
    wrap = re.search(r'(<div class="hero-cards">)(.*?)(</div>\s*</div>\s*</section>)', document, re.S)
    if not wrap:
        return document

    existing = {}
    for match in re.finditer(r'[ \t]*(<a class="hero-card"[^>]*>)(.*?)(</a>)', wrap.group(2), re.S):
        href = re.search(r'href="#([^"]+)"', match.group(1))
        if href:
            existing[href.group(1)] = match.group(0)

    specs_by_id = {spec["id"]: spec for spec in specs}
    cards = []
    number = 0
    for _start, _end, sid in sections:
        if sid not in existing and sid not in specs_by_id:
            continue
        number += 1
        if sid in specs_by_id:
            block = card_html(specs_by_id[sid], number)
        else:
            block = existing.get(sid)
            if block is None:
                continue
            block = re.sub(r'(<span class="num">)\d+(</span>)',
                           rf"\g<1>{number:02d}\g<2>", block, count=1)
        cards.append(block)

    new_inner = "\n" + "\n".join(cards) + "\n        "
    return document[:wrap.start(2)] + new_inner + document[wrap.end(2):]


def sync_footer(document, sections):
    titles = [section_title(document, start, end) for start, end, _sid in sections]
    titles = [title for title in titles if title]
    if not titles:
        return document
    return re.sub(
        r'(<p class="footer-note">).*?(</p>)',
        r"\g<1>" + " · ".join(titles) + r"\g<2>",
        document,
        count=1,
        flags=re.S,
    )


def remove_empty_state(document):
    """Убирает заглушку «разделов пока нет» с пустой страницы предмета."""
    if EMPTY_START not in document or EMPTY_END not in document:
        return document
    document = re.sub(
        r"[ \t]*" + re.escape(EMPTY_START) + r".*?" + re.escape(EMPTY_END) + r"\n?",
        "",
        document,
        count=1,
        flags=re.S,
    )
    return re.sub(r"\n{3,}", "\n\n", document)


def kicker_for_page(target):
    """Подпись нумерации для страницы: «Задание», «Задача», «Работа»."""
    try:
        data = json.loads(SUBJECTS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "Задание"
    for subject in data.get("subjects", []):
        if subject.get("page") == target.name:
            return subject.get("kicker", "Задание")
    return "Задание"


def apply_spec(document, spec, specs, kicker_label="Задание"):
    document = remove_empty_state(document)
    sections = find_sections(document)
    kicker = f"{kicker_label} 00"
    block = render_section(spec, kicker)

    existing = {sid: (start, end) for start, end, sid in sections}
    if spec["id"] in existing:
        start, end = existing[spec["id"]]
        start = document.rfind("\n", 0, start) + 1
        document = document[:start] + block + document[end:]
    else:
        before = spec.get("before")
        if before and before in existing:
            position = existing[before][0]
            position = document.rfind("\n", 0, position) + 1
            tail = document[position:].lstrip()
            document = document[:position].rstrip() + "\n\n" + block + "\n\n    " + tail
        else:
            position = document.index("</main>")
            tail = document[position:].lstrip()
            document = document[:position].rstrip() + "\n\n" + block + "\n  " + tail

    document = set_section_kickers(document, kicker_label)
    sections = find_sections(document)
    document = sync_nav(document, specs, sections)
    document = sync_cards(document, specs, sections)
    document = sync_footer(document, sections)
    return document


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Добавить раздел на страницу предмета")
    parser.add_argument("spec", help="путь к JSON-описанию раздела")
    parser.add_argument("--dry-run", action="store_true", help="только показать HTML")
    parser.add_argument("--check", action="store_true", help="проверить JSON и страницу, не записывая изменения")
    parser.add_argument(
        "--page",
        help="страница предмета: english.html, math.html, chemistry.html, labs.html "
             "(по умолчанию english.html)",
    )
    parser.add_argument(
        "--index",
        help="устаревший алиас --page (для проверки на копии)",
    )
    args = parser.parse_args()

    spec_path = Path(args.spec)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"Не удалось прочитать JSON {spec_path}: {error}") from error

    errors = validate(spec)
    if errors:
        raise SystemExit("\n".join([f"Ошибка в {spec_path}:", *(f"  - {error}" for error in errors)]))

    if args.dry_run:
        sys.stdout.reconfigure(encoding="utf-8")
        print(render_section(spec, "Задание 00"))
        return

    target_name = args.page or args.index or DEFAULT_PAGE.name
    target = Path(target_name)
    if not target.is_absolute():
        target = ROOT / target
    if not target.exists():
        raise SystemExit(f"Файл не найден: {target}")

    try:
        document = target.read_text(encoding="utf-8")
    except OSError as error:
        raise SystemExit(f"Не удалось прочитать страницу {target}: {error}") from error
    sections = find_sections(document)
    if spec.get("before") and spec["before"] not in {sid for _start, _end, sid in sections}:
        raise SystemExit(f"Раздел before не найден на странице: #{spec['before']}")
    updated = apply_spec(document, spec, [spec], kicker_for_page(target))

    if args.check:
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=target.suffix, delete=False) as temp:
                temp.write(updated)
                temp_path = Path(temp.name)
            from check_html import analyze
            _content, _checker, problems, _duplicates = analyze(temp_path)
        finally:
            if "temp_path" in locals():
                temp_path.unlink(missing_ok=True)
        if problems:
            raise SystemExit("Проверка страницы не прошла:\n" + "\n".join(f"  - {problem}" for problem in problems))
        print(f"Проверка пройдена: {target} не изменён.")
        return

    if updated != document:
        backup = target.with_suffix(target.suffix + ".bak")
        if not backup.exists():
            backup.write_text(document, encoding="utf-8")
        target.write_text(updated, encoding="utf-8")
        print(f"Обновлено: {target} (резервная копия: {backup.name})")
        print(f"Раздел: #{spec['id']} — {spec['title']}")
        if target.name == "english.html":
            print("Не забудьте пересобрать Word: python tools/build_docx.py")
    else:
        print("Изменений нет.")


if __name__ == "__main__":
    main()
