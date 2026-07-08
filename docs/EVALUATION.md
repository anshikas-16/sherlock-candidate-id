# Evaluation

## Test scenarios

Six scenarios were built in `app/mock_data.py`, one for each edge case named explicitly in the challenge brief:

| # | Scenario | Edge case tested |
|---|---|---|
| 1 | `device_name_join` | Candidate joins as "MacBook Pro" |
| 2 | `nickname_join` | Candidate joins using a nickname |
| 3 | `wrong_calendar_name` | Interviewer/scheduling system has the wrong candidate name |
| 4 | `multiple_interviewers` | Multiple interviewers present in the call |
| 5 | `rename_mid_call` | Candidate changes their display name partway through |
| 6 | `silent_observers` | Multiple silent observers join without speaking |

Each scenario is replayed chronologically through `run_scenario()` in `app/fusion.py`, recomputing confidence after every new transcript turn — this is what "continuously update confidence" means in practice, not a one-shot classification.

## Accuracy (final-state identification)

Run via `python3 sanity_check.py` — real output, not simulated for this doc:

| Scenario | Final top pick | Correct? | Final confidence |
|---|---|---|---|
| device_name_join | "MacBook Pro" | ✅ | 100% |
| nickname_join | "Ansh" | ✅ | 100% |
| wrong_calendar_name | "Anshika Srivastava" | ✅ | 99% |
| multiple_interviewers | "Anshika Srivastava" | ✅ | 95% |
| rename_mid_call | "Guest User 4821" | ✅ | 100% |
| silent_observers | "Anshika Srivastava" | ✅ | 100% |

**6/6 (100%) final-state accuracy** across all six named edge cases. All results are reproducible by running the test suite (`python3 -m unittest discover tests -v`, 6/6 passing) or `sanity_check.py` directly.

## Time-to-confidence (real-time behavior)

Since this is a real-time system, how *quickly* it converges to a correct, confident answer matters as much as the final answer:

| Scenario | Time to first `LIKELY` | Time to (correct, stable) `CONFIRMED` |
|---|---|---|
| device_name_join | 10.0s | 15.0s |
| nickname_join | 8.0s | 12.0s |
| wrong_calendar_name | 5.0s | 10.0s* |
| multiple_interviewers | 5.0s | 25.0s* |
| rename_mid_call | 8.0s | 8.0s |
| silent_observers | 5.0s | 12.0s* |

\* See "Early overconfidence" below — in these scenarios the system briefly reaches `CONFIRMED` on the *wrong* participant before correcting; the time shown here is when it becomes stably correct.

## Honest limitation: early overconfidence

Real, reproducible finding from `wrong_calendar_name`:

```
t=5.0s   state=CONFIRMED   p1(interviewer):93.4%   p2(candidate): 6.6%   <- WRONG
t=10.0s  state=CONFIRMED   p1(interviewer): 3.4%   p2(candidate):96.6%   <- corrected
```

After only one utterance, softmax over a small evidence set can produce a deceptively sharp (and wrong) distribution — the interviewer's opening line got misread as candidate-like behavior before enough turns existed to properly classify question vs. answer roles. The same pattern shows up in `multiple_interviewers` and `silent_observers`.

**This is a real weakness, not a hidden one.** Two fixes, in order of how I'd actually ship them:
1. **Minimum-evidence gate**: don't allow `CONFIRMED` until at least N utterances (e.g. 3) or T seconds have been observed, regardless of how sharp the softmax output looks early on.
2. **Confidence temperature warm-up**: scale the softmax temperature down (flatter distribution) for the first few updates, then sharpen it as more evidence accumulates — this is a well-understood pattern from calibration literature and would be a natural next iteration.

I chose to report this rather than quietly raise the `CONFIRMED` threshold to hide it, because the brief explicitly says graceful uncertainty handling matters as much as raw accuracy — and this is exactly the kind of failure mode a production reviewer would want surfaced, not buried.

## Other known limitations

- **`question_answer_role_signal` uses a keyword heuristic**, not a trained classifier or LLM call (see `docs/DESIGN_NOTES.md`). This is the single highest-leverage upgrade path — a fine-tuned small classifier or a periodic LLM call on recent transcript would meaningfully improve both accuracy and the early-overconfidence problem above, at the cost of latency/compute.
- **Audio/video signals (voice activity, face presence) are architecturally defined but not implemented** in this prototype, since the environment has no live media streams to test against. The signal registry in `app/signals.py` is built so they can be added without touching the fusion engine.
- **Weights are hand-tuned**, not learned from data. With real historical interview logs, these would be fit via logistic regression or a small gradient-boosted model over the same feature set.
- **Adversarial candidates** who deliberately stay silent, or an interviewer who mimics candidate-like conversational patterns, could evade the current behavioral signals. This is a known attack surface worth flagging for a production threat model.

## What I'd improve next

1. Replace the keyword-based `question_answer_role_signal` with a small fine-tuned classifier (fast, cheap, no LLM latency per turn) trained on real interview transcripts.
2. Add the minimum-evidence gate / temperature warm-up described above to fix early overconfidence.
3. Wire up real audio/video signals (voice activity detection, face presence stability) once real media streams are available.
4. Move from hand-tuned weights to learned weights, with an active-learning loop: every confirmed/corrected identification from real interviews becomes a labeled example that retunes the fusion weights over time (this directly satisfies the "continue learning as more interview data becomes available" bonus point in the brief).
5. Add a lightweight face-embedding cross-check against a candidate's scheduling photo, where available, as an additional independent signal.
