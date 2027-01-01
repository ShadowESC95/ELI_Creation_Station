"""The code taken from ELI Legal, ELI v3 and ELI VR says where it came from, matches its record, and
reaches into ELI v3 only through the modules allowed."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_reused_file_says_where_it_came_from():
    lock = json.loads((ROOT / "reuse.lock.json").read_text())
    for rel, record in lock.items():
        path = ROOT / rel
        assert path.is_file(), rel
        if path.suffix in (".json", ".txt", ".xml"):
            continue
        head = path.read_text(encoding="utf-8")[:600]
        word = "Reused from" if record["mode"] == "copy" else "Adapted from"
        assert f"{word} {record['from']}" in head, rel


def test_the_copies_match_their_originals_where_the_products_are_beside_this_checkout():
    if not all((ROOT.parent / name).is_dir() for name in ("ELI_Legal", "ELI_v3.0", "ELI_VR")):
        import pytest

        pytest.skip("the other ELI products are not beside this checkout")
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_reused.py"), "--check"],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr


def test_the_document_says_what_the_manifest_and_the_lock_hold():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import sync_reused
    finally:
        sys.path.pop(0)
    written = sync_reused.document(json.loads(sync_reused.MANIFEST.read_text(encoding="utf-8")),
                                   json.loads(sync_reused.LOCK.read_text(encoding="utf-8")))
    assert sync_reused.DOCUMENT.read_text(encoding="utf-8") == written


def test_eli_v3_is_reached_only_through_the_allowed_modules():
    from eli_creation.adapters.eli_v3.compat import ALLOWED_HOST_MODULES

    for path in (ROOT / "src" / "eli_creation").rglob("*.py"):
        if "Reused from ELI_v3.0" in path.read_text(encoding="utf-8")[:300]:
            continue  # ELI v3's own modules, reused: the test below
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "import_attr":
                module = node.args[0].value if node.args and isinstance(node.args[0], ast.Constant) else None
                if module is not None:
                    assert module in ALLOWED_HOST_MODULES, f"{path.name} imports {module}"
            if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == "eli":
                raise AssertionError(f"{path.relative_to(ROOT)} imports {node.module} directly")


def test_the_code_reused_from_eli_v3_works_where_there_is_no_eli_v3():
    """Every import of ELI v3 left in it stands in a try that goes on without it. In 0.3.4 one did not,
    and the Coding studio stopped with "No module named 'eli'" for everyone who had only this product."""
    for path in (ROOT / "src" / "eli_creation").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if "Reused from ELI_v3.0" not in text[:300]:
            continue
        tree = ast.parse(text)
        guarded = {id(inner) for node in ast.walk(tree) if isinstance(node, ast.Try) and node.handlers
                   for statement in node.body for inner in ast.walk(statement)}
        for node in ast.walk(tree):
            names = ([node.module or ""] if isinstance(node, ast.ImportFrom)
                     else [a.name for a in node.names] if isinstance(node, ast.Import) else [])
            if any(n.split(".")[0] == "eli" for n in names):
                assert id(node) in guarded, f"{path.relative_to(ROOT)}:{node.lineno} needs ELI v3 ({names[0]})"
