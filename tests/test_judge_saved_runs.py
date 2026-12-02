"""The saved-run judge script writes one qual row per case, keyed by run."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from scheduler_eval.runner import load_scenarios

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
spec = importlib.util.spec_from_file_location("judge_saved_runs", SCRIPTS / "judge_saved_runs.py")
jsr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jsr)


class FakeJudge:
    def __init__(self):
        self.calls = 0

    def evaluate(self, scenario_input, schedule, grader_report):
        self.calls += 1
        return {"good": self.calls % 2 == 1, "critique": "c", "scores": {}}


def test_rows_per_case_with_run_id():
    scenarios = {c.id: c for c in load_scenarios(jsr.SCENARIOS)}
    case = next(iter(scenarios.values()))
    sched = {"assignments": [{"meeting_id": m.id, "day": "Mon", "start_time": "09:00"}
                             for m in case.input.meetings]}
    run = {"cases": [
        {"case_id": case.id, "error": None, "raw_schedules": [sched], "report": {"hard_pass": 1.0}},
        {"case_id": "ghost", "error": None, "raw_schedules": [sched], "report": {}},
        {"case_id": case.id, "error": "boom", "raw_schedules": [], "report": {}},
    ]}
    rows = jsr.judge_run(run, "run_x", FakeJudge(), scenarios)
    assert len(rows) == 1
    r = rows[0]
    assert (r["run_id"], r["rater"], r["dimension"], r["source"], r["label"]) == \
        ("run_x", "llm_judge", "qual", "judge", "pass")
