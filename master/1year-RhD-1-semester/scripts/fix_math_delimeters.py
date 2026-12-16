# Преобразует разделители LaTeX-формул в Markdown-совместимый формат.
# полезно, когда после копирования из внешних источников формулы имеют нестандартные разделители, такие как \(...\) и \[...\].

import argparse
import re
from pathlib import Path


def fix_math_delimiters(content):
    # Внутристрочные формулы
    content = re.sub(
        r"\\+\((.*?)\\+\)",
        lambda m: f"${m.group(1)}$",
        content,
    )

    # Многострочные формулы
    content = re.sub(
        r"\\+\[([\s\S]*?)\\+\]",
        lambda m: f"$${m.group(1)}$$",
        content,
    )

    return content


def main():
    parser = argparse.ArgumentParser(
        description="Fix LaTeX math delimiters in a Markdown file."
    )
    parser.add_argument("file", type=Path, help="Path to Markdown file.")
    args = parser.parse_args()

    content = args.file.read_text(encoding="utf-8")
    content = fix_math_delimiters(content)
    args.file.write_text(content, encoding="utf-8")

    print(f"Math delimiters fixed: {args.file}")


if __name__ == "__main__":
    main()