# Sherlock — real-time interview candidate identification

A prototype that identifies the interview candidate in a live meeting by combining several weak, individually unreliable signals — metadata, conversational behavior, and live meta-reasoning — into a single, continuously-updating, explainable confidence score.

> Built for the Sherlock AI Internship take-home challenge.

## The core idea

Candidate identification cannot rely on any single source of truth. Display names get set to device names. Calendar invites contain typos. Candidates use nicknames. The prompt's own examples make this explicit.

So instead of one rule, this system runs a set of independent "weak signal" modules (name similarity, self-introduction detection, question/answer role classification, live name-override detection, etc.), each scoring every participant from 0 to 1. Those scores are combined with hand-tuned weights and passed through a **softmax** to produce a clean confidence distribution across all participants. A simple state machine (`UNCERTAIN → LIKELY → CONFIRMED`) governs how that confidence should be consumed downstream, and every decision comes with a plain-language explanation of the evidence behind it.

Full write-up of the reasoning behind this design: see [`docs/DESIGN_NOTES.md`](docs/DESIGN_NOTES.md).

## Architecture

See [`docs/architecture.svg`](docs/architecture.svg) for the full diagram.

```
Input sources (participant events, audio/video, transcript, metadata)
        │
        ▼
Signal extraction layer (independent weak-evidence modules)
        │
        ▼
Weighted fusion engine (weighted sum → softmax)
        │
        ▼
Confidence state machine (UNCERTAIN / LIKELY / CONFIRMED)
        │
        ▼
Output: participant ID + confidence + explanation
```

## Project structure

```
sherlock-candidate-id/
├── app/
│   ├── mock_data.py     # 6 simulated meeting scenarios (one per edge case)
│   ├── signals.py       # weak signal extraction modules
│   ├── fusion.py        # weighted scoring + softmax + state machine
│   └── explain.py       # natural-language explanation narrator
├── tests/
│   └── test_fusion.py   # unit tests for the fusion engine
├── templates/index.html # live dashboard UI
├── static/style.css
├── docs/
│   ├── architecture.svg
│   ├── DESIGN_NOTES.md
│   └── EVALUATION.md
├── server.py             # Flask + SocketIO app (the working demo)
├── sanity_check.py       # CLI script to run all scenarios and print results
└── requirements.txt
```

## Setup instructions

Requires Python 3.10+.

```bash
git clone <this-repo-url>
cd sherlock-candidate-id
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Run the CLI sanity check (fastest way to see it work)

```bash
python3 sanity_check.py
```

This replays all 6 scenarios and prints the confidence evolving over time for each participant, plus the final explanation.

### Run the live dashboard demo

```bash
python3 server.py
```

Then open **http://localhost:5050** in your browser. Pick a scenario from the dropdown and click **Run Scenario** — confidence bars update live as the mock meeting "plays back," exactly as they would during a real interview.

### Run the tests

```bash
python3 -m unittest discover tests -v
```

## Assumptions

This is a time-boxed prototype, so a few scoping decisions were made deliberately (see [`docs/DESIGN_NOTES.md`](docs/DESIGN_NOTES.md) for the full reasoning):

1. **No real Google Meet / Zoom / Teams integration.** Building real platform SDK integrations would consume the entire timeline on auth and infrastructure rather than on the actual identification intelligence. Instead, `app/mock_data.py` simulates realistic meeting sessions (participants, join/leave/rename events, and a timestamped, speaker-attributed transcript) that exercise every edge case named in the brief.
2. **Transcript-based signals are fully implemented and real.** Audio/video-based signals (voice activity, face presence) are architecturally defined in the design but not implemented in this prototype, since they require live media streams this environment doesn't have. The signal registry (`app/signals.py`) is built so they can be dropped in without touching the fusion engine.
3. **The explanation narrator is template-based, not an LLM call**, so the prototype runs with zero external dependencies or API keys. In production this would be a single small LLM call (e.g. Claude) that takes the same structured evidence list — the interface is already designed for that swap (see `app/explain.py`).
4. **Weights in the fusion engine are hand-tuned**, not learned. With real historical interview data, these would be fit via logistic regression or a small gradient-boosted model on the same feature set — the architecture doesn't change, just how the weights are set (see `docs/EVALUATION.md` → "What I'd improve next").

## Evaluation

See [`docs/EVALUATION.md`](docs/EVALUATION.md) for test scenarios, accuracy results, and known limitations.
