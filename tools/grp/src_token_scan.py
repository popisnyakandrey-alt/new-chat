"""Локальный аудит исходников на возможные строки подключения и секреты.

Скрипт читает только файлы из каталога, указанного в SRC_ROOT (или из
переданного аргумента), и выводит имена файлов и номера строк. Он не
подключается к базе данных и не выполняет SQL-запросы.

    python3 src_token_scan.py /path/to/source
"""
import os
import re
import sys

PATTERN = re.compile(
    r"(?i)\b(?:jdbc:|password\s*[:=]|passwd\s*[:=]|"
    r"connection\s*string\s*[:=]|user(?:name)?\s*[:=])"
)
EXTENSIONS = {".sql", ".py", ".java", ".js", ".ts", ".xml", ".properties", ".conf"}


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SRC_ROOT", ".")
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in {".git", "node_modules", "venv"}]
        for filename in filenames:
            path = os.path.join(dirpath, filename)
            if os.path.splitext(filename)[1].lower() not in EXTENSIONS:
                continue
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as source:
                    for line_number, line in enumerate(source, 1):
                        if PATTERN.search(line):
                            print("{}:{}: possible credential/configuration reference".format(path, line_number))
            except OSError as exc:
                print("Could not read {}: {}".format(path, exc), file=sys.stderr)


if __name__ == "__main__":
    main()
