# Инструменты для сайта

Локальный конвейер, чтобы добавлять новые документы (`.docx` / `.rtf`) на сайт
без ручного написания HTML. Сайт остаётся статическим — скрипты обновляют страницу
предмета и при необходимости пересобирают `english-homework.docx`.

Для пошаговой инструкции для ИИ-моделей и людей см. [`MODEL_GUIDE.md`](MODEL_GUIDE.md).
Перед добавлением новых данных проверяйте JSON командой `python tools/validate_content.py`.
Поддерживаются типы `text`, `exercises` и `lab`; лабораторные пока не экспортируются в Word.

## Быстрый цикл

```powershell
# 1. Достать текст из документа в Markdown (для чтения и копирования)
python tools/extract_doc.py "C:\Downloads\Новый текст.docx" -o tools\content\new-text.md

# 2. Заполнить JSON по образцу (перевод, словарь, пересказ или упражнения)
#    tools\content\new-text.json

# 3. Проверить и вставить раздел на страницу английского
python tools\validate_content.py tools\content\new-text.json
python tools\add_section.py tools\content\new-text.json --page english.html --check
python tools\add_section.py tools\content\new-text.json --page english.html

# 4. Пересобрать Word-версию
python tools\build_docx.py
```

После шага 3 откройте `index.html` в браузере и проверьте раздел.

## extract_doc.py

Извлекает абзацы, жирный текст и таблицы из `.docx`/`.rtf` в Markdown,
чтобы не перепечатывать условия вручную.

```powershell
python tools/extract_doc.py "файл.docx"            # вывод на экран
python tools/extract_doc.py "файл.rtf" -o out.md   # сохранить в файл
```

Жирные фрагменты превращаются в `**текст**`, таблицы — в Markdown-таблицы.

## JSON-описание раздела

Два типа раздела — `text` (текст с переводом) и `exercises` (грамматика).
Готовые образцы лежат в `tools/templates/`:

* `text-section.json` — текст, перевод, словарь, пересказ;
* `exercises-section.json` — группы упражнений с ответами.

Общие поля:

| Поле | Обязательно | Что делает |
| --- | --- | --- |
| `id` | да | якорь раздела (`#id`), уникальный |
| `title` | да | заголовок `<h2>` и карточки |
| `type` | да | `"text"` или `"exercises"` |
| `nav` | нет | короткая подпись в меню (по умолчанию = `title`) |
| `description` | нет | описание в шапке раздела |
| `before` | нет | id раздела, **перед** которым вставить (иначе — в конец) |
| `card` | нет | `{ "description": "...", "meta": "..." }` для карточки на главной |

В тексте и ответах можно использовать `**жирный**` — он станет `<strong>`.

### type: text

```json
{
  "id": "london",
  "title": "Лондон",
  "nav": "London",
  "type": "text",
  "description": "Текст о Лондоне с переводом и словарём.",
  "before": "irregular",
  "task_note": "**Задание.** Переведите текст.",
  "pairs": [
    { "en": "London is the capital of Great Britain.", "ru": "Лондон — столица Великобритании." },
    { "heading": { "en": "Sights", "ru": "Достопримечательности" } }
  ],
  "vocab": [["capital", "столица"], ["sight", "достопримечательность"]],
  "retelling": {
    "badge": "Бонус для зачёта",
    "title": "Краткий пересказ (3 предложения)",
    "intro": "Подойдёт для устного ответа.",
    "sentences": ["London is the capital of Great Britain.", "It stands on the river Thames."]
  }
}
```

* `pairs` — абзацы; `{ "heading": { "en", "ru" } }` даёт заголовок-пару.
* `vocab` — пары `[английское слово, перевод]`; счётчик и поиск подключаются сами.
* `retelling` — необязательный блок «пересказ» с нумерованными предложениями.

### type: exercises

```json
{
  "id": "future-simple",
  "title": "Future Simple",
  "nav": "Future",
  "type": "exercises",
  "description": "Упражнения с ответами.",
  "before": "irregular",
  "groups": [
    {
      "heading": "Раскройте скобки",
      "note": "Пояснение к группе.",
      "chip": "3 упражнения",
      "exercises": [
        {
          "number": 1,
          "instruction": "Поставьте глагол в Future Simple.",
          "chip": "3 предложения",
          "items": ["I **will go** there.", "She **will not go** there."],
          "hint": "Подсказка."
        },
        {
          "number": 2,
          "instruction": "Переведите на английский.",
          "chip": "2 предложения",
          "pairs": [
            { "ru": "Я пойду туда.", "en": "I **will go** there." }
          ]
        }
      ]
    }
  ]
}
```

* `groups` — блоки с необязательным подзаголовком и счётчиком.
* У упражнения либо `items` (список ответов), либо `pairs` (перевод → ответ).
* `number` пересчитывается автоматически по порядку — можно не следить.

## Что обновляется автоматически

`add_section.py` при вставке пересобирает:

* ссылки в верхнем меню (`<nav class="nav">`);
* карточки на главной (`hero-cards`) и их номера `01…NN`;
* подписи `Задание 01…NN` в шапках разделов;
* строку разделов в футере.

Если раздел с таким `id` уже есть — он заменяется целиком (удобно для правок).
Флаг `--dry-run` покажет HTML, не меняя файл; `--index` позволяет проверить на копии.

## check_html.py

Проверяет `index.html` перед публикацией:

```powershell
python tools\check_html.py
python tools\check_html.py --quiet   # только ошибки, код возврата для автоматизации
```

Ищет незакрытые теги, дубли `id`, разделы без пункта меню или карточки, ссылки
в никуда, сбои нумерации «Задание NN» и номеров карточек, считает слова в словарях.
При ошибке возвращает код 1.

## build_docx.py

Собирает `english-homework.docx`:

* базовые разделы — из данных в `tools/homework_data.py` (ответы, словари, пересказы);
* новые разделы — **автоматически** из всех `tools/content/*.json` в порядке их
  появления на сайте: перевод, таблица словаря и пересказ попадают в Word сами.

Запускать после правок сайта, чтобы Word-версия не отставала (сначала
`add_section.py`, потом `build_docx.py`):

```powershell
python tools\build_docx.py
```

Файл сохраняется в корень проекта: `english-homework.docx`.

## Зависимости

* Python 3.10+;
* `python-docx` — только для `build_docx.py`:

```powershell
pip install python-docx
```

`extract_doc.py` и `add_section.py` используют только стандартную библиотеку.
