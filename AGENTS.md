# Инструкция для ИИ-модели: сайт домашней работы по английскому

Этот файл содержит правила работы с проектом. Актуальная пошаговая инструкция
для моделей — `tools/MODEL_GUIDE.md`: после появления отдельных страниц предметов
часть старых примеров ниже относится только к английскому. Главная страница —
`index.html`, английские задания находятся в `english.html`. Перед изменениями
интерфейса прочитайте `DESIGN.md`. При добавлении обычной работы меняйте JSON,
а не оформление — генератор использует существующие компоненты.

---

## 1. Что это за проект

Статический сайт с решённой домашней работой по английскому языку и его Word-версия.
Никакой сборки, фреймворков и бэкенда: чистые `index.html` + `styles.css` + `script.js`.
Сайт открывается двойным кликом по `index.html` (протокол `file://`).

* Рабочая папка: `C:\Users\mishkan\Documents\Проект по умолчанию\english-homework`
* ОС: Windows, команды выполняются в PowerShell.
* Python 3.10+ (в проекте проверено на 3.15), для Word нужен `python-docx`.
* Git в системе **не установлен** — не использовать `git`, `gh`, GitHub Desktop.
* Общение с пользователем — по-русски.

---

## 2. Карта файлов

| Путь | Что это |
| --- | --- |
| `index.html` | Сам сайт. Все разделы, меню, карточки, футер. |
| `styles.css` | Стили. Не переписывать без необходимости. |
| `script.js` | Поиск по словарю (все блоки `[data-vocab]`) и режим самопроверки глаголов. |
| `english-homework.docx` | Word-версия, собирается скриптом. |
| `README.md` | Краткое описание для человека. |
| `tools/extract_doc.py` | `.docx`/`.rtf` → Markdown. |
| `tools/add_section.py` | JSON → готовый раздел на страницу предмета. |
| `tools/validate_content.py` | Проверка JSON-описаний разделов перед применением. |
| `tools/MODEL_GUIDE.md` | Пошаговая методичка для людей и ИИ-моделей. |
| `tools/templates/lab-section.json` | Образец лабораторной работы. |
| `tools/build_docx.py` | Пересборка Word из `tools/homework_data.py`. |
| `tools/homework_data.py` | Все ответы/словари/пересказы для Word. |
| `tools/check_html.py` | Проверка HTML: теги, id, меню, карточки, нумерация. |
| `tools/templates/text-section.json` | Образец раздела-текста. |
| `tools/templates/exercises-section.json` | Образец раздела-упражнений. |
| `tools/content/` | Сюда кладутся JSON и извлечённый текст новых разделов. |
| `tools/README.md` | Подробная инструкция по инструментам (для человека). |

---

## 3. Железные правила

1. **Сайт остаётся статическим.** Не добавлять сборку, Node, npm, бандлеры.
2. **Не редактировать вручную** меню, карточки, подписи «Задание NN» и футер —
   это делает `add_section.py`. Ручная правка допустима только точечно.
3. **Не запускать `add_section.py` с шаблонами из `tools/templates/` на реальном
   `index.html`** — это добавит демо-разделы. Для проверки использовать `--dry-run`
   или `--index` с копией файла.
4. **`id` раздела** — латиница, нижний регистр, дефисы (`london`, `future-simple`),
   уникален на странице.
5. **Ответы должны быть решены** (это домашка): полные предложения, а не пропуски.
6. **Кодировка — UTF-8.** Файлы писать в UTF-8 без BOM.
7. **Не удалять** существующие разделы и классы без явной просьбы пользователя.
8. После правок сайта **пересобирать Word**: `python tools/build_docx.py`.
9. Любые пути с пробелами/кириллицей — в кавычках.
10. Перед финалом — `python tools/check_html.py` (должен вернуть exit code 0).

---

## 4. Как устроен `index.html`

Внутри `<main id="top">`:

```html
<section class="hero"> … карточки разделов … </section>

<section id="present-simple" class="section">
  <div class="container">
    <div class="section-head">
      <div>
        <p class="section-kicker">Задание 01</p>
        <h2>Present Simple</h2>
      </div>
      <p class="section-desc">Короткое описание.</p>
    </div>
    … содержимое раздела …
  </div>
</section>
```

