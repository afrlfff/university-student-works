# Проверяет формальную корректность ссылок и списка литературы.
# Выводит ошибки и предупреждения с указанием файла и номера строки.
# Не изменяет содержимое проверяемых файлов.

import argparse
import re
from pathlib import Path
from collections import Counter


PROJECT_DIR = Path(__file__).resolve().parent.parent
CURRENT_DIR = PROJECT_DIR / "current"

CITATION_PATTERN = re.compile(
    r"(?<!!)\[(\d+(?:\s*[-–—,;]\s*\d+)*)\](?![\[(])"
)

SOURCE_PATTERN = re.compile(
    r"^(\d+)\.\s+",
    re.MULTILINE,
)

CITATION_CANDIDATE_PATTERN = re.compile(
    r"(?<!!)\[(\s*\d[\d\s,;–—-]*)\](?![\[(])"
)

DOI_PATTERN = re.compile(
    r"10\.\d{4,9}/[^\s<>\"|]+",
    re.IGNORECASE,
)

URL_PATTERN = re.compile(
    r"https?://[^\s<>\"|]+",
    re.IGNORECASE,
)


class Checker:
    def __init__(self):
        self.errors = 0
        self.warnings = 0

    def report(self, level, path, line, message):
        if level == "ERROR":
            self.errors += 1
        else:
            self.warnings += 1

        print(f"[{level}] {path}:{line}")
        print(f"    {message}")

    def error(self, path, line, message):
        self.report("ERROR", path, line, message)

    def warning(self, path, line, message):
        self.report("WARNING", path, line, message)


def get_text_files(directory=CURRENT_DIR):
    directory = PROJECT_DIR / directory
    sources_file = directory / "05_sources.md"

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


def get_line_number(text, position):
    return text.count("\n", 0, position) + 1


def check_duplicate_identifiers(sources, sources_file, checker):
    seen_dois = {}
    seen_urls = {}
    seen_texts = {}

    for number, (content, line) in sources.items():
        normalized = " ".join(content.lower().split())

        identifiers = [
            ("текст записи", {normalized}, seen_texts),
            (
                "DOI",
                {
                    doi.lower().rstrip(".,;)")
                    for doi in DOI_PATTERN.findall(content)
                },
                seen_dois,
            ),
            (
                "URL",
                {
                    url.rstrip(".,;)").rstrip("/")
                    for url in URL_PATTERN.findall(content)
                },
                seen_urls,
            ),
        ]

        for label, values, seen in identifiers:
            for value in values:
                if not value:
                    continue

                if value in seen:
                    checker.warning(
                        sources_file,
                        line,
                        f"Источники [{seen[value]}] и [{number}]: "
                        f"совпадает {label}.",
                    )
                else:
                    seen[value] = number


def check_bibliography(text, sources_file, checker):
    matches = list(SOURCE_PATTERN.finditer(text))
    sources = {}

    if not matches:
        checker.error(
            sources_file,
            1,
            "Не удалось распознать список источников.",
        )
        return sources

    for i, match in enumerate(matches):
        number = int(match.group(1))
        line = get_line_number(text, match.start())

        end = (
            matches[i + 1].start()
            if i + 1 < len(matches)
            else len(text)
        )

        content = text[match.end():end].strip()

        if number in sources:
            checker.error(
                sources_file,
                line,
                f"Повторяющийся номер источника: [{number}].",
            )
        else:
            sources[number] = (content, line)

        expected = i + 1

        if number != expected:
            checker.error(
                sources_file,
                line,
                f"Нарушена нумерация: ожидался номер "
                f"[{expected}], получен [{number}].",
            )

        if not content:
            checker.error(
                sources_file,
                line,
                f"Пустая библиографическая запись [{number}].",
            )

    check_duplicate_identifiers(sources, sources_file, checker)

    return sources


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


def check_citations(text_files, sources, sources_file, checker):
    used_sources = Counter()
    citation_count = 0

    for path in text_files:
        text = path.read_text(encoding="utf-8")

        for match in CITATION_CANDIDATE_PATTERN.finditer(text):
            citation = match.group(0)
            line = get_line_number(text, match.start())

            citation_count += 1

            if not CITATION_PATTERN.fullmatch(citation):
                checker.error(
                    path,
                    line,
                    f"Некорректный формат ссылки: {citation}.",
                )
                continue

            try:
                numbers = parse_citation(match.group(1))
            except ValueError as error:
                checker.error(path, line, str(error))
                continue

            if len(numbers) != len(set(numbers)):
                checker.warning(
                    path,
                    line,
                    f"Повторяющиеся номера в ссылке {citation}.",
                )

            if numbers != sorted(numbers):
                checker.warning(
                    path,
                    line,
                    f"Нарушен порядок номеров в ссылке {citation}.",
                )

            if numbers == sorted(set(numbers)):
                formatted = format_citation(numbers)

                if citation != formatted:
                    checker.warning(
                        path,
                        line,
                        f"Неоптимальный формат ссылки: "
                        f"{citation}. Рекомендуется {formatted}.",
                    )

            for number in numbers:
                if number <= 0:
                    checker.error(
                        path,
                        line,
                        f"Недопустимый номер источника: [{number}].",
                    )
                    continue

                if number not in sources:
                    checker.error(
                        path,
                        line,
                        f"Источник [{number}] отсутствует "
                        "в списке литературы.",
                    )
                    continue

                if number not in used_sources:
                    expected = len(used_sources) + 1

                    if number != expected:
                        checker.error(
                            path,
                            line,
                            "Нарушен порядок первого упоминания: "
                            f"ожидался [{expected}], "
                            f"встретился [{number}].",
                        )

                used_sources[number] += 1

    for number, (_, line) in sources.items():
        if number not in used_sources:
            checker.warning(
                sources_file,
                line,
                f"Источник [{number}] нигде не упоминается.",
            )

    return used_sources, citation_count


def main():
    parser = argparse.ArgumentParser(
        description="Проверка ссылок и списка литературы."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=CURRENT_DIR,
        help="Директория с разделами отчёта.",
    )
    args = parser.parse_args()

    directory = PROJECT_DIR / args.dir
    sources_file = directory / "05_sources.md"
    text_files = get_text_files(directory)

    if not text_files:
        raise ValueError("Не найдены файлы отчёта.")

    checker = Checker()

    sources_text = sources_file.read_text(encoding="utf-8")
    sources = check_bibliography(
        sources_text,
        sources_file,
        checker,
    )

    used_sources, citation_count = check_citations(
        text_files,
        sources,
        sources_file,
        checker,
    )

    print("\nРезультаты проверки:")
    print(f"  Проверено файлов: {len(text_files) + 1}")
    print(f"  Источников: {len(sources)}")
    print(f"  Использовано источников: {len(used_sources)}")
    print(f"  Не использовано: {len(sources) - len(used_sources)}")
    print(f"  Ссылочных конструкций: {citation_count}")
    print(f"  Упоминаний источников: {sum(used_sources.values())}")

    print(f"\nОшибок: {checker.errors}")
    print(f"Предупреждений: {checker.warnings}")

    if not checker.errors and not checker.warnings:
        print("\nПроблем не обнаружено.")

    return 1 if checker.errors else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        raise SystemExit(f"Ошибка: {error}")