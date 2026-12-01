#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Единый список предметов: меню предметов и карточки на главной.

Список предметов хранится в ``tools/subjects.json``. Скрипт обновляет:

* блок ``<!-- subject-nav:start --> … <!-- subject-nav:end -->`` на каждой
  странице (меню предметов);
* блок ``<!-- hub-cards:start --> … <!-- hub-cards:end -->`` на главной
  (карточки предметов).

Примеры:
    python tools/subjects.py sync
    python tools/subjects.py list
"""

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUBJECTS_FILE = ROOT / "tools" / "subjects.json"
HUB = ROOT / "index.html"

NAV_START = "<!-- subject-nav:start -->"
NAV_END = "<!-- subject-nav:end -->"
CARD_START = "<!-- hub-cards:start -->"
CARD_END = "<!-- hub-cards:end -->"


def esc(value):
    return html.escape(str(value), quote=False)


def plural(number, one, few, many):
    if number % 10 == 1 and number % 100 != 11:
        return one
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return few
    return many


def load_subjects(path=SUBJECTS_FILE):
    data = json.loads(path.read_text(encoding="utf-8"))
    subjects = data.get("subjects", [])
    if not subjects:
        raise SystemExit("В tools/subjects.json нет ни одного предмета")
    return subjects


def save_subjects(subjects, path=SUBJECTS_FILE):
    data = {"subjects": subjects}
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def sections_on_page(page):
    """id разделов страницы (без hero) в порядке появления."""
    path = ROOT / page
    if not path.exists():
        return []
    document = path.read_text(encoding="utf-8")
    main = re.search(r"<main\b[^>]*>(.*?)</main>", document, re.S)
    body = main.group(1) if main else document
    return [
        sid for sid in re.findall(r'<section\b[^>]*\bid="([^"]+)"', body)
        if sid != "hero"
    ]


def page_meta(page):
    """Подпись карточки: число разделов или «Скоро»."""
    count = len(sections_on_page(page))
    if count:
        return f"{count} {plural(count, 'раздел', 'раздела', 'разделов')}", False
    return "Пока нет заданий", True


def render_nav(subjects, current_page, indent="      "):
    lines = [f'{indent}<nav class="subject-nav" aria-label="Предметы">']

    def link(href, label, current):
        aria = ' aria-current="page"' if current else ""
        return f'{indent}  <a class="subject-link" href="{href}"{aria}>{esc(label)}</a>'

    lines.append(link("index.html", "Все предметы", current_page == "index.html"))
    for subject in subjects:
        lines.append(link(
            subject["page"],
            subject.get("nav") or subject["title"],
            current_page == subject["page"],
        ))
    lines.append(f"{indent}</nav>")
    return "\n".join(lines)


def render_hub_cards(subjects, indent="          "):
    lines = []
    for number, subject in enumerate(subjects, 1):
        meta, soon = page_meta(subject["page"])
        if subject.get("materials_page") and not sections_on_page(subject["page"]):
            count = len(sections_on_page(subject["materials_page"]))
            if count:
                meta, soon = f"{count} {plural(count, 'работа', 'работы', 'работ')} в лабораторных", False
        meta_class = "meta is-soon" if soon else "meta"
        theme = html.escape(subject["id"], quote=True)
        page = html.escape(subject["page"], quote=True)
        lines.append(
            f'{indent}<a class="hero-card" href="{page}" data-subject="{theme}">\n'
            f'{indent}  <span class="hero-card-top">\n'
            f'{indent}    <span class="subject-mark">{esc(subject.get("mark", ""))}</span>\n'
            f'{indent}    <span class="num">{number:02d}</span>\n'
            f'{indent}  </span>\n'
            f'{indent}  <h3>{esc(subject["title"])}</h3>\n'
            f'{indent}  <p>{esc(subject.get("description", ""))}</p>\n'
            f'{indent}  <span class="{meta_class}">{esc(meta)}<span class="hub-arrow" aria-hidden="true">↗</span></span>\n'
            f'{indent}</a>'
        )
    return "\n".join(lines)


def replace_block(document, start, end, content):
    """Заменить всё между маркерами, сохранив отступ маркеров."""
    pattern = re.compile(r"([ \t]*)" + re.escape(start) + r".*?" + re.escape(end), re.S)

    def repl(match):
        indent = match.group(1)
        return f"{indent}{start}\n{content}\n{indent}{end}"

    return pattern.sub(repl, document, count=1)


def sync_page(page, subjects):
    path = ROOT / page
    if not path.exists():
        return False, f"нет файла {page}"

    document = path.read_text(encoding="utf-8")
    if NAV_START not in document or NAV_END not in document:
        return False, "нет маркеров меню предметов"

    nav_indent = re.search(r"([ \t]*)" + re.escape(NAV_START), document)
    indent = nav_indent.group(1) if nav_indent else "      "
    updated = replace_block(
        document, NAV_START, NAV_END,
        render_nav(subjects, page, indent=indent),
    )

    if page == HUB.name:
        if CARD_START not in document or CARD_END not in document:
            return False, "нет маркеров карточек главной"
        card_indent = re.search(r"([ \t]*)" + re.escape(CARD_START), document)
        indent = card_indent.group(1) if card_indent else "          "
        updated = replace_block(
            updated, CARD_START, CARD_END,
            render_hub_cards(subjects, indent=indent),
        )

    if updated == document:
        return False, "без изменений"

    path.write_text(updated, encoding="utf-8")
    return True, "обновлено"


def sync_all(quiet=False):
    subjects = load_subjects()
    pages = ["index.html"] + [subject["page"] for subject in subjects]
    seen = set()
    for page in pages:
        if page in seen:
            continue
        seen.add(page)
        changed, message = sync_page(page, subjects)
        if not quiet or changed:
            print(f"{page}: {message}")
    return 0


def list_subjects():
    subjects = load_subjects()
    print(f"Предметов: {len(subjects)}")
    for subject in subjects:
        meta, _soon = page_meta(subject["page"])
        mark = subject.get("mark", "—")
        print(f"  {mark:>3}  {subject['title']:<26} {subject['page']:<16} {meta}")


def main():
    parser = argparse.ArgumentParser(description="Меню предметов и карточки главной")
    parser.add_argument(
        "command", nargs="?", default="sync", choices=("sync", "list"),
        help="sync (по умолчанию) или list",
    )
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    if args.command == "list":
        list_subjects()
        return 0
    return sync_all(quiet=args.quiet)


if __name__ == "__main__":
    sys.exit(main())
