"""What ELI v3 can ask Creation Station to do: asked as ELI asks it, by a file, and answered in the report it names."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from eli_creation import bundle, work


def _done(tmp_path: Path, do: str, **args) -> tuple[int, list[dict]]:
    from eli_creation.cli import main

    ask, report = tmp_path / f"{do}.json", tmp_path / f"{do}.jsonl"
    ask.write_text(json.dumps({"do": do, "args": args, "report": str(report)}), encoding="utf-8")
    code = main(["work", str(ask)])
    return code, [json.loads(line) for line in report.read_text(encoding="utf-8").splitlines()]


@pytest.fixture()
def no_model(home: Path) -> Path:
    from eli_creation.layout import layout
    from eli_creation.settings import Settings

    where = layout()
    where.root.mkdir(parents=True, exist_ok=True)
    Settings(main_model_source="none").save(where.settings_file)
    return home


@pytest.mark.parametrize("do, args, suffix", [
    ("picture", {"prompt": "a lighthouse at dusk", "aspect": "landscape", "project": "Northwind"}, ".png"),
    ("music", {"mood": "ambient", "seconds": 3, "title": "Low tide"}, ".wav"),
    ("sound", {"effect": "chime"}, ".wav"),
])
def test_work_is_done_and_what_was_made_is_told(no_model: Path, tmp_path: Path, do: str, args: dict, suffix: str):
    code, told = _done(tmp_path, do, **args)
    assert code == 0, told
    made = Path(told[-1]["files"][0])
    assert made.suffix == suffix and made.is_file() and made.is_relative_to(no_model)
    assert "Made in ELI Creation Station" in told[-1]["said"]


def test_what_needs_a_model_says_so_without_one(no_model: Path, tmp_path: Path):
    code, told = _done(tmp_path, "posts", brief="our spring sale", platforms="x, bluesky")
    assert code == 1 and told[-1]["error"]


def test_every_piece_of_work_is_described_and_done(monkeypatch: pytest.MonkeyPatch):
    from eli_creation.engines import visual, writing
    from eli_creation.production import music, sfx, templates

    assert bundle.describe()["work"] == list(work.WORK) and {w["id"] for w in work.WORK} == set(work._DOES)
    takes = {w["id"]: w["takes"] for w in work.WORK}
    for words, offered in ((takes["music"]["mood"], music.MOODS), (takes["sound"]["effect"], sfx.EFFECTS),
                           (takes["posts"]["platforms"], writing.PLATFORMS), (takes["picture"]["aspect"], visual.SIZES)):
        assert set(re.split(r", | or ", words)) == set(offered)
    assert set(re.split(r", | or ", takes["advert"]["template"])) <= set(templates.TEMPLATES)
    assert all(w["about"].count("Creation Station") == 1 and set(w["needs"]) <= set(w["takes"]) for w in work.WORK)


def test_eli_starts_the_program_with_a_console(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    record = json.loads(bundle.register(tmp_path / "bundles").read_text(encoding="utf-8"))
    assert record["work_command"][-1] == "work" and "gui" not in record["work_command"]
    monkeypatch.setenv("APPIMAGE", "/apps/station.AppImage")
    assert work.command() == ["/apps/station.AppImage", "work"]
