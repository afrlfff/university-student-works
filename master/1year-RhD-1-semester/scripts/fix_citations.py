# Исправляет формат ссылок на источники в указанном Markdown-файле.
# Сортирует номера, удаляет повторения и объединяет
# последовательные номера в диапазоны.

import argparse
import re
from pathlib import Path


CITATION_PATTERN = re.compile(
    r"(?<!!)\[(\d+(?:\s*[-–—,;]\s*\d+)*)\](?![\[(])"
)


def parse_citation(citation):
    numbers = []

    for part in re.split(r"[,;]", citation):
        part = part.strip()

        if re.search(r"[-–—]", part):
            start, end = map(int, re.split(r"[-–—]", part))

            if start > end:
                raise ValueError(f"Некорректный диапазон: [{part}]")

            numbers.extend(range(start, end + 1))
        else:
            numbers.append(int(part))

    return numbers


def format_citation(numbers):
    numbers = sorted(set(numbers))
    parts = []
    i = 0

    while i < len(numbers):
        j = i

        while j + 1 < len(numbers) and numbers[j + 1] == numbers[j] + 1:
            j += 1

        if j - i >= 2:
            parts.append(f"{numbers[i]}-{numbers[j]}")
        else:
            parts.extend(map(str, numbers[i:j + 1]))

        i = j + 1

    return "[" + ", ".join(parts) + "]"


def fix_citations(text):
    count = 0

    def replace(match):
        nonlocal count

        numbers = parse_citation(match.group(1))
        formatted = format_citation(numbers)

        if formatted != match.group(0):
            count += 1

        return formatted

    return CITATION_PATTERN.sub(replace, text), count


def main():
    parser = argparse.ArgumentParser(
        description="Исправление формата ссылок на источники."
    )
    parser.add_argument(
        "file",
        type=Path,
        help="Путь к Markdown-файлу.",
    )
    args = parser.parse_args()

    text = args.file.read_text(encoding="utf-8")
    updated_text, count = fix_citations(text)

    if updated_text != text:
        args.file.write_text(updated_text, encoding="utf-8")

    print(f"Файл: {args.file}")
    print(f"Исправлено ссылок: {count}")
    print("Готово.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(f"Ошибка: {error}")