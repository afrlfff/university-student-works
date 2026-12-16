# Объединяет актуальные разделы отчёта в единый Markdown-файл
# с возможностью автоматической нумерации заголовков.

import argparse
import re
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
CURRENT_DIR = ROOT_DIR / "current"
OUTPUT_FILE = ROOT_DIR / "report.md"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Build a report from Markdown sections."
    )

    parser.add_argument(
        "--dir",
        type=Path,
        default=CURRENT_DIR,
        help="Directory containing report sections.",
    )

    parser.add_argument(
        "--keep-numeration",
        action="store_true",
        help="Enable automatic heading numeration.",
    )

    parser.add_argument(
        "--start-from",
        type=int,
        default=1,
        help="First top-level heading to numerate (default: 1).",
    )

    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="Number of top-level headings to numerate.",
    )

    args = parser.parse_args()

    if args.start_from < 1:
        parser.error("--start-from must be greater than or equal to 1")

    if args.count is not None and args.count < 1:
        parser.error("--count must be greater than or equal to 1")

    return args


def process_headings(content, keep_numeration, start_from, count=None):
    counters = [0] * 6
    heading_index = 0

    def replace_heading(match):
        nonlocal heading_index

        hashes, title = match.groups()
        level = len(hashes)

        # Удаление существующей нумерации
        title = re.sub(r"^\d+(?:\.\d+)*\.\s*", "", title)

        if level == 1:
            heading_index += 1

        # Проверка начала диапазона нумерации
        if not keep_numeration or heading_index < start_from:
            return f"{hashes} {title}"

        # Проверка окончания диапазона нумерации
        if count is not None and heading_index >= start_from + count:
            return f"{hashes} {title}"

        # Обновление счётчика текущего уровня
        counters[level - 1] += 1

        # Сброс счётчиков вложенных уровней
        for i in range(level, 6):
            counters[i] = 0

        number = ".".join(map(str, counters[:level]))

        return f"{hashes} {number}. {title}"

    return re.sub(
        r"^(#{1,6})[ \t]+(.+)$",
        replace_heading,
        content,
        flags=re.MULTILINE,
    )


def main():
    args = parse_args()

    directory = ROOT_DIR / args.dir
    files = sorted(directory.glob("*.md"))

    if not files:
        raise ValueError("Не найдены файлы отчёта.")

    sections = [
        file.read_text(encoding="utf-8").strip("\n\r")
        for file in files
    ]

    content = "\n\n".join(sections) + "\n"

    content = process_headings(
        content,
        args.keep_numeration,
        args.start_from,
        args.count,
    )

    OUTPUT_FILE.write_text(content, encoding="utf-8")

    print(f"Report generated: {OUTPUT_FILE}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(f"Ошибка: {error}")