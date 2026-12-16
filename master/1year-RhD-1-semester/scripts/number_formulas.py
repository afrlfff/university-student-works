# Нумерует выносные формулы в указанном Markdown-файле.
# Поддерживает сквозную нумерацию и нумерацию с заданным префиксом.
# При повторном запуске обновляет существующие номера формул.

import argparse
import re
from pathlib import Path


CODE_PATTERN = re.compile(
    r"^([ \t]*)(`{3,}|~{3,})[^\n]*\n"
    r".*?"
    r"^\1\2[ \t]*$",
    re.MULTILINE | re.DOTALL,
)

FORMULA_PATTERN = re.compile(
    r"(?<![\\$])\$\$(?!\$)(.*?)(?<![\\$])\$\$(?!\$)",
    re.DOTALL,
)

TAG_PATTERN = re.compile(
    r"\\tag\*?\s*\{[^{}]*\}"
)


def number_formulas(text, prefix=None):
    counter = 0

    def replace_formula(match):
        nonlocal counter

        content = match.group(1)

        if not content.strip():
            return match.group(0)

        counter += 1

        number = (
            f"{prefix}.{counter}"
            if prefix is not None
            else str(counter)
        )

        tag = rf"\tag{{{number}}}"

        # Обновление существующего номера.
        if TAG_PATTERN.search(content):
            content = TAG_PATTERN.sub("", content).rstrip()
        else:
            content = content.rstrip()

        # Сохранение однострочного или многострочного формата.
        if "\n" in match.group(1):
            content += f"\n{tag}\n"
        else:
            content += f" {tag}"

        return "$$" + content + "$$"

    # Обработка только тех частей текста, которые находятся
    # за пределами блоков кода.
    parts = []
    position = 0

    for match in CODE_PATTERN.finditer(text):
        parts.append(
            FORMULA_PATTERN.sub(
                replace_formula,
                text[position:match.start()],
            )
        )

        parts.append(match.group(0))
        position = match.end()

    parts.append(
        FORMULA_PATTERN.sub(
            replace_formula,
            text[position:],
        )
    )

    return "".join(parts), counter


def main():
    parser = argparse.ArgumentParser(
        description="Нумерация выносных формул в Markdown-файле."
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
        help="Префикс номера формулы.",
    )

    args = parser.parse_args()

    if args.prefix is not None and args.prefix < 1:
        parser.error("Префикс должен быть положительным числом.")

    text = args.file.read_text(encoding="utf-8")

    updated_text, count = number_formulas(
        text,
        args.prefix,
    )

    if updated_text != text:
        args.file.write_text(
            updated_text,
            encoding="utf-8",
        )

    print(f"Файл: {args.file}")
    print(f"Обработано формул: {count}")
    print("Готово.")


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        raise SystemExit(f"Ошибка: {error}")