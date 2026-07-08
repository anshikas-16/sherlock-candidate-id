# Design notes

## Why not trust metadata?

The brief's own examples — "MacBook Pro," nicknames, wrong names entered by interviewers — are all cases where metadata (display name, calendar record) actively disagrees with reality. A system that trusts metadata as ground truth will fail on exactly the cases the brief is testing for. So metadata signals (`name_similarity_signal`, `join_timing_signal`) are included but deliberately weighted low (weight 0.5–1.0) relative to behavioral signals (weight 2.5–3.5).

## Why weighted scoring + softmax instead of a Bayesian posterior?

A Bayesian belief-update model is a reasonable alternative design, but it requires calibrated **likelihood ratios** per signal — i.e., "this evidence is X times more likely if this person is the candidate than if they're not" — and without real historical interview data to fit those ratios against, they'd essentially be guesses. That undercuts the "principled" advantage Bayesian reasoning is supposed to provide.

Weighted scoring + softmax gives nearly the same practical behavior (a normalized probability distribution over participants that updates continuously) using weights that are directly interpretable and easy to justify by hand from the test scenarios, rather than probabilities that would need real data to calibrate correctly. It's the more honest choice for a prototype built without access to production interview data.

## Why is the LLM only used for explanation, not for the decision itself?

Three reasons:
1. **Latency.** An LLM call per confidence update would add real per-turn latency, and this needs to work in real time as the brief requires.
2. **Cost.** Calling an LLM on every transcript turn scales linearly with call volume and interview length — a purely local scoring function doesn't.
3. **Auditability.** If a candidate identification is wrong, "the LLM decided" is a much harder thing to debug and explain than "signal X fired at weight Y, contradicted by signal Z." Keeping the decision deterministic and the explanation generative gives the best of both: fast, testable decisions, and fluent, human-readable narration.

This is why `app/fusion.py` (decision) and `app/explain.py` (narration) are two separate modules with a clean interface between them.

## Why does an interviewer saying the candidate's name override stale metadata?

This is the signal that most directly answers "interviewer enters the wrong candidate name" and "candidate joins with an unclear name." Live conversation is a stronger, harder-to-fake signal than a one-time calendar entry — if an interviewer addresses someone by the candidate's first name and that person responds shortly after, that's real-time evidence that overrides a static, possibly-wrong metadata record. See `addressed_by_candidate_name_signal` in `app/signals.py`.

## Why is there a three-state confidence state machine instead of just a number?

Different downstream consumers care about different confidence levels. Fraud detectors probably shouldn't fully commit to analyzing a specific participant's video/audio at 35% confidence — but they might want to start warming up / pre-processing at LICKELY (40%+), and fully commit at CONFIRMED (75%+). Modeling this as states rather than a raw float is a product decision as much as a technical one: it gives whoever builds on top of this system clear, discrete integration points instead of having to invent their own thresholds.

Critically, the state can also move **down** — if a CONFIRMED participant goes silent and someone else starts answering questions, the system should be able to walk its confidence back rather than staying anchored to a stale decision. This directly satisfies "handle ambiguous situations" and "gracefully handle uncertainty" from the brief.

## Known simplification in the demo

Because the demo simulates meeting playback rather than connecting to a real platform, the `question_answer_role_signal` uses a lightweight keyword heuristic (question marks, "tell me about," "how," "what," etc.) rather than a trained classifier or an LLM call. This is called out explicitly, not hidden — see `docs/EVALUATION.md` → "Limitations" for the accuracy implications and what a production version would do differently.
