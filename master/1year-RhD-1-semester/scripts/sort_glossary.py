# Сортирует термины в списке обозначений по алфавитному порядку.

import argparse
import re
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
CURRENT_DIR = PROJECT_DIR / "current"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Sort glossary entries alphabetically."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=CURRENT_DIR,
        help="Directory containing the glossary file.",
    )
    args = parser.parse_args()

    path = PROJECT_DIR / args.dir / "00_glossary.md"
    text = path.read_text(encoding="utf-8")

    header, content = text.split("\n", 1)
    entries = re.split(r"\n\s*\n", content.strip())

    entries.sort(key=lambda entry: entry.split(" – ", 1)[0].casefold())

    result = header.rstrip() + "\n\n" + "\n\n".join(entries) + "\n"

    if result != text:
        path.write_text(result, encoding="utf-8")

    print(f"Glossary sorted: {path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(f"Ошибка: {error}")