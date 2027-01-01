"""The work ELI v3 can ask Creation Station to do ("make a calm tune for Northwind in Creation Station").

The description ELI v3 reads carries ``WORK`` (bundle.describe), and ELI v3 runs ``eli-creation work FILE``, FILE being
what it asks, as ELI v3's eli/bundles/work.py sets it out. Each piece of work is an engine the studio has: what it makes
is in the library like anything made by hand. Creation Station needs none of this to work on its own.

Imports nothing heavy: ELI v3 reads the description without starting anything.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from eli_creation.services import Studio

_FOR = {"project": "the project it is for"}
WORK: tuple[dict[str, Any], ...] = (
    {"id": "picture", "about": "Make a picture in Creation Station",
     "say": ["make a picture of a lighthouse for Northwind in Creation Station"],
     "takes": {"prompt": "what the picture shows", "aspect": "square, portrait, landscape, wide or story", "count": "1 to 4", **_FOR},
     "needs": ["prompt"]},
    {"id": "posts", "about": "Write social media posts in Creation Station",
     "say": ["write posts about our spring sale in Creation Station"],
     "takes": {"brief": "what the posts are about", "platforms": "x, threads, bluesky, instagram, tiktok, linkedin, facebook, youtube",
               "audience": "who they are for", "tone": "how they should sound", **_FOR},
     "needs": ["brief"], "many": ["platforms"]},
    {"id": "music", "about": "Compose music in Creation Station",
     "say": ["compose a calm tune in Creation Station"],
     "takes": {"mood": "cinematic, uplifting, ambient, tense, lofi, epic, corporate or electronic", "seconds": "how long it plays",
               "title": "what to call it", **_FOR}, "needs": []},
    {"id": "sound", "about": "Make a sound effect in Creation Station",
     "say": ["make a whoosh sound effect in Creation Station"],
     "takes": {"effect": "whoosh, riser, downlifter, impact, pop, shimmer, chime, glitch or heartbeat", **_FOR}, "needs": ["effect"]},
    {"id": "advert", "about": "Make a video advert in Creation Station",
     "say": ["make a video advert for the harbour café in Creation Station"],
     "takes": {"product": "what it is for", "tagline": "its line", "points": "up to three things to say of it",
               "call": "what people should do", "template": "launch, square_ad, story_ad or promo", **_FOR},
     "needs": ["product"], "many": ["points"]},
    {"id": "game", "about": "Make a browser game in Creation Station",
     "say": ["make a browser game about catching stars in Creation Station"],
     "takes": {"pitch": "what the game is about", **_FOR}, "needs": ["pitch"]},
)

Ask = Callable[[str, dict[str, Any]], Any]


def _picture(studio: Studio, ask: Ask, a: dict[str, Any]) -> Any:
    """The image model when this computer has one, else the renderer, as the ad maker chooses."""
    from eli_creation.engines import registry

    return ask("images.diffusion" if registry.get("images.diffusion").availability(studio).ok else "images.procedural",
               {"count": 1, **a})


def _posts(_studio: Studio, ask: Ask, a: dict[str, Any]) -> Any:
    named = a.get("platforms") or []
    return ask("socials.posts", {**a, "platforms": [str(p).strip().lower() for p in
                                                    (named.split(",") if isinstance(named, str) else named)]})


def _advert(_studio: Studio, ask: Ask, a: dict[str, Any]) -> Any:
    points = a.get("points") or []
    points = [points] if isinstance(points, str) else list(points)
    said = {"product": a.get("product"), "topic": a.get("product"), "tagline": a.get("tagline"), "cta": a.get("call"),
            **{f"point{n}": point for n, point in enumerate(points[:3], 1)}}
    return ask("videos.admaker", {"template": a.get("template") or "launch", "project": a.get("project") or "",
                                  "answers": {k: v for k, v in said.items() if v}})


def _game(_studio: Studio, ask: Ask, a: dict[str, Any]) -> Any:
    design = ask("games.design", a)
    return ask("games.browser", {"design": str(design.assets[0].path), "project": a.get("project") or ""})


_DOES: dict[str, Callable[[Studio, Ask, dict[str, Any]], Any]] = {
    "picture": _picture, "posts": _posts, "advert": _advert, "game": _game,
    "music": lambda _s, ask, a: ask("audio.music", a), "sound": lambda _s, ask, a: ask("audio.sfx", a),
}


def command() -> list[str]:
    """How ELI v3 starts this copy to do work: never the program without a console's window."""
    import os

    if os.environ.get("APPIMAGE"):
        return [os.environ["APPIMAGE"], "work"]
    if getattr(sys, "frozen", False):
        cli = Path(sys.executable).with_name("eli-creation" + (".exe" if os.name == "nt" else ""))
        return [str(cli if cli.exists() else sys.executable), "work"]
    return [sys.executable, "-m", "eli_creation", "work"]


def do(file: str) -> int:
    """Do what the file asks, telling its report how it goes and how it ended."""
    asked = json.loads(Path(file).read_text(encoding="utf-8"))

    def tell(**said: Any) -> None:
        with open(asked["report"], "a", encoding="utf-8") as out:
            out.write(json.dumps(said, ensure_ascii=False, default=str) + "\n")

    from eli_creation import licensing

    standing = licensing.standing(start=True)
    if not standing.granted:
        tell(error=f"ELI Creation Station needs a licence: {standing.reason}. Open it to enter its key.")
        return 3
    from eli_creation import eli_share
    from eli_creation.services import Studio

    studio = Studio(hosted=False)
    try:
        told: dict[str, tuple[float, str]] = {}

        def heard(job: Any) -> None:
            now = (round(float(job.progress), 2), str(job.message))
            if job.state == "running" and told.get(job.id) != now:
                told[job.id] = now
                tell(progress=now[0], stage=now[1] or "working")

        studio.queue.on_change(heard)

        def ask(engine: str, request: dict[str, Any]) -> Any:
            job = studio.queue.wait(studio.submit(engine, request), timeout=float("inf"))
            if job.state != "done":
                raise RuntimeError(job.error or job.state)
            return job

        job = _DOES[str(asked["do"])](studio, ask, dict(asked.get("args") or {}))
        eli_share.catch_up(studio)
        made = [x for x in job.assets if x.kind == "video"] or job.assets  # an advert is its film, not the film's pictures
        names = " and ".join(dict.fromkeys(x.title for x in made)) or "nothing"
        words = f"\n{job.text}" if any(x.kind == "post" for x in made) else ""
        tell(said=f"Made in ELI Creation Station: {names}.{words}", files=[str(x.path) for x in made])
        return 0
    except Exception as exc:  # noqa: BLE001 - whatever went wrong is the answer
        tell(error=str(exc) or type(exc).__name__)
        return 1
    finally:
        studio.close()