* Раздел-текст помечается `data-vocab`, если у него есть словарь.
* Верхнее меню: `<nav class="nav">` со ссылками `<a href="#id">Короткая подпись</a>`.
* Карточки на главной: `<a class="hero-card" href="#id">` с `<span class="num">01</span>`.
* Футер: `<p class="footer-note">` со списком названий разделов.
* Внутри раздела используются готовые компоненты:
  * `article.exercise` → `div.exercise-head` (`h3`, `p`, `span.chip`) + `ol.answer-list` / `ol.pair-list` + `p.hint`;
  * `div.text-card` → `div.text-pair` → `div.text-col.en` / `div.text-col.ru` + `span.lang`;
  * `div.subhead` (`h3`, `p`, `span.chip`) + `div.toolbar` + `ul.vocab-grid` → `li.vocab-item` (`span.vocab-en`, `span.vocab-ru`);
  * `details.retelling` → `summary` + `ol.answer-list` + `p.hint`.

Готовые HTML-скелеты этих компонентов уже зашиты в `tools/add_section.py` —
проще генерировать разметку им, чем писать руками.

---

## 5. Добавление нового документа: полный цикл

### Шаг 1. Извлечь текст

```powershell
cd "C:\Users\mishkan\Documents\Проект по умолчанию\english-homework"
python tools\extract_doc.py "C:\Downloads\Новый текст.docx" -o tools\content\new-text.md
```

Поддерживаются `.docx` и `.rtf`. Жирный текст → `**...**`, таблицы → Markdown.
Извлечённый файл нужен только для чтения/копирования, на сайт он не попадает.

### Шаг 2. Описать раздел в JSON

Скопировать подходящий образец и заполнить:

```powershell
Copy-Item tools\templates\text-section.json tools\content\new-text.json
# или
Copy-Item tools\templates\exercises-section.json tools\content\new-topic.json
```

Открыть JSON и заменить содержимое. Ниже — минимальные примеры.

**Текст с переводом:**

```json
{
  "id": "london",
  "title": "Лондон",
  "nav": "London",
  "type": "text",
  "description": "Текст о Лондоне с переводом и словарём.",
  "before": "irregular",
  "task_note": "**Задание.** Переведите текст. Незнакомые слова выпишите в словарь.",
  "pairs": [
    { "en": "London is the capital of Great Britain.", "ru": "Лондон — столица Великобритании." },
    { "heading": { "en": "Sights", "ru": "Достопримечательности" } },
    { "en": "There are many **parks** in London.", "ru": "В Лондоне много **парков**." }
  ],
  "vocab": [
    ["capital", "столица"],
    ["park", "парк"]
  ],
  "retelling": {
    "badge": "Бонус для зачёта",
    "title": "Краткий пересказ текста (2 предложения)",
    "intro": "Подойдёт для устного ответа.",
    "sentences": [
      "London is the capital of Great Britain.",
      "It has many parks and sights."
    ]
  }
}
```

**Упражнения:**

```json
{
  "id": "future-simple",
  "title": "Future Simple",
  "nav": "Future",
  "type": "exercises",
  "description": "Упражнения с ответами.",
  "before": "irregular",
  "card": { "description": "Упражнения с ответами.", "meta": "2 упражнения" },
  "groups": [
    {
      "heading": "Раскройте скобки",
      "note": "Необязательное пояснение к группе.",
      "chip": "2 упражнения",
      "exercises": [
        {
          "number": 1,
          "instruction": "Поставьте глагол в Future Simple.",
          "chip": "3 предложения",
          "items": [
            "I **will go** there.",
            "She **will not go** there.",
            "**Will** they **go** there?"
          ],
          "hint": "Подсказка с **выделением**."
        },
        {
          "number": 2,
          "instruction": "Переведите предложения на английский язык.",
          "chip": "2 предложения",
          "pairs": [
            { "ru": "Я пойду туда.", "en": "I **will go** there." },
            { "ru": "Она не пойдёт туда.", "en": "She **will not go** there." }
          ]
        }
      ]
    }
  ]
}
```

### Поля JSON

| Поле | Обязательно | Назначение |
| --- | --- | --- |
| `id` | да | якорь `#id`, уникальный |
| `title` | да | `<h2>` и заголовок карточки |
| `type` | да | `"text"` или `"exercises"` |
| `nav` | нет | короткая подпись в меню (по умолчанию = `title`) |
| `description` | нет | описание в шапке раздела |
| `before` | нет | `id` раздела, **перед** которым вставить; без него — в конец |
| `card` | нет | `{ "description", "meta" }` для карточки на главной |
| `task_note` | нет | плашка-задание в тексте (только `text`) |
| `pairs` | нет | абзацы перевода (только `text`) |
| `vocab` | нет | `[[en, ru], ...]`, включает поиск и счётчик |
| `retelling` | нет | `{ badge, title, intro, sentences[] }` |
| `groups` | да* | группы упражнений (только `exercises`) |

