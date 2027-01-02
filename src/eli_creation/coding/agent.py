# Reused from ELI_v3.0: eli/coding/agent.py @ dccbb60052. Do not edit here: change it in ELI_v3.0 and run scripts/sync_reused.py.
"""The coding agent. solve(task) plans, writes a first implementation, writes tests for it, then searches for a
better one (every candidate is run, failures are looked up in the bug memory and fixes recorded), and returns the best
verified candidate with how it was found. It reaches the model through `generate`, ELI's local inference broker
unless another is given.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from eli_creation.coding.budget import Deadline, DEFAULT_SOLVE_BUDGET_S, why_stopped
from eli_creation.coding.planner import plan_task, implement
from eli_creation.coding.verification import Candidate, verify_candidate, synthesize_tests, critique_candidate
from eli_creation.coding.search import tree_search, SearchResult
from eli_creation.coding.bug_memory import BugMemory, get_bug_memory
from eli_creation.coding.watch import stage, watched
from logging import getLogger as get_logger

log = get_logger(__name__)

GenerateFn = Callable[..., str]


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "") or default)
    except Exception:
        return default


@dataclass
class CodeResult:
    ok: bool
    solved: bool
    code: str
    language: str
    score: float
    plan: Dict[str, Any]
    tests: str
    search: Dict[str, Any]
    bug_class: Optional[str]
    message: str
    patch: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        out = {
            "ok": self.ok, "solved": self.solved, "code": self.code,
            "language": self.language, "score": round(self.score, 3),
            "plan": self.plan, "search": self.search, "bug_class": self.bug_class,
            "message": self.message,
        }
        if self.patch is not None:
            out["patch"] = self.patch
        return out


class CodeAgent:
    def __init__(self, generate: Optional[GenerateFn] = None,
                 bug_memory: Optional[BugMemory] = None):
        self.generate = generate
        try:
            self.bug_memory = bug_memory or get_bug_memory()
        except Exception:
            self.bug_memory = None

    def solve(self, task: str, *, language: str = "python", use_tests: bool = True,
              beam: Optional[int] = None, max_iterations: Optional[int] = None,
              run_timeout: float = 20.0, target_score: float = 0.95,
              use_dag: Optional[bool] = None,
              deadline: "Deadline | float | None" = None,
              target_file: "str | os.PathLike | None" = None) -> CodeResult:
        """`run_timeout` is the sandbox subprocess timeout for one candidate run; `deadline` is the
        wall-clock budget shared by the DAG, tree search and critique passes.

        Solving never writes ELI's source. With `target_file`, the result carries the change as a
        proposal (`patch`, never applied here)."""
        if not (task or "").strip():
            return CodeResult(False, False, "", language, 0.0, {}, "", {}, None,
                              "empty task")
        deadline = Deadline.coerce(
            deadline if deadline is not None else DEFAULT_SOLVE_BUDGET_S, label="solve")
        if use_dag is None:
            use_dag = os.environ.get("ELI_CODING_DAG", "1").strip().lower() not in ("0", "false", "no", "off")
        dag_cr = None
        if use_dag and language == "python":
            dag_cr = self._try_dag_solve(task, use_tests=use_tests, run_timeout=run_timeout,
                                         target_score=target_score, deadline=deadline)
            if dag_cr is not None and (dag_cr.solved or deadline.expired()):
                return dag_cr
        return self._solve_single(task, language=language, use_tests=use_tests, beam=beam,
                                   max_iterations=max_iterations, run_timeout=run_timeout,
                                   target_score=target_score, deadline=deadline,
                                   target_file=target_file, joined=dag_cr)

    def _try_dag_solve(self, task: str, *, use_tests: bool, run_timeout: float,
                       target_score: float,
                       deadline: Optional[Deadline] = None) -> Optional[CodeResult]:
        """Split the task into a subtask DAG, solve the nodes in order and verify the joined module. None when the
        task is one node."""
        deadline = Deadline.coerce(deadline, label="dag_solve")
        try:
            from eli_creation.coding.plan_graph import solve_dag
            from eli_creation.coding.verification import Candidate, verify_candidate
            def _node_solver(node_task: str):
                return self._solve_single(node_task, language="python", use_tests=False,
                                          beam=2, max_iterations=2, run_timeout=run_timeout,
                                          target_score=target_score, deadline=deadline)
            dag_res = solve_dag(task, self.generate, language="python",
                                single_solver=_node_solver, deadline=deadline)
            if dag_res is None or not dag_res.combined_code.strip():
                return None
            cand = Candidate(code=dag_res.combined_code, language="python", origin="dag")
            stage("Testing the parts together")
            tests = synthesize_tests(task, dag_res.combined_code, self.generate) if use_tests else ""
            verify_candidate(cand, tests=tests or None, run_timeout=run_timeout)
            if cand.syntax_ok is False:
                log.debug("[CODE_AGENT] DAG composition failed syntax; falling back to single-shot")
                return None
            return CodeResult(
                ok=bool(cand.code.strip()), solved=cand.score >= target_score, code=cand.code,
                language="python", score=cand.score,
                plan={"approach": "subtask DAG", "steps": dag_res.order},
                tests=tests, search={"mode": "dag", **dag_res.to_dict(), "best": cand.summary()},
                bug_class=(cand.diagnosis.bug_class.value if cand.diagnosis else None),
                message=f"DAG solve over {len(dag_res.order)} nodes (score {cand.score:.2f})",
            )
        except Exception as exc:
            log.debug(f"[CODE_AGENT] DAG solve failed, using single-shot: {exc}")
            return None

    def _solve_single(self, task: str, *, language: str = "python", use_tests: bool = True,
                      beam: Optional[int] = None, max_iterations: Optional[int] = None,
                      run_timeout: float = 20.0, target_score: float = 0.95,
                      deadline: Optional[Deadline] = None,
                      target_file: "str | os.PathLike | None" = None,
                      joined: Optional[CodeResult] = None) -> CodeResult:
        """`joined`: the parts put together, short of the target: the search starts from it, under its tests."""
        beam = beam if beam is not None else _env_int("ELI_CODING_BEAM", 3)
        max_iterations = (max_iterations if max_iterations is not None
                          else _env_int("ELI_CODING_MAX_ITERS", 6))
        deadline = Deadline.coerce(deadline, label="solve_single")

        def _aborted(at: str) -> CodeResult:
            if joined:
                return joined
            return CodeResult(False, False, "", language, 0.0, {}, "", {}, None,
                              f"halted at {at}: {why_stopped()}")

        ctx = ""

        if deadline.check("plan"):
            return _aborted("plan")
        stage("Making a plan")
        plan = plan_task(task, self.generate, language=language, context=ctx)

        if deadline.check("seed"):
            return _aborted("seed")
        seed_code = joined.code if joined else implement(
            task, plan, self.generate, language=language, context=ctx, temperature=0.2)

        tests = joined.tests if joined else ""
        if use_tests and not tests and language == "python" and seed_code.strip() and not deadline.check("tests"):
            stage("Writing tests for it")
            tests = synthesize_tests(task, seed_code, self.generate)

        result: SearchResult = tree_search(
            task, self.generate, plan=plan, language=language, tests=tests or None,
            beam=beam, max_iterations=max_iterations, target_score=target_score,
            run_timeout=run_timeout, bug_memory=self.bug_memory, context=ctx,
            deadline=deadline, start=(seed_code,),
        )
        best = result.best
        solved = result.solved

        if (best.code.strip() and self.generate is not None
                and _env_int("ELI_CODING_CRITIQUE", 1)
                and not deadline.check("critique")):
            try:
                stage("Reading it through for mistakes")
                issues = critique_candidate(task, best.code, self.generate,
                                            language=language, context=ctx)
                if issues and not deadline.check("critique_refine"):
                    refined = implement(task, plan, self.generate, language=language,
                                        context=ctx, prior_code=best.code,
                                        feedback="self-review found issues — fix these:\n" + issues)
                    rc = Candidate(code=refined, language=language, origin="critique")
                    verify_candidate(rc, tests=tests or None, run_timeout=run_timeout)
                    if rc.code.strip() and rc.score >= best.score:
                        best = rc
                        solved = best.score >= target_score
            except Exception as _crit_e:
                log.debug(f"[CODE_AGENT] critique pass skipped: {_crit_e}")

        msg = (f"solved (score {best.score:.2f})" if solved
               else f"best effort (score {best.score:.2f}, gate: {best.gate_failed or 'none'})")

        patch_result: Optional[Dict[str, Any]] = None
        return CodeResult(
            ok=bool(best.code.strip()), solved=solved, code=best.code,
            language=language, score=best.score, plan={"approach": plan.approach, "steps": plan.steps},
            tests=tests, search=result.to_dict(),
            bug_class=(best.diagnosis.bug_class.value if best.diagnosis else None),
            message=msg, patch=patch_result,
        )


def solve(task: str, **kwargs) -> Dict[str, Any]:
    """Run the default agent and return a plain dict."""
    return CodeAgent().solve(task, **kwargs).to_dict()
