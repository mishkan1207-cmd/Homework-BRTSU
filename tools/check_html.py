#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверяет страницы сайта: теги, id, разделы, меню, карточки и меню предметов.

Примеры:
    python tools/check_html.py                # хаб + все страницы предметов
    python tools/check_html.py english.html   # одна страница
    python tools/check_html.py --quiet        # только ошибки
"""

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUBJECTS_FILE = ROOT / "tools" / "subjects.json"

NAV_START = "<!-- subject-nav:start -->"
NAV_END = "<!-- subject-nav:end -->"
CARD_START = "<!-- hub-cards:start -->"
CARD_END = "<!-- hub-cards:end -->"

VOID = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.errors = []
        self.ids = {}
        self.sections = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.setdefault(attributes["id"], []).append(self.getpos())
        if tag == "section":
            self.sections.append(attributes.get("id"))
        if tag not in VOID:
            self.stack.append((tag, self.getpos()))

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.errors.append(f"лишний </{tag}> в {self.getpos()}")
            return
        if self.stack[-1][0] != tag:
            self.errors.append(
                f"несовпадение: ожидался </{self.stack[-1][0]}> "
                f"(открыт в {self.stack[-1][1]}), получен </{tag}> в {self.getpos()}"
            )
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    return
            return
        self.stack.pop()


def load_subjects():
    if not SUBJECTS_FILE.exists():
        return []
    data = json.loads(SUBJECTS_FILE.read_text(encoding="utf-8"))
    return data.get("subjects", [])


def block_body(document, start, end):
    match = re.search(re.escape(start) + r"(.*?)" + re.escape(end), document, re.S)
    return match.group(1) if match else None


def analyze(path):
    document = path.read_text(encoding="utf-8")
    checker = Checker()
    checker.feed(document)

    duplicates = {key: len(value) for key, value in checker.ids.items() if len(value) > 1}
    problems = list(checker.errors)
    if checker.stack:
        problems.append(f"незакрытые теги: {[(tag, pos) for tag, pos in checker.stack]}")
    if duplicates:
        problems.append(f"повторяются id: {duplicates}")

    return document, checker, problems, duplicates


def page_sections(checker):
    return [sid for sid in checker.sections if sid and sid != "hero"]


def check_subject_nav(document, subjects, page, problems):
    body = block_body(document, NAV_START, NAV_END)
    if body is None:
        problems.append("нет меню предметов (subject-nav)")
        return

    hrefs = re.findall(r'href="([^"]+)"', body)
    expected = ["index.html"] + [subject["page"] for subject in subjects]

    for target in expected:
        if target not in hrefs:
            problems.append(f"в меню предметов нет ссылки на {target}")
    for href in hrefs:
        if href not in expected:
            problems.append(f"в меню предметов лишняя ссылка {href}")

    current = re.search(
        r'<a[^>]*href="' + re.escape(page) + r'"[^>]*aria-current="page"',
        body,
    )
    if not current:
        problems.append(f"в меню предметов не отмечена текущая страница {page}")


def check_hub_cards(document, subjects, problems):
    body = block_body(document, CARD_START, CARD_END)
    if body is None:
        problems.append("нет карточек предметов (hub-cards)")
        return

    hrefs = re.findall(r'<a class="hero-card"[^>]*href="([^"]+)"', body)
    for subject in subjects:
        if subject["page"] not in hrefs:
            problems.append(f"на главной нет карточки предмета {subject['page']}")
    for href in hrefs:
        if not (ROOT / href).exists():
            problems.append(f"карточка ведёт на несуществующий файл {href}")


def check_subject_page(document, checker, subject, problems):
    sections = page_sections(checker)

    nav_body = re.search(r'<nav class="nav"[^>]*>(.*?)</nav>', document, re.S)
    nav_targets = re.findall(r'href="#([^"]+)"', nav_body.group(1)) if nav_body else []

    cards_body = re.search(
        r'<div class="hero-cards">(.*?)</div>\s*</div>\s*</section>',
        document,
        re.S,
    )
    cards_inner = cards_body.group(1) if cards_body else ""
    card_targets = re.findall(r'<a class="hero-card"[^>]*href="#([^"]+)"', cards_inner)

    if sections:
        problems += [f"нет ссылки в меню на #{sid}" for sid in sections if sid not in nav_targets]
        problems += [f"нет карточки на #{sid}" for sid in sections if sid not in card_targets]
        problems += [f"ссылка меню на несуществующий #{t}" for t in nav_targets if t not in sections]
        problems += [f"карточка ведёт на несуществующий #{t}" for t in card_targets if t not in sections]

        label = subject.get("kicker", "Задание") if subject else "Задание"
        kickers = re.findall(
            r'<p class="section-kicker">' + re.escape(label) + r' (\d+)</p>',
            document,
        )
        expected = [f"{index:02d}" for index in range(1, len(sections) + 1)]
        if kickers != expected:
            problems.append(f"нумерация «{label}»: {kickers}, ожидалось {expected}")

        numbers = re.findall(r'<span class="num">(\d+)</span>', cards_inner)
        if numbers != expected:
            problems.append(f"номера карточек: {numbers}, ожидалось {expected}")
    elif "empty-section" not in document:
        problems.append("нет разделов и нет заглушки empty-section")

    return sections, nav_targets, card_targets


def print_vocab(document):
    for match in re.finditer(
        r'<section id="([\w-]+)"([^>]*)>(.*?)</section>', document, re.S
    ):
        sid, attrs, body = match.group(1), match.group(2), match.group(3)
        if "data-vocab" in attrs:
            items = body.count('class="vocab-item"')
            chip = re.search(r'vocab-count">([^<]+)<', body)
            print(
                f"  #{sid}: слов {items}"
                + (f", счётчик «{chip.group(1)}»" if chip else "")
            )


def main():
    parser = argparse.ArgumentParser(description="Проверить страницы сайта")
    parser.add_argument("file", nargs="?", help="проверить только этот файл")
    parser.add_argument("--all", action="store_true", help="хаб и все предметы (по умолчанию)")
    parser.add_argument("--quiet", action="store_true", help="только ошибки")
    args = parser.parse_args()

    subjects = load_subjects()
    if args.file:
        pages = [Path(args.file)]
    else:
        pages = [ROOT / "index.html"] + [ROOT / subject["page"] for subject in subjects]

    problems = []
    for path in pages:
        if not path.exists():
            problems.append(f"нет файла {path}")
            continue

        document, checker, page_problems, duplicates = analyze(path)
        is_hub = path.name == "index.html"

        if is_hub:
            check_subject_nav(document, subjects, path.name, page_problems)
            check_hub_cards(document, subjects, page_problems)
        else:
            subject = next(
                (item for item in subjects if item.get("page") == path.name),
                None,
            )
            check_subject_nav(document, subjects, path.name, page_problems)
            sections, nav_targets, card_targets = check_subject_page(
                document, checker, subject, page_problems
            )

        problems += page_problems

        if args.quiet:
            continue

        print(f"Файл: {path}")
        if is_hub:
            cards = block_body(document, CARD_START, CARD_END) or ""
            count = len(re.findall(r'<a class="hero-card"', cards))
            print(f"Хаб · предметов: {len(subjects)} · карточек: {count}")
        else:
            print(f"Предмет: {subject['title'] if subject else '—'}")
            print(f"Разделы ({len(sections)}): {sections}")
            print(f"Ссылок в меню: {len(nav_targets)} · карточек: {len(card_targets)}")
            print_vocab(document)
        print(f"id: {'уникальны' if not duplicates else duplicates}")
        print()

    if not args.quiet:
        print("—" * 40)

    if problems:
        print(f"ОШИБКИ ({len(problems)}):")
        for problem in problems:
            print("  •", problem)
        return 1

    print("Всё в порядке: теги, id, меню, карточки и нумерация согласованы.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