\* для `type: "exercises"`.

В любом тексте `**слово**` превращается в `<strong>слово</strong>`.

### Шаг 3. Вставить раздел

```powershell
python tools\validate_content.py tools\content\new-text.json
python tools\add_section.py tools\content\new-text.json --page english.html --check
python tools\add_section.py tools\content\new-text.json --page english.html
```

Скрипт сам:

* вставит HTML секции в нужное место (`before` или в конец `<main>`);
* добавит ссылку в меню и карточку на главной;
* пересчитает номера карточек `01…NN`;
* пересчитает подписи `Задание 01…NN`;
* обновит строку разделов в футере.

Если раздел с таким `id` уже существует — он **заменяется целиком** (удобно для правок).

Полезные флаги:

```powershell
python tools\add_section.py tools\content\new-text.json --dry-run   # показать HTML, не менять файл
Copy-Item index.html "$env:TEMP\copy.html"
python tools\add_section.py tools\content\new-text.json --index "$env:TEMP\copy.html"  # проверка на копии
```

### Шаг 4. Проверить

```powershell
python tools\check_html.py
```

Должно быть: `Всё в порядке…` и exit code 0. Затем открыть сайт и посмотреть глазами:

```powershell
Start-Process "C:\Users\mishkan\Documents\Проект по умолчанию\english-homework\index.html"
```

### Шаг 5. Пересобрать Word

```powershell
python tools\build_docx.py
```

Файл `english-homework.docx` перезапишется в корне проекта.

---

## 6. Что `add_section.py` НЕ обновляет

Эти места при необходимости правятся вручную:

* `<title>` и `<meta name="description">` в `<head>`;
* вводный текст `p.lead` в hero-блоке (там перечислены темы);
* подписи и порядок уже существующих карточек, если вы меняли их смысл —
  текст карточки берётся из JSON только для нового/обновляемого раздела.

Обычно достаточно обновить `title`/`description`, если добавился новый крупный раздел.

---

## 7. Word-версия (`tools/build_docx.py`)

* Скрипт импортирует данные из `tools/homework_data.py` и собирает `.docx`:
  титульную часть, поля ФИО/группы, разделы, таблицы глаголов и словарей.
* **Новые разделы подхватываются автоматически.** Все JSON из `tools/content/*.json`
  (`type: "text"` и `type: "exercises"`) добавляются в конец Word в порядке их
  появления на сайте — дублировать данные в `homework_data.py` не нужно.
  Порядок и номера разделов берутся из `index.html`, поэтому сначала выполняйте
  `add_section.py`, потом `build_docx.py`.
* Шесть базовых разделов (Present, Past, Continuous, Verbs, Bratsk, Russia)
  по-прежнему описаны в `tools/homework_data.py`; их номера тоже берутся из
  `index.html`, так что нумерация всегда совпадает с сайтом.
* JSON c `id`, совпадающим с базовым разделом, в Word не попадает (защита от дублей).
* Путь вывода зашит как `Path(__file__).parent.parent / "english-homework.docx"`,
  поэтому запускать можно из любой папки.
* Требуется `python-docx`:
  ```powershell
  pip install python-docx
  ```

Проверка результата:

```powershell
python -c "from docx import Document; d=Document('english-homework.docx'); print(len(d.paragraphs), len(d.tables))"
```

---

## 8. Проверка и превью

### Быстрая проверка HTML

```powershell
python tools\check_html.py
python tools\check_html.py --quiet    # только ошибки, удобно для автоматизации
```

Проверяет: парность тегов, уникальность `id`, наличие меню/карточки для каждого
раздела, отсутствие ссылок в никуда, последовательность `Задание NN` и номеров карточек.

### Локальный сервер (для скриншотов)

```powershell
cd "C:\Users\mishkan\Documents\Проект по умолчанию\english-homework"
python -m http.server 8899 --bind 127.0.0.1
```

Затем `http://127.0.0.1:8899/index.html`. Остановить — `Ctrl+C` в этом окне.

### Скриншот через headless Chrome

