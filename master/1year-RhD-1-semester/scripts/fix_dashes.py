# Заменяет длинные тире на средние в указанном файле.

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(
        description="Замена длинных тире на средние."
    )
    parser.add_argument("file", type=Path)
    args = parser.parse_args()

    text = args.file.read_text(encoding="utf-8")
    count = text.count("—")

    if count:
        args.file.write_text(
            text.replace("—", "–"),
            encoding="utf-8",
        )

    print(f"Файл: {args.file}")
    print(f"Заменено тире: {count}")


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        raise SystemExit(f"Ошибка: {error}")