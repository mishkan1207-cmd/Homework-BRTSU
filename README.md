# Домашняя работа по английскому языку

## Как открыть сайт

Дважды кликните по файлу `index.html` — сайт откроется в браузере. Все стили и скрипты лежат в этой же папке.

## Публикация на GitHub Pages

1. Загрузите файлы проекта в репозиторий GitHub так, чтобы `index.html` лежал в корне выбранной ветки (например, `main`), а не во вложенной папке `english-homework/`. Не загружайте личные исходники и резервные копии `.bak`.
2. В репозитории откройте **Settings → Pages**, выберите **Deploy from a branch**, нужную ветку и **/(root)**, затем сохраните настройки.
3. После публикации откройте ссылку из **Settings → Pages** и проверьте переходы по предметам и скачивание Word. Python-скрипты запускайте локально перед загрузкой обновлений.

Правила оформления сайта — в [`DESIGN.md`](DESIGN.md).

## Готовая работа в Word

Файл `english-homework.docx` — та же домашняя работа в Word. В нём есть поля для ФИО и группы, которые нужно заполнить перед отправкой преподавателю.

## Что внутри

- **Present Simple** — упражнения 1, 2, 6, 7 и 9 с ответами.
- **Past Simple** — 5 упражнений: Past Simple, вопросы и отрицания с did, глагол to be, перевод и выбор между Present и Past Simple.
- **Continuous** — 7 упражнений: Past Continuous, Present Continuous, Future Continuous и выбор нужного времени.
- **Irregular Verbs** — 34 неправильных глагола, поиск и режим самопроверки (можно скрыть перевод).
- **Bratsk** — перевод текста, словарь из 69 слов и краткий пересказ для зачёта.
- **Russia** — перевод текста, словарь из 70 слов и краткий пересказ для зачёта.
- **The USA** — перевод текста, словарь из 60 слов и краткий пересказ для зачёта.
- **The United Kingdom** — перевод текста, словарь из 60 слов и краткий пересказ для зачёта.

## Если нужно отправить работу

Откройте `english-homework.docx`, впишите ФИО и группу, сохраните файл и отправьте на почту, указанную в задании.

## Как добавить новый документ

В папке `tools/` лежит конвейер: извлечь текст из `.docx`/`.rtf`, описать раздел в JSON, проверить его и вставить в страницу предмета. Подробная пошаговая инструкция для людей и ИИ — [`tools/MODEL_GUIDE.md`](tools/MODEL_GUIDE.md); справочник по инструментам — [`tools/README.md`](tools/README.md).

Коротко:

```powershell
python tools/extract_doc.py "документ.docx" -o tools/content/new.md
# заполнить tools/content/new.json по образцу из tools/templates/
python tools/validate_content.py tools/content/new.json
python tools/add_section.py tools/content/new.json --page english.html --check
python tools/add_section.py tools/content/new.json --page english.html
python tools/check_html.py
python tools/build_docx.py
```

