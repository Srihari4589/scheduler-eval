"""Run the LLM judge over runs that are already saved, and write its verdicts as label rows.

Usage:
    export OPENAI_API_KEY=...   OPENAI_MODEL=<exact model id>
    python scripts/judge_saved_runs.py artifacts/runs/<run>.json [more runs ...]

For each run it writes artifacts/labels/<run_id>.llm_judge.jsonl (one `qual` row per case) in
the shared label format, so `dimension_agreement.py` can compare the judge with human labels
of the SAME runs. The judge is shown the deterministic grader's report, as in `--judge`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from scheduler_eval.runner import _apply_correction_to_scenario, load_scenarios  # noqa: E402
from scheduler_eval.schemas import ScheduleOutput  # noqa: E402

LABELS_DIR = ROOT / "artifacts" / "labels"
SCENARIOS = ROOT / "data" / "scenarios.jsonl"


def judge_run(run: dict, run_id: str, judge, scenarios: dict) -> list[dict]:
    rows = []
    for c in run.get("cases", []):
        if c.get("error") or c["case_id"] not in scenarios:
            continue
        case = scenarios[c["case_id"]]
        final_input, _ = _apply_correction_to_scenario(case.input, case)
        schedule = ScheduleOutput.model_validate(c["raw_schedules"][-1])
        result = judge.evaluate(final_input, schedule, c["report"])
        rows.append({
            "task": "scheduler", "run_id": run_id, "case_id": c["case_id"],
            "rater": "llm_judge", "dimension": "qual",
            "label": "pass" if result["good"] else "fail",
            "note": str(result.get("critique", ""))[:300], "source": "judge",
        })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("runs", nargs="+", help="run files from artifacts/runs/")
    ap.add_argument("--model", default=None, help="exact judge model id (default: $OPENAI_MODEL)")
    args = ap.parse_args()

    from scheduler_eval.openai_adapter import OpenAIJudge

    judge = OpenAIJudge(model=args.model)
    scenarios = {c.id: c for c in load_scenarios(SCENARIOS)}
    LABELS_DIR.mkdir(parents=True, exist_ok=True)
    for path in args.runs:
        run_id = Path(path).stem
        rows = judge_run(json.loads(Path(path).read_text(encoding="utf-8")), run_id, judge, scenarios)
        out = LABELS_DIR / f"{run_id}.llm_judge.jsonl"
        out.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        bad = sum(r["label"] == "fail" for r in rows)
        print(f"{run_id}: {len(rows)} cases judged, {bad} judged BAD -> {out}")


if __name__ == "__main__":
    main()
