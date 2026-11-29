from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture()
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A data folder of the test's own, and a key folder of its own: nothing touches the machine's."""
    monkeypatch.setenv("ELI_CREATION_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("ELI_KEYS_DIR", str(tmp_path / "keys"))
    return tmp_path / "home"


@pytest.fixture(autouse=True)
def _licence_state_stays_in_the_test(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The trial's record, the data that shows earlier use and the licence keys are the test's own
    folders, never this account's: eli_sdk finds the first two from the account itself, whatever
    HOME says, so on a machine where Creation Station had been used the trial tests read its real
    data (and failed there; a fresh CI runner has none)."""
    from eli_creation import licensing

    monkeypatch.setattr(
        licensing, "_trial_locations", [tmp_path / "trial" / "a", tmp_path / "trial" / "b"]
    )
    monkeypatch.setattr(licensing, "_default_data_folders", lambda: [tmp_path / "earlier-use"])
    monkeypatch.setenv("ELI_KEYS_DIR", str(tmp_path / "keys"))


@pytest.fixture(autouse=True)
def _no_real_eli_v3(monkeypatch: pytest.MonkeyPatch):
    """No test reaches an ELI v3 running on this machine (its voices, its model, its shared store):
    a test that needs one starts a stand-in of its own and points eli_link at it."""
    from eli_creation import eli_link

    monkeypatch.setattr(eli_link, "_ports", lambda: [])
    eli_link.forget()
    yield
    eli_link.forget()
