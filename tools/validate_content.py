#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверяет JSON-описания учебных разделов до изменения сайта."""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = Path(__file__).resolve().parent / "content"
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def require_text(value, path, errors):
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path}: ожидается непустая строка")


def validate(spec):
    errors = []
    if not isinstance(spec, dict):
        return ["корень JSON должен быть объектом"]

    sid = spec.get("id")
    if not isinstance(sid, str) or not SLUG.fullmatch(sid):
        errors.append("id: используйте латиницу в нижнем регистре, цифры и дефисы (например, new-topic)")
    require_text(spec.get("title"), "title", errors)
    kind = spec.get("type")
    if kind not in ("text", "exercises", "lab"):
        errors.append('type: допустимы "text", "exercises" или "lab"')
        return errors

    if kind == "text":
        pairs = spec.get("pairs")
        if not isinstance(pairs, list) or not pairs:
            errors.append("pairs: добавьте хотя бы один абзац с переводом")
        else:
            for i, pair in enumerate(pairs):
                path = f"pairs[{i}]"
                if not isinstance(pair, dict):
                    errors.append(f"{path}: ожидается объект")
                elif "heading" in pair:
                    heading = pair["heading"]
                    if not isinstance(heading, dict):
                        errors.append(f"{path}.heading: ожидается объект en/ru")
                    else:
                        require_text(heading.get("en"), f"{path}.heading.en", errors)
                        require_text(heading.get("ru"), f"{path}.heading.ru", errors)
                else:
                    require_text(pair.get("en"), f"{path}.en", errors)
                    require_text(pair.get("ru"), f"{path}.ru", errors)
        vocab = spec.get("vocab", [])
        if not isinstance(vocab, list):
            errors.append("vocab: ожидается список пар [слово, перевод]")
        else:
            for i, entry in enumerate(vocab):
                if not isinstance(entry, list) or len(entry) != 2 or not all(isinstance(x, str) and x.strip() for x in entry):
                    errors.append(f"vocab[{i}]: ожидается пара непустых строк [слово, перевод]")
        retelling = spec.get("retelling")
        if retelling is not None:
            if not isinstance(retelling, dict) or not isinstance(retelling.get("sentences"), list) or not retelling["sentences"]:
                errors.append("retelling.sentences: добавьте непустой список предложений")
            else:
                for i, sentence in enumerate(retelling["sentences"]):
                    require_text(sentence, f"retelling.sentences[{i}]", errors)

    elif kind == "exercises":
        groups = spec.get("groups")
        if not isinstance(groups, list) or not groups:
            errors.append("groups: добавьте хотя бы одну группу упражнений")
        else:
            for gi, group in enumerate(groups):
                path = f"groups[{gi}]"
                if not isinstance(group, dict):
                    errors.append(f"{path}: ожидается объект")
                    continue
                exercises = group.get("exercises")
                if not isinstance(exercises, list) or not exercises:
                    errors.append(f"{path}.exercises: добавьте хотя бы одно упражнение")
                    continue
                for ei, exercise in enumerate(exercises):
                    ep = f"{path}.exercises[{ei}]"
                    if not isinstance(exercise, dict):
                        errors.append(f"{ep}: ожидается объект")
                        continue
                    require_text(exercise.get("instruction"), f"{ep}.instruction", errors)
                    has_items = isinstance(exercise.get("items"), list) and bool(exercise["items"])
                    has_pairs = isinstance(exercise.get("pairs"), list) and bool(exercise["pairs"])
                    if has_items == has_pairs:
                        errors.append(f"{ep}: укажите ровно один непустой список items или pairs")
                    for ii, item in enumerate(exercise.get("items") if isinstance(exercise.get("items"), list) else []):
                        require_text(item, f"{ep}.items[{ii}]", errors)
                    for pi, pair in enumerate(exercise.get("pairs") if isinstance(exercise.get("pairs"), list) else []):
                        if not isinstance(pair, dict):
                            errors.append(f"{ep}.pairs[{pi}]: ожидается объект")
                        else:
                            require_text(pair.get("ru"), f"{ep}.pairs[{pi}].ru", errors)
                            require_text(pair.get("en"), f"{ep}.pairs[{pi}].en", errors)

    else:
        for field in ("goal", "conclusion"):
            if field in spec:
                require_text(spec[field], field, errors)
        if not any(spec.get(field) for field in ("goal", "equipment", "steps", "results", "conclusion")):
            errors.append("lab: добавьте цель, оборудование, ход работы, результаты или вывод")
        for field in ("equipment", "steps"):
            values = spec.get(field, [])
            if not isinstance(values, list):
                errors.append(f"{field}: ожидается список строк")
            else:
                for i, value in enumerate(values):
                    require_text(value, f"{field}[{i}]", errors)

    if "before" in spec:
        require_text(spec["before"], "before", errors)
    return errors


def main():
    parser = argparse.ArgumentParser(description="Проверить JSON с домашней работой")
    parser.add_argument("files", nargs="*", help="JSON-файлы; без аргументов проверяется tools/content/*.json")
    args = parser.parse_args()
    paths = [Path(p) for p in args.files] if args.files else sorted(CONTENT_DIR.glob("*.json"))
    if not paths:
        print("Не найдено JSON-файлов для проверки.")
        return 1
    failed = False
    seen = {}
    for path in paths:
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
            errors = validate(spec)
        except (OSError, json.JSONDecodeError) as error:
            errors = [str(error)]
            spec = {}
        sid = spec.get("id") if isinstance(spec, dict) else None
        if sid:
            if sid in seen:
                errors.append(f"id повторяется также в {seen[sid]}")
            else:
                seen[sid] = path
        if errors:
            failed = True
            print(f"ОШИБКА {path}:")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"OK {path}: #{sid} ({spec['type']})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
