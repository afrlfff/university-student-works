# Добавляет и обновляет подписи к таблицам в Markdown-файле.
# Поддерживает сквозную нумерацию и нумерацию с заданным префиксом.
# Существующие названия таблиц сохраняются без изменений.

import argparse
import re
from pathlib import Path


CODE_PATTERN = re.compile(
    r"^([ \t]*)(`{3,}|~{3,})[^\n]*\n"
    r".*?"
    r"^\1\2[ \t]*$",
    re.MULTILINE | re.DOTALL,
)

SEPARATOR_PATTERN = re.compile(
    r":?-{3,}:?"
)

CAPTION_PATTERN = re.compile(
    r"^([ \t]*)Таблица[ \t]+\d+(?:\.\d+)*"
    r"[ \t]*[-–—][ \t]*(.*)$"
)


def split_table_row(line):
    line = line.strip()

    if line.startswith("|"):
        line = line[1:]

    if line.endswith("|") and not line.endswith(r"\|"):
        line = line[:-1]

    return re.split(r"(?<!\\)\|", line)


def is_table_start(lines, index):
    if index + 1 >= len(lines):
        return False

    header = lines[index]
    separator = lines[index + 1]

    if "|" not in header or "|" not in separator:
        return False

    header_cells = split_table_row(header)
    separator_cells = split_table_row(separator)

    return (
        len(header_cells) == len(separator_cells)
        and all(
            SEPARATOR_PATTERN.fullmatch(cell.strip())
            for cell in separator_cells
        )
    )


def number_tables(text, prefix=None):
    counter = 0
    added = 0
    updated = 0

    def process_text(fragment):
        nonlocal counter, added, updated

        lines = fragment.splitlines(keepends=True)
        result = []
        index = 0

        while index < len(lines):
            if not is_table_start(lines, index):
                result.append(lines[index])
                index += 1
                continue

            counter += 1

            number = (
                f"{prefix}.{counter}"
                if prefix is not None
                else str(counter)
            )

            # Поиск существующей подписи перед таблицей.
            caption_index = len(result) - 1

            while caption_index >= 0 and not result[caption_index].strip():
                caption_index -= 1

            existing = (
                CAPTION_PATTERN.fullmatch(
                    result[caption_index].rstrip("\r\n")
                )
                if caption_index >= 0
                else None
            )

            if existing:
                indent = existing.group(1)
                name = existing.group(2)

                caption = f"{indent}Таблица {number} –"

                if name:
                    caption += f" {name}"

                replacement = [caption + "\n", "\n"]

                if result[caption_index:] != replacement:
                    updated += 1

                result[caption_index:] = replacement

            else:
                added += 1

                if result and result[-1].strip():
                    result.append("\n")

                result.append(f"Таблица {number} –\n")
                result.append("\n")

            # Сохранение таблицы без изменений.
            result.extend(lines[index:index + 2])
            index += 2

            while (
                index < len(lines)
                and lines[index].strip()
                and "|" in lines[index]
                and not is_table_start(lines, index)
            ):
                result.append(lines[index])
                index += 1

        return "".join(result)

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
        description="Нумерация таблиц в Markdown-файле."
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
        help="Префикс номера таблицы.",
    )

    args = parser.parse_args()

    if args.prefix is not None and args.prefix < 1:
        parser.error("Префикс должен быть положительным числом.")

    text = args.file.read_text(encoding="utf-8")

    updated_text, count, added, updated = number_tables(
        text,
        args.prefix,
    )

    if updated_text != text:
        args.file.write_text(
            updated_text,
            encoding="utf-8",
        )

    print(f"Файл: {args.file}")
    print(f"Обработано таблиц: {count}")
    print(f"Добавлено подписей: {added}")
    print(f"Обновлено подписей: {updated}")
    print(f"Подписей без изменений: {count - added - updated}")
    print("Готово.")


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        raise SystemExit(f"Ошибка: {error}")