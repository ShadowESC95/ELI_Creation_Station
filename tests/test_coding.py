"""The Coding studio's agent on its own: the code it writes really runs, on a computer that has no
other ELI product."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from eli_creation.coding.bug_memory import BugMemory
from eli_creation.coding.sandbox import run_code
from eli_creation.coding.verification import Candidate, verify_candidate

RIGHT = "def add(a, b):\n    return a + b\n"
WRONG = "def add(a, b):\n    return a - b\n"
CHECKS = (
    "from candidate import add\n"
    "passed = sum([add(2, 3) == 5, add(-1, 1) == 0])\n"
    "print(f'ELI_TESTS: {passed}/2')\n"
    "raise SystemExit(passed != 2)\n"
)


def _python(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "eli_creation", "_python", *args],
                          capture_output=True, text=True, timeout=120)


def test_a_program_runs_and_a_broken_one_is_told_apart():
    good = run_code("import sched, shelve, statistics\nprint(statistics.mean([2, 4]))")
    assert (good.verdict, good.stdout.strip()) == ("passed", "3"), good.to_dict()
    bad = run_code("print(1 / 0)")
    assert bad.verdict == "failed" and "ZeroDivisionError" in bad.traceback_tail, bad.to_dict()


def test_a_right_answer_passes_its_checks_and_a_wrong_one_does_not():
    right = verify_candidate(Candidate(code=RIGHT, language="python"), tests=CHECKS)
    assert (right.tests_passed, right.tests_total, right.gate_failed) == (2, 2, ""), right.feedback
    wrong = verify_candidate(Candidate(code=WRONG, language="python"), tests=CHECKS)
    assert wrong.gate_failed == "tests" and wrong.score < right.score


def test_what_was_learned_is_kept_in_the_studios_own_folder(studio):
    where = studio.layout.code_fixes
    where.parent.mkdir(parents=True, exist_ok=True)
    BugMemory(where)
    assert where.is_file() and studio.layout.root in where.parents


def test_the_programs_own_way_to_run_a_file_is_pythons(tmp_path: Path):
    """What the finished app runs code with: it has no other Python to give it to."""
    (tmp_path / "beside.py").write_text("WORD = 'beside'\n", encoding="utf-8")
    main = tmp_path / "main.py"
    main.write_text("import sys\nfrom beside import WORD\n"
                    "print(__name__, WORD, sys.argv[1:])\nsys.exit(3)\n", encoding="utf-8")
    out = _python(str(main), "-n", "5")
    assert (out.returncode, out.stdout.strip()) == (3, "__main__ beside ['-n', '5']"), out.stderr
    main.write_text("raise ValueError('no')\n", encoding="utf-8")
    out = _python(str(main))
    assert out.returncode == 1 and "Traceback" in out.stderr and out.stderr.strip().endswith("ValueError: no")


def test_code_written_on_a_mac_may_read_the_whole_app_it_is_run_by(tmp_path, monkeypatch):
    """The app's Python files are beside its program's folder: from the home folder, no code started."""
    import os

    from eli_creation.coding import subprocess_sandbox as box

    monkeypatch.setenv("HOME", str(tmp_path))
    program = tmp_path / "Applications" / "ELI Creation Station.app" / "Contents" / "MacOS" / "eli-creation"
    program.parent.mkdir(parents=True)
    program.write_text("#!/bin/sh\n")
    program.chmod(0o755)
    if os.name != "nt":
        assert os.path.realpath(program.parents[1]) in box._executable_paths([str(program), "_python"])
