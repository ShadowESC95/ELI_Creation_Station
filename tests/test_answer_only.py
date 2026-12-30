"""What a model that reasons first is asked, and what of its reply is the answer."""

from __future__ import annotations

import pytest

pytest.importorskip("jinja2")

from eli_creation.adapters.inference import chat_template  # noqa: E402
from eli_creation.adapters.inference.answer_only import always_working, without_working  # noqa: E402

TURNS = (
    "{% for m in messages %}<|im_start|>{{ m.role }}\n"
    "{% if m.reasoning_content %}<think>\n{{ m.reasoning_content }}\n</think>\n\n{% endif %}"
    "{{ m.content }}<|im_end|>\n{% endfor %}"
)
SWITCHED = TURNS + (
    "{% if add_generation_prompt %}<|im_start|>assistant\n"
    "{% if enable_thinking is defined and enable_thinking is false %}<think>\n\n</think>\n\n{% endif %}{% endif %}"
)
ALWAYS = TURNS + "{% if add_generation_prompt %}<|im_start|>assistant\n<think>\n{% endif %}"
PLAIN = "{% for m in messages %}<|{{ m.role }}|>{{ m.content }}<|end|>{% endfor %}{% if add_generation_prompt %}<|assistant|>{% endif %}"


def _template(source: str) -> chat_template.Template:
    found = chat_template.for_model(None, {"tokenizer.chat_template": source})
    assert found is not None
    return found


def test_a_model_with_a_switch_is_asked_with_its_working_off():
    template = _template(SWITCHED)
    asked = chat_template.render_prompt(template, "Be brief.", "A caption, please.", think=False)
    assert asked is not None and asked.endswith("<think>\n\n</think>\n\n")
    assert always_working(template, "Be brief.", "A caption, please.") is None


def test_a_model_that_always_works_first_is_known_by_its_template():
    assert always_working(_template(ALWAYS), "Be brief.", "A caption, please.") == ("<think>", "</think>")
    assert always_working(_template(PLAIN), "Be brief.", "A caption, please.") is None


@pytest.mark.parametrize("written", [
    "Dusk at the light.",
    "<think>\nThey want a caption.\n</think>\n\nDusk at the light.",
    "They want a caption.\n</think>\n\nDusk at the light.",
    "Dusk at the light.\n<think>\nIs that too short? Perhaps",
])
def test_only_the_answer_is_left_of_what_was_written(written: str):
    _template(ALWAYS)
    assert without_working(written) == "Dusk at the light."
