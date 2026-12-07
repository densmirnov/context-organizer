"""Offline structural checks. Not an LLM behavior test."""
from pathlib import Path
from zipfile import ZipFile
import re
import runpy
import tempfile
import subprocess
import sys
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
version = re.search(r'^  version: "([0-9.]+)"$', SKILL, re.M).group(1)
assert version in (ROOT / "README.md").read_text(encoding="utf-8")
assert version in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
dirs = ["01-Context", "02-Sources", "03-Representations", "04-Tasks", "05-Runs"]
for prefix in ["assets/templates/reference-layer", "assets/examples/reference-layer"]:
    base = ROOT / prefix
    for name in ["00_START_HERE.md", "AGENTS.md"]:
        assert (base / name).is_file(), (prefix, name)
    for name in dirs:
        assert (base / name / "README.md").is_file(), (prefix, name)
    assert (base / "02-Sources/source-register.md").is_file()
    assert (base / "04-Tasks/task-name.md").is_file()
    assert set(p.name for p in (base / "05-Runs").iterdir()) == {"README.md"}
    for path in base.rglob("*.md"):
        for target in re.findall(r'\]\(([^)]+)\)', path.read_text(encoding="utf-8")):
            if "://" in target or target.startswith("#"):
                continue
            assert (path.parent / unquote(target.split("#")[0])).exists(), (path, target)
print("PASS: default profile, links, source register, tasks, no invented runs")
example = ROOT / "assets/examples/reference-layer"
assert "SRC-01" in (example / "02-Sources/source-register.md").read_text(encoding="utf-8")
assert "SRC-02" in (example / "02-Sources/source-register.md").read_text(encoding="utf-8")
assert "TASK-01" in (example / "04-Tasks/task-name.md").read_text(encoding="utf-8")
assert "RULE-01" in (example / "01-Context/rules.md").read_text(encoding="utf-8")
print("PASS: populated synthetic example")
paths = [ROOT / x for x in ("SKILL.md", "README.md", "CHANGELOG.md")]
for directory in ("agents", "references", "assets"):
    paths.extend(p for p in (ROOT / directory).rglob("*")
                 if p.is_file() and not p.is_symlink()
                 and not any(part.startswith(".") or part == "__pycache__"
                             for part in p.relative_to(ROOT).parts))
# Verify each packaged text file, independent of the process locale.
verify = ROOT / "assets/tools/verify_utf8.py"
read_utf8 = runpy.run_path(str(verify))["read_utf8"]
text_paths = [p for p in paths if p.suffix.lower() in {".md", ".yaml", ".yml", ".json", ".txt", ".py", ".csv", ".svg"}]
for path in text_paths:
    read_utf8(path)
print(f"PASS: strict UTF-8 readability ({len(text_paths)} text files)")
with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    expected_text = "Кириллица: контекст, правила, источники. 中文 — café."
    valid = tmp / "valid.md"
    valid.write_bytes(expected_text.encode("utf-8"))
    assert read_utf8(valid) == expected_text
    good = subprocess.run([sys.executable, str(verify), str(tmp), "valid.md"], capture_output=True)
    assert good.returncode == 0, good.stderr
    for name, payload in {
        "cp1251.md": "Кириллица".encode("cp1251"),
        "truncated.md": b"\xd0",
        "bom.md": b"\xef\xbb\xbftext",
        "replacement.md": "\ufffd".encode("utf-8"),
        "nul.md": b"text\x00",
    }.items():
        (tmp / name).write_bytes(payload)
        bad = subprocess.run([sys.executable, str(verify), str(tmp), name], capture_output=True)
        assert bad.returncode != 0, name
        assert (tmp / name).read_bytes() == payload, "checker modified source"
    outside = subprocess.run([sys.executable, str(verify), str(tmp), "../escape.md"], capture_output=True)
    assert outside.returncode != 0
print("PASS: UTF-8 round trip, five negative cases, path boundary, read-only checker")
expected = {"context-organizer/" + p.relative_to(ROOT).as_posix(): p for p in paths}
zip_path = ROOT / "dist" / f"context-organizer-v{version}.zip"
with ZipFile(zip_path) as z:
    assert z.testzip() is None
    assert len(z.namelist()) == len(set(z.namelist()))
    assert set(z.namelist()) == set(expected)
    for name, path in expected.items():
        assert z.read(name) == path.read_bytes(), name
print(f"PASS: ZIP integrity and byte equality ({len(expected)} files)")
print("Structural checks only; independent agent runs are separate.")
