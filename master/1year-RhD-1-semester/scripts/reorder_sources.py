# Перенумеровывает источники в порядке их первого упоминания в тексте,
# обновляя ссылки в разделах отчёта и порядок записей в списке литературы.
# Неиспользуемые источники сохраняются в конце списка.

import argparse
import re
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
CURRENT_DIR = PROJECT_DIR / "current"

CITATION_PATTERN = re.compile(
    r"(?<!!)\[(\d+(?:\s*[-–—,;]\s*\d+)*)\](?![\[(])"
)

SOURCE_PATTERN = re.compile(
    r"^(\d+)\.\s+",
    re.MULTILINE,
)


def get_sources_file(directory=CURRENT_DIR):
    return PROJECT_DIR / directory / "05_sources.md"


def get_text_files(directory=CURRENT_DIR):
    directory = PROJECT_DIR / directory
    sources_file = get_sources_file(directory)

    return sorted(
        path
        for path in directory.glob("*.md")
        if path != sources_file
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
            parts.append(f"{numbers[i]}–{numbers[j]}")
        else:
            parts.extend(map(str, numbers[i:j + 1]))

        i = j + 1

    return "[" + ", ".join(parts) + "]"


def parse_sources(text):
    matches = list(SOURCE_PATTERN.finditer(text))

    if not matches:
        raise ValueError("Не удалось распознать список источников.")

    header = text[:matches[0].start()]
    sources = {}

    for i, match in enumerate(matches):
        number = int(match.group(1))

        if number in sources:
            raise ValueError(f"Повторяющийся номер источника: {number}")

        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(text)
        )

        sources[number] = text[match.end():end].rstrip()

    return header, sources


def get_citation_order(texts):
    order = {}

    for text in texts:
        for match in CITATION_PATTERN.finditer(text):
            for number in parse_citation(match.group(1)):
                if number not in order:
                    order[number] = None

    return list(order)


def build_mapping(citation_order, sources):
    for number in citation_order:
        if number not in sources:
            raise ValueError(f"Источник [{number}] отсутствует в списке.")

    unused_sources = [
        number
        for number in sources
        if number not in citation_order
    ]

    order = citation_order + unused_sources

    return {
        old_number: new_number
        for new_number, old_number in enumerate(order, start=1)
    }


def replace_citations(text, mapping):
    def replace(match):
        old_numbers = parse_citation(match.group(1))
        new_numbers = [mapping[number] for number in old_numbers]

        return format_citation(new_numbers)

    return CITATION_PATTERN.sub(replace, text)


def reorder_sources(header, sources, mapping):
    ordered_sources = sorted(
        sources.items(),
        key=lambda item: mapping[item[0]],
    )

    entries = [
        f"{mapping[old_number]}. {content}"
        for old_number, content in ordered_sources
    ]

    return header + "\n".join(entries) + "\n"


def main():
    parser = argparse.ArgumentParser(
        description="Перенумерация источников в порядке первого упоминания."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=CURRENT_DIR,
        help="Директория с разделами отчёта.",
    )
    args = parser.parse_args()

    directory = PROJECT_DIR / args.dir
    sources_file = get_sources_file(directory)
    text_files = get_text_files(directory)

    if not text_files:
        raise ValueError("Не найдены файлы отчёта.")

    texts = {
        path: path.read_text(encoding="utf-8")
        for path in text_files
    }

    sources_text = sources_file.read_text(encoding="utf-8")
    header, sources = parse_sources(sources_text)

    citation_order = get_citation_order(texts.values())
    mapping = build_mapping(citation_order, sources)

    updated_texts = {
        path: replace_citations(text, mapping)
        for path, text in texts.items()
    }

    updated_texts[sources_file] = reorder_sources(
        header,
        sources,
        mapping,
    )

    print("Перенумерация источников:")

    for old_number, new_number in mapping.items():
        print(f"  [{old_number}] -> [{new_number}]")

    print("\nОбновлённые файлы:")

    for path, text in updated_texts.items():
        if path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
            print(f"  {path}")

    print("\nГотово.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(f"Ошибка: {error}")