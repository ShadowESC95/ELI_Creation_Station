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


@pytest.fixture()
def studio(tmp_path: Path):
    """A studio with no main model, in the test's own folder."""
    from eli_creation.layout import Layout
    from eli_creation.models.main import make_main_model
    from eli_creation.services import Studio
    from eli_creation.settings import Settings

    settings = Settings(main_model_source="none")
    s = Studio(where=Layout(tmp_path), settings=settings, hosted=False, main=make_main_model(settings, hosted=False))
    yield s
    s.close()


class EliV3Server:
    """ELI v3's server as this program meets it: says what it is, names its model, keeps what it is told."""

    def __init__(self) -> None:
        import json
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        heard: list[dict] = []
        gets = {"/api": {"product": "eli_v3"}, "/v1/models": {"data": [{"id": "eli-local"}]},
                "/v1/bundles/creation/shared?limit=1": {"ok": True, "dated": True, "records": []}}

        class Answers(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, payload, code=200):
                body = json.dumps(payload).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):  # noqa: N802
                self._send(gets.get(self.path, {"detail": "no"}), 200 if self.path in gets else 404)

            def do_POST(self):  # noqa: N802
                heard.append({"path": self.path, **json.loads(self.rfile.read(int(self.headers["Content-Length"])))})
                self._send({"ok": True, "id": len(heard)})

        self.heard, self.gets = heard, gets
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Answers)
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


@pytest.fixture()
def eli_v3(monkeypatch: pytest.MonkeyPatch):
    from eli_creation import eli_link

    server = EliV3Server()
    monkeypatch.setattr(eli_link, "_ports", lambda: [server.port])
    eli_link.forget()
    yield server
    server.close()
    eli_link.forget()
