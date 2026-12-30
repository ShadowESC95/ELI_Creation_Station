"""A model's answer without its working.

A model that reasons first, asked for a caption, a script or a program, spent what the step allows
on its working, and that came back as the answer. Here the model's own chat template (ELI v3's
chat_template, reused) switches the working off before it is asked. A model whose template has no
switch and opens the working itself goes on reasoning whatever it is told, so it is given as much
room for that as the step allows for the answer, and is then moved on to the answer.
"""

from __future__ import annotations

import re
from typing import Any

from eli_creation.adapters.inference import chat_template


def answer_only(llm: Any, system: str, prompt: str, options: dict[str, Any]) -> dict[str, Any] | None:
    """As llama.cpp's create_chat_completion gives it. None where the model's file has no template
    that renders, and where the answer is held to JSON, which leaves no room for working: the
    caller then asks the plain way."""
    if "response_format" in options:
        return None
    template = chat_template.for_model(llm)
    if template is None:
        return None
    asked = chat_template.render_prompt(template, system, prompt, think=False)
    marks = always_working(template, system, prompt)
    if marks is not None:
        asked = _worked(llm, chat_template.render_prompt(template, system, prompt, think=None) or "", marks, options)
    if not asked:
        return None
    ends = chat_template.stop_markers()
    within = chat_template.held_by_reasoning(ends, asked)
    result = llm.create_completion(asked, stop=[e for e in ends if e not in within], **options)
    choice = result["choices"][0]
    said = {"role": "assistant", "content": without_working(str(choice.get("text") or ""))}
    return {**result, "choices": [{**choice, "message": said}]}


def always_working(template: chat_template.Template, system: str, prompt: str) -> tuple[str, str] | None:
    """The marks around the working of a model that always writes it: its template opens the working
    and has nothing to switch it off with."""
    if template.thinking_switch or template.think_control or template.reasoning is None:
        return None
    asked = chat_template.render_prompt(template, system, prompt, think=None) or ""
    return template.reasoning if asked.rstrip().endswith(template.reasoning[0].strip()) else None


def _worked(llm: Any, asked: str, marks: tuple[str, str], options: dict[str, Any]) -> str:
    """The prompt with the model's working in it, closed where it ended or where the room for it did."""
    out = llm.create_completion(asked, stop=[marks[1].strip()], **options)
    return f"{asked}{str(out['choices'][0].get('text') or '').strip()}\n{marks[1].strip()}\n\n"


def without_working(text: str) -> str:
    """The answer in what the model wrote: its working goes, closed or cut off by the token limit,
    and so does working whose opening mark stood in the prompt."""
    for opener, closer in chat_template.reasoning_markers():
        text = re.sub(f"{re.escape(opener)}.*?(?:{re.escape(closer)}|\\Z)", "", text, flags=re.S | re.I)
        _, closed, answer = text.partition(closer)
        text = answer if closed else text
    return text.strip()
