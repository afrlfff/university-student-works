# Извлекает ссылки из списка источников для вставки их в Gemini Notebook

import argparse
import re
from pathlib import Path


def extract_links(text: str) -> list[str]:
    # return re.findall(r"\[[^\]]*\]\(([^)]+)\)", text)

    return [
        link.rstrip(".,;:!?")
        for link in re.findall(r'https://[^\s<>\[\]()"`]+', text)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract links from a Markdown file."
    )
    parser.add_argument("input", type=Path, help="Input Markdown file")
    parser.add_argument("-o", "--output", type=Path, help="Output file")
    args = parser.parse_args()

    text = args.input.read_text(encoding="utf-8")
    links = extract_links(text)
    result = "\n".join(links)

    if args.output:
        args.output.write_text(result, encoding="utf-8")
    else:
        print(result)


if __name__ == "__main__":
    main()