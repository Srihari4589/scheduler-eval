# Experiment log

One row per thing tried: what I did, what came out, what it means, what's next.

| Date | What I tried | What happened | Why / what it means | Next step |
|---|---|---|---|---|
| 2026-09-29 | Ran `scheduler-eval --provider fixture` (naive placement, no AI) | hard_pass_rate 0.0, many violations listed | Grader catches real mistakes, so it can fail | Run a real model |
| 2026-09-29 | Ran 3 scenarios on `gemini:gemini-3.5-flash-lite` | 0 errors, every score 1.0 | Too easy to be informative. Read the trace by hand: in `attendee_unavailable_midtask` the first schedule never put anything on Tuesday, so the correction changed nothing | Rebuild that scenario so turn 1 is forced onto Tuesday |
| 2026-09-29 | Forced Sam's meetings onto Tuesday with `fixed_day`, added `_lift_superseded_fixed_day` to the grader, 14 tests | 14 passed. Two more Gemini runs on the 3 scenarios: 0 errors, every score 1.0 again | The fixed-day rule is lifted when a correction supersedes it, so moving off Tuesday is no longer penalised | Add harder scenarios; check the grader can still fail |
| 2026-09-29 | Added negative control (`StubbornProvider` ignores every correction) plus a `correction_exercised` metric | Found: with the old grader, ignoring the correction still gave `hard_pass` 1.0 (the fixed_day rule was lifted, nothing replaced it) | A score can be perfect and measure nothing. Grader now adds a hard violation when an unavailable attendee is still booked that day | Keep the negative control in the test suite |
| 2026-09-29 | Added `remove_meeting_midtask` scenario | Found a second grader bug: the regression check still expected the cancelled meeting, so a correct agent scored `regression_score` 0 | Fixed in `runner.py`; the perfect-provider test now covers it | Run it on a real model |
| 2026-09-29 | Added `blocked_time_midtask` and `dense_week_add_big_meeting`, plus `--repeats N` | Tests only so far (21 passed). NOT yet run on Gemini | Need real runs to see whether the model can fail on the tighter scenarios | Run `scheduler-eval --provider gemini --model gemini-3.5-flash-lite --repeats 5` and record min/mean/max |
| 2026-10-20 | Added an OpenAI-compatible provider and judge (`openai_adapter.py`). Model id is passed in, never guessed | 6 offline tests with a fake client; 65 tests passing | Lets the mentor-provided GPT6 Luna model run through the same scenarios and graders | Run it on the real model |
| 2026-11-01 | `scheduler-eval --provider openai --repeats 5` on GPT6 Luna, twice (and one single run) | 0 errors. 66 cases in total, 65 with hard_pass 1.0. The one miss (single run): `board-prep` overlapped the Monday lunch block in `dense_week_add_big_meeting`. Both 5-repeat runs: every score 1.0 | Luna follows the hard rules. All-perfect scores also say these 6 scenarios are too easy to separate strong models | Add harder scenarios |
| 2026-11-01 | `evaluate_judge.py --judge openai` (30 probes: 25 bad, 5 good, grader verdict hidden) | precision 0.96, recall 0.96, false-positive 0.20 (1 of 5 good). Missed 1 of 4 `back_to_back`. Stubborn control: recall 0.00 | Luna catches blatant planted defects; it is weaker on the subtle one. Only 5 good probes, so the false-positive rate is rough | Compare with human labels |
| 2026-11-01 | Found a bug: run files were labeled with the default model name, not the model that ran | Fixed (`provider_label` uses the provider's resolved model). Re-ran; run files now say `openai:gpt-6-luna` | Results must name the model that really ran | none |
| 2026-11-30 | Found a bug: review-page labels were keyed 1..30, the exporter matched case ids, so no human rows were written | Fixed (labels keyed `run_id/case_id`, one file per run, round-trip test). Page now also saves labels in the browser | Would have silently dropped every human label | none |
| 2026-11-30 | Found a bug: `dimension_agreement.py` / `inter_rater.py` keyed cases by scenario name, so 5 repeats collapsed to 6 cases | Fixed (key is task, run_id, case_id). Table now shows n=30 | Agreement numbers were computed on mixed-up cases | none |
| 2026-11-30 | Labeled 30 Luna cases (5 runs x 6 scenarios) as good or bad: rater 1 (the author) and rater 2 (a friend, blind) | rater 1: 15 bad, 15 good. rater 2: 14 bad, 16 good. Raw agreement 19/30 = 63%, Cohen's kappa 0.27 (weak) | Raters disagree most on blocked-time cases (rater 1 good, rater 2 bad, 5 of 5) and add-meeting cases. The rubric does not say whether grouping related meetings or leaving a buffer wins | Revise `docs/WHAT_GOOD_MEANS.md`, then relabel |
| 2026-11-30 | `judge_saved_runs.py`: Luna as judge over the same 30 saved runs; compared with each human | Code grader flagged 0 of 15 (rater 1) and 0 of 14 (rater 2) bad cases. Luna judge flagged 1 of 15 and 1 of 14, precision 100%, raw agreement 53% and 57% | Both automatic evaluators miss most of what people mark bad. The grader only sees broken rules; the judge is lenient on subtle quality problems | Tune the judge prompt and retest; add more raters |

## Open questions
- Does `gemini-3.5-flash-lite` ever drop below 1.0 on the 6 scenarios, or are they still too easy?
- Is a second, weaker model available on the free tier, to check the grader separates good from bad?
- What does "a good schedule" mean beyond passing the hard rules? (half-page written definition still to do)

## Findings

- 2026-09-29: On `gemini-3.5-flash-lite`, 6 scenarios, two clean runs (errors: 0) gave identical scores: hard_pass_rate 1.0, avg_preference_score 0.9444, every correction metric 1.0, avg_correction_exercised 1.0.
- The only miss both times was in `dense_week_add_big_meeting`: `qa-triage` (prefer_before 10:00) was placed at exactly 10:00, first on Wed and then on Mon. Repeatable, so not random.
- Guess (untested): the model may read "before 10:00" as "by 10:00". Next test: reword the prompt to say strictly earlier than that time, and see whether the miss goes away.
- The `--repeats 3` run on this date was invalid: Gemini free-tier limit (429) errored most cases in runs 2 and 3, and the min/mean/max summary skipped them. Wait about 5 minutes between runs.

## Final results (2026-11-30)

- **Rules:** GPT6 Luna, 66 cases, 65 pass every hard rule. Gemini, 12 cases, 12 pass. The no-AI test agent passes 0 of 6.
- **Judge on planted defects:** Luna precision 0.96, recall 0.96, false-positive 0.20 (only 5 good probes). The stubborn control scores recall 0.00.
- **People:** two raters, 30 cases, raw agreement 63%, kappa 0.27.
- **Evaluators vs people:** the code grader flagged 0 of the cases people marked bad; the Luna judge flagged 1 of 15 and 1 of 14.
- **Caveats:** 30 cases from 6 easy scenarios; two raters; rater 1's labels followed suggestions from an AI assistant (Claude), so rater 2's labels are the independent ones; the user is simulated; the model's name appears in run files only after the 2026-11-01 fix.
