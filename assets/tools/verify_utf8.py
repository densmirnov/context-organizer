"""Strict, read-only UTF-8 check of explicitly selected generated text files."""
from pathlib import Path
import argparse
import sys


def read_utf8(path):
    data = Path(path).read_bytes()
    text = data.decode("utf-8", errors="strict")
    if text.startswith("\ufeff"):
        raise ValueError("UTF-8 BOM; generated text must not contain a BOM")
    if "\ufffd" in text:
        raise ValueError("replacement character U+FFFD; compare with intended text")
    if "\x00" in text:
        raise ValueError("NUL in generated text")
    return text


def selected_path(root, name):
    rel = Path(name)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError("path must be relative to the selected root")
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("symbolic links are not allowed")
    if not current.is_file():
        raise ValueError("not a regular file")
    return current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("files", nargs="+", help="relative paths of generated text files only")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    failed = 0
    for name in dict.fromkeys(args.files):
        try:
            path = selected_path(root, name)
            read_utf8(path)
            print("PASS:", name)
        except (OSError, UnicodeError, ValueError) as error:
            print("FAIL:", name, "-", error, file=sys.stderr)
            failed += 1
    print(f"UTF-8: {len(set(args.files)) - failed}/{len(set(args.files))} readable")
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
