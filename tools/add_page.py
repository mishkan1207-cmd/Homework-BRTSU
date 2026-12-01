#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Создаёт страницу нового предмета и регистрирует её в tools/subjects.json.

Пример:
    python tools/add_page.py --id physics --title "Физика" --mark "Ф" \
        --description "Задачи по механике и электричеству." --katex

После создания страницы скрипт сам обновляет меню предметов на всех страницах
и карточки на главной.
"""

import argparse
import sys
from pathlib import Path

from subjects import ROOT, load_subjects, save_subjects, sync_all

FAVICON = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' "
    "viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' "
    "fill='%231f2933'/%3E%3Ctext x='32' y='43' font-family='Georgia,serif' "
    "font-size='27' fill='%23fffdf8' text-anchor='middle'%3E"
    "%D0%94%D0%97%3C/text%3E%3C/svg%3E"
)

KATEX = """  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css" crossorigin="anonymous">
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js" crossorigin="anonymous"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js" crossorigin="anonymous"></script>
"""

TEMPLATE = """<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{browser_title}</title>
  <meta name="description" content="{description}">
  <link rel="icon" href="{favicon}">
  <link rel="stylesheet" href="styles.css?v=20261201-2">
{katex}</head>
<body data-subject="{subject_id}">
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="index.html" aria-label="На главную — все предметы">
        <span class="brand-mark">ДЗ</span>
        <span class="brand-text">Домашние<span>работы</span></span>
      </a>
      <nav class="nav" aria-label="Разделы страницы"></nav>
    </div>
    <div class="container header-subnav">
      <!-- subject-nav:start -->
      <!-- subject-nav:end -->
    </div>
  </header>

  <main id="top">
    <section class="hero">
      <div class="container">
        <p class="eyebrow">{eyebrow}</p>
        <h1>{h1}</h1>
        <p class="lead">{lead}</p>
        <div class="hero-cards"></div>
      </div>
    </section>

    <!-- empty-section:start -->
    <section class="section empty-section">
      <div class="container">
        <p class="empty-state big">{empty_text}</p>
      </div>
    </section>
    <!-- empty-section:end -->
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-left">
        <span class="brand-mark small">{mark}</span>
        <p>{title} — домашняя работа</p>
      </div>
      <p class="footer-note">{nav} · Скоро</p>
    </div>
  </footer>

  <script src="script.js"></script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Создать страницу предмета")
    parser.add_argument("--id", required=True, help="латиница, без пробелов (physics)")
    parser.add_argument("--title", required=True, help="название предмета")
    parser.add_argument("--nav", help="подпись в меню (по умолчанию = title)")
    parser.add_argument("--mark", help="метка на карточке (EN, М, Х, Ф…)")
    parser.add_argument("--kicker", default="Задача", help="подпись нумерации разделов")
    parser.add_argument("--description", default="", help="описание для карточки и meta")
    parser.add_argument("--lead", help="вводный текст в hero")
    parser.add_argument("--empty", help="текст заглушки на пустой странице")
    parser.add_argument("--katex", action="store_true", help="подключить KaTeX для формул")
    parser.add_argument("--force", action="store_true", help="перезаписать существующую страницу")
    args = parser.parse_args()

    slug = args.id.strip().lower()
    if not slug.replace("-", "").isalnum():
        raise SystemExit("--id должен состоять из латиницы, цифр и дефисов")

    page = f"{slug}.html"
    page_path = ROOT / page
    if page_path.exists() and not args.force:
        raise SystemExit(f"Файл уже существует: {page_path} (используйте --force)")

    title = args.title
    nav = args.nav or title
    mark = args.mark or title[:2].upper()
    description = args.description or f"Домашняя работа по предмету «{title}»."
    lead = args.lead or description
    empty_text = args.empty or (
        f"Заданий по предмету «{title}» пока нет. "
        "Раздел появится, как только будут материалы."
    )

    subjects = load_subjects()
    if not any(subject.get("page") == page for subject in subjects):
        subjects.append({
            "id": slug,
            "title": title,
            "nav": nav,
            "mark": mark,
            "page": page,
            "kicker": args.kicker,
            "description": description,
        })
        save_subjects(subjects)

    page_path.write_text(
        TEMPLATE.format(
            subject_id=slug,
            browser_title=f"{title} — домашняя работа",
            description=description,
            favicon=FAVICON,
            katex=KATEX if args.katex else "",
            eyebrow=f"{title} · Домашняя работа",
            h1=f"{title} — <em>решения и разборы</em>",
            lead=lead,
            empty_text=empty_text,
            mark=mark,
            title=title,
            nav=nav,
        ),
        encoding="utf-8",
    )

    print(f"Создано: {page_path}")
    print(f"Предмет: {title} ({page})")
    sync_all()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
