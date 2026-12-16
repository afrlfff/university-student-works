# Добавляет и обновляет подписи к изображениям в Markdown-файле.
# Поддерживает сквозную нумерацию и нумерацию с заданным префиксом.
# Названия рисунков берутся из альтернативного текста изображений.

import argparse
import re
from pathlib import Path


CODE_PATTERN = re.compile(
    r"^([ \t]*)(`{3,}|~{3,})[^\n]*\n"
    r".*?"
    r"^\1\2[ \t]*$",
    re.MULTILINE | re.DOTALL,
)

IMAGE_PATTERN = re.compile(
    r"^([ \t]*)!\[([^\]\n]*)\]\([^\n]+\)[ \t]*$",
    re.MULTILINE,
)

CAPTION_PATTERN = re.compile(
    r"\n(?:[ \t]*\n)*"
    r"[ \t]*Рисунок[ \t]+\d+(?:\.\d+)*"
    r"[ \t]*[-–—][ \t]*[^\n]*"
)


def number_figures(text, prefix=None):
    counter = 0
    added = 0
    updated = 0

    def process_text(fragment):
        nonlocal counter, added, updated

        parts = []
        position = 0

        for match in IMAGE_PATTERN.finditer(fragment):
            counter += 1

            number = (
                f"{prefix}.{counter}"
                if prefix is not None
                else str(counter)
            )

            indent = match.group(1)
            name = match.group(2).strip()

            if not name:
                print(f"Предупреждение: рисунок {number} без названия.")

            name = name.rstrip(".")

            caption = (
                f"{indent}Рисунок {number} – {name}."
                if name
                else f"{indent}Рисунок {number} –"
            )

            parts.append(fragment[position:match.end()])

            # Поиск существующей подписи после изображения.
            existing = CAPTION_PATTERN.match(fragment, match.end())

            replacement = f"\n\n{caption}"

            if existing:
                if existing.group(0) != replacement:
                    updated += 1

                position = existing.end()
            else:
                added += 1
                position = match.end()

                # Отделение подписи от следующего абзаца.
                remainder = fragment[position:]

                if remainder and not re.match(r"\n[ \t]*\n", remainder):
                    replacement += "\n"

            parts.append(replacement)

        parts.append(fragment[position:])

        return "".join(parts)

    # Обработка текста за пределами блоков кода.
    parts = []
    position = 0

    for match in CODE_PATTERN.finditer(text):
        parts.append(
            process_text(text[position:match.start()])
        )

        parts.append(match.group(0))
        position = match.end()

    parts.append(process_text(text[position:]))

    return "".join(parts), counter, added, updated


def main():
    parser = argparse.ArgumentParser(
        description="Нумерация рисунков в Markdown-файле."
    )

    parser.add_argument(
        "file",
        type=Path,
        help="Путь к Markdown-файлу.",
    )

    parser.add_argument(
        "--prefix",
        type=int,
        default=None,
        help="Префикс номера рисунка.",
    )

    args = parser.parse_args()

    if args.prefix is not None and args.prefix < 1:
        parser.error("Префикс должен быть положительным числом.")

    text = args.file.read_text(encoding="utf-8")

    updated_text, count, added, updated = number_figures(
        text,
        args.prefix,
    )

    if updated_text != text:
        args.file.write_text(
            updated_text,
            encoding="utf-8",
        )

    print(f"Файл: {args.file}")
    print(f"Обработано рисунков: {count}")
    print(f"Добавлено подписей: {added}")
    print(f"Обновлено подписей: {updated}")
    print(f"Подписей без изменений: {count - added - updated}")
    print("Готово.")


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        raise SystemExit(f"Ошибка: {error}")