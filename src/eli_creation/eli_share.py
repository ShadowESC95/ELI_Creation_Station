"""What Creation Station tells ELI v3 of the work done here, when ELI v3 runs on this machine, so
ELI knows it on every surface ("what did I make yesterday?", "what is Northwind's brand voice?").

Creation Station is complete without ELI v3: nothing here is needed and nothing waits for it. The
library notes what ELI was told; what was made while ELI was closed is told when both are next open,
under the day it was made. An ELI v3 that cannot keep that day is told once it is updated. ELI v3
keeps what it is told in Creation Station's own database there, which the person can read and forget
(ELI v3: eli/bundles/shared_memory.py, /v1/bundles/creation/shared). Settings → share_with_eli_v3
turns it off, and nothing made while it is off is ever told.

    catch_up(studio)    tell ELI what it has not been told: what was made, and the brand kits
    later(studio)       the same, on a thread of its own
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import urllib.error
from collections.abc import Iterator
from contextlib import suppress
from datetime import datetime
from itertools import groupby
from pathlib import Path
from typing import Any

from eli_creation.library import Asset, slug

SHARED = "/v1/bundles/creation/shared"
KINDS = {"image": "a picture", "video": "a film", "audio": "a sound", "post": "posts", "game": "a game",
         "code": "code", "note": "captions"}

_lock = threading.Lock()


def _name(asset: Asset) -> str:
    """Its title without the number it got as one of several made together."""
    return re.sub(r" \(\d+\)$", "", asset.title)


def describe(made: list[Asset]) -> dict[str, Any]:
    """The record of what was made together."""
    first = made[0]
    many = len(made) > 1 and first.kind == "image"
    what = f"{len(made)} pictures" if many else KINDS.get(first.kind, first.kind)
    text = f"Made with {first.engine}" + (f", for the project {first.project}" if first.project else "") + "."
    return {"category": "work", "kind": first.kind, "title": f"Made {what}: {_name(first)}"[:200], "text": text,
            "at": datetime.fromisoformat(first.created).timestamp(),
            "refs": {"paths": [str(a.path) for a in made[:12]], "engine": first.engine, "project": first.project}}


def _brands(studio: Any) -> Iterator[tuple[Path, str]]:
    """Each brand kit not told as it is now, and when it was saved."""
    for path in sorted((studio.layout.projects / "brands").glob("*.json")):
        saved = str(path.stat().st_mtime_ns)
        if not studio.library.was_told(path, saved):
            yield path, saved


def describe_brand(studio: Any, path: Path) -> dict[str, Any]:
    brand = json.loads(path.read_text(encoding="utf-8"))
    project = next((p for p in studio.library.projects() if slug(p) == path.stem), path.stem)
    return {"category": "preferences", "kind": "kept", "key": f"brand:{project.lower()}",
            "title": f"Brand kit: {brand.get('name') or project}"[:200],
            "text": (f"Voice: {brand.get('voice') or '-'}. Colours: {', '.join(brand.get('colours') or [])}. Hashtags: "
                     f"{' '.join(brand.get('hashtags') or []) or '-'}. Website: {brand.get('website') or '-'}.")[:2000]}


def _tell(link: Any, record: dict[str, Any]) -> None:
    """Hand one record over. One ELI v3 cannot read is passed by; any other failure is the caller's to stop at."""
    try:
        link.json(SHARED, record, timeout=10)
    except urllib.error.HTTPError as no:
        with no:
            if no.code not in (400, 422):
                raise


def catch_up(studio: Any) -> None:
    """Tell ELI v3 what it has not been told. Asks the network, so never on the window's thread."""
    from eli_creation import eli_link

    library = studio.library
    if any(job.state == "running" and job.assets for job in studio.queue.jobs()):
        return  # what it makes is one record, told when it is done
    with _lock:
        if not getattr(studio.settings, "share_with_eli_v3", True):
            library.told([(a.path, a.created) for a in library.untold()] + list(_brands(studio)))
            return
        made, brands = library.untold(), list(_brands(studio))
        link = eli_link.find() if made or brands else None
        if link is None:
            return
        try:
            if not (link.json(SHARED + "?limit=1", timeout=10) or {}).get("dated"):
                return
            for _, group in groupby(made, key=lambda a: (a.kind, a.project, a.engine, _name(a))):
                together = list(group)
                _tell(link, describe(together))
                library.told([(a.path, a.created) for a in together])
            for path, saved in brands:
                try:
                    record = describe_brand(studio, path)
                except (OSError, ValueError):
                    continue
                _tell(link, record)
                library.told([(path, saved)])
        except (OSError, ValueError):
            eli_link.forget()  # ELI v3 closed or is busy: the rest is told next time


def later(studio: Any) -> None:
    def run() -> None:
        with suppress(sqlite3.ProgrammingError):  # the studio was closed meanwhile: told next time
            catch_up(studio)

    threading.Thread(target=run, name="eli-creation-share", daemon=True).start()