```powershell
$c = "C:\Program Files\Google\Chrome\Application\chrome.exe"
& $c --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=2500 `
  --user-data-dir="$env:TEMP\chrome-check-1" `
  --window-size=1440,1200 `
  --screenshot="$env:TEMP\site.png" `
  "http://127.0.0.1:8899/index.html"
```

* Каждому запуску — **свой** `--user-data-dir` (иначе Chrome конфликтует).
* `--virtual-time-budget` обязателен, иначе анимации появления не успевают.
* Минимальная ширина viewport в headless ≈ 500 px.

Для проверки отдельного раздела можно временно скрыть остальные:

```html
<style>
  .site-header,.hero,.site-footer{display:none!important}
  main>section{display:none!important}
  #new-id{display:block!important}
</style>
```

(Селектор по `id` выигрывает у `main>section`, поэтому нужный раздел покажется.)

---

## 9. Подводные камни (проверено на практике)

1. **PowerShell не поддерживает heredoc** `python - <<'PY'`. Использовать
   `python -c "..."` с экранированием или создавать временный `.py` файл.
2. **Консоль PowerShell показывает кириллицу как «кракозябры»** — это только вывод.
   Файлы в UTF-8; читать через `Get-Content -Encoding utf8` или инструментом чтения.
3. **Не путать шаблоны с реальным контентом.** `add_section.py` с
   `tools/templates/*.json` на боевом `index.html` добавит «Новый текст»/«Новая тема».
4. **`id` должен быть уникальным.** Дубликат сломает навигацию и проверку.
5. **Не хардкодить номера.** Карточки и «Задание NN» пересчитываются автоматически
   по порядку секций в `<main>`.
6. **Счётчик словаря** (`N слов`) и плюрализация — автоматические, руками не писать.
7. **Словарь ищется во всех `[data-vocab]`** — новый раздел со словарём просто
   получает атрибут `data-vocab`, `script.js` сам его подхватит.
8. **RTF-парсер** уже исправлен от артефактов `l`/`c1` (`\ul`, `\uc1`). Если
   появится новый мусор — смотреть ветку `\u`/`\uc` в `extract_doc.py`.
9. **Пути с кириллицей и пробелами** — всегда в кавычках.
10. **`add_section.py` заменяет раздел целиком** при совпадении `id`: любые ручные
    правки внутри такого раздела пропадут. Правьте JSON, а не HTML.

---

## 10. Стиль и содержание

* Язык сайта — русский, ответы — английские.
* Формулировки заданий короткие, как в исходных документах.
* В ответах — полные предложения с выделением грамматики через `**...**`.
* Словарь — пары «английское слово/фраза → перевод».
* Пересказ — 10–12 предложений, если в задании просят «краткий пересказ для зачёта».
* Не менять палитру/шрифты/структуру без просьбы: стиль уже согласован.

---

## 11. Готовый промпт для вставки другой модели

> Ты работаешь с проектом в `C:\Users\mishkan\Documents\Проект по умолчанию\english-homework`.
> Это статический сайт (HTML/CSS/JS, без сборки) с решённой домашней работой по
> английскому и Word-версией. Сначала прочитай `AGENTS.md` и `tools/README.md`.
> Задача: добавить новый документ на сайт. Действуй так:
> 1) `python tools\extract_doc.py "<путь к docx/rtf>" -o tools\content\<имя>.md`;
> 2) создай `tools\content\<имя>.json` по образцу из `tools\templates\`;
> 3) `python tools\add_section.py tools\content\<имя>.json`;
> 4) `python tools\check_html.py` — должно быть без ошибок;
> 5) `python tools\build_docx.py`;
> 6) открой `index.html` и проверь раздел.
> Не редактируй вручную меню, карточки и «Задание NN» — это делает скрипт.
> Не запускай шаблоны из `tools\templates\` на боевом `index.html`.
> Отвечай пользователю по-русски, кратко.

---

## 12. Чек-лист перед завершением

- [ ] JSON валиден, `id` уникален, `type` верный.
- [ ] `python tools\check_html.py` → exit code 0.
- [ ] Раздел виден в меню и на главной, ссылка работает.
- [ ] Счётчик словаря совпадает с числом пар.
- [ ] `Задание NN` и номера карточек идут по порядку.
- [ ] `python tools\build_docx.py` выполнен без ошибок.
- [ ] Сайт открывается, ошибок в консоли браузера нет.
- [ ] Пользователю отправлен короткий отчёт по-русски.
