"""Собирает переносимый ZIP из проверенных файлов репозитория.

Для сопровождающего репозитория, не для установки скилла.
Python 3, без внешних зависимостей.
"""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import re

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "SKILL.md"
front = SKILL.read_text(encoding="utf-8").split("---", 2)[1]
name = re.search(r"^name: ([a-z0-9-]+)$", front, re.M).group(1)
version = re.search(r'^  version: "([0-9.]+)"$', front, re.M).group(1)
assert name == "context-organizer"
paths = [ROOT / x for x in ("SKILL.md", "README.md", "CHANGELOG.md")]
for directory in ("agents", "references", "assets"):
    paths.extend(p for p in (ROOT / directory).rglob("*")
                 if p.is_file() and not p.is_symlink()
                 and not any(part.startswith(".") or part == "__pycache__"
                             for part in p.relative_to(ROOT).parts))
dest = ROOT / "dist" / f"{name}-v{version}.zip"
dest.parent.mkdir(exist_ok=True)
with ZipFile(dest, "w", compression=ZIP_STORED) as archive:
    for path in sorted(paths, key=lambda p: p.relative_to(ROOT).as_posix()):
        assert not path.is_symlink()
        item = ZipInfo(f"{name}/{path.relative_to(ROOT).as_posix()}")
        item.compress_type = ZIP_STORED
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        archive.writestr(item, path.read_bytes())
with ZipFile(dest) as archive:
    assert archive.testzip() is None
    assert archive.namelist().count(f"{name}/SKILL.md") == 1
    assert archive.read(f"{name}/SKILL.md") == SKILL.read_bytes()
print(dest)
