"""An image model's steps are each job's own, scaled from the model's default by the quality chosen,
and the style, kind and colours chosen reach the model (engines/adapters/diffusers_image.py)."""

from __future__ import annotations

import pytest

from eli_creation.engines.adapters import diffusers_image as di


@pytest.mark.parametrize("default,steps,quality,want", [
    (30, None, "draft", 15), (30, None, "balanced", 30), (30, None, "best", 48), (4, None, "draft", 2),
    (4, None, "best", 6), (30, 12, "best", 12), (1, None, "draft", 1), (30, None, None, 30),
])
def test_quality_scales_the_models_own_steps(default, steps, quality, want):
    assert di.steps_for(default, steps, quality) == want


class _Backend:
    def __init__(self) -> None:
        self.steps = 30
        self.seen: list = []

    def generate(self, spec):
        from PIL import Image

        self.seen.append((self.steps, spec.style, spec.scene_type, spec.palette.name))
        return Image.new("RGB", (8, 8))


def _adapter() -> di.DiffusersImage:
    adapter = di.DiffusersImage.__new__(di.DiffusersImage)
    adapter.backend = _Backend()
    adapter.default_steps = 30
    return adapter


def test_one_jobs_steps_are_not_the_next_ones(tmp_path):
    """A job's steps were kept on the loaded model: one draft made every later picture a draft."""
    adapter = _adapter()
    adapter.call("generate", {"prompt": "a kite", "quality": "draft", "out_dir": str(tmp_path / "a")})
    adapter.call("generate", {"prompt": "a kite", "out_dir": str(tmp_path / "b")})
    assert [s[0] for s in adapter.backend.seen] == [15, 30]


def test_the_style_kind_and_colours_chosen_reach_the_model(tmp_path):
    adapter = _adapter()
    adapter.call("generate", {"prompt": "a kite over hills", "style": "neon", "kind": "poster",
                              "palette": "neon_noir", "out_dir": str(tmp_path)})
    assert adapter.backend.seen[0][1:] == ("neon", "poster", "neon_noir")
    adapter.call("generate", {"prompt": "a kite over hills", "out_dir": str(tmp_path / "auto")})
    assert adapter.backend.seen[1][1] != "", "otherwise the prompt decides, as before"
