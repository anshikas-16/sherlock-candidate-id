# Demo video script (target: 7-8 minutes)

Record your screen with `python3 server.py` running in one terminal tab and the dashboard open in your browser. Use a simple screen recorder (OBS, or even Zoom's own "record yourself" feature works fine).

---

### 1. Problem framing (0:00 - 1:00)

**Say:**
> "Sherlock needs to know which meeting participant is the candidate, in real time, so fraud detectors analyze the right person. But you can't trust metadata — candidates join as 'MacBook Pro,' use nicknames, or get the wrong name entered by an interviewer. I treated this as an evidence-fusion-under-uncertainty problem: combine several individually weak, unreliable signals into one confident, explainable answer that updates continuously."

Show the architecture diagram (`docs/architecture.svg`) on screen while you say this.

### 2. Architecture walkthrough (1:00 - 3:00)

**Say, pointing at each layer of the diagram:**
> "Four input sources feed a signal extraction layer — independent modules for metadata, behavioral, and meta-reasoning signals, each scoring every participant from 0 to 1. I deliberately weight metadata low, because the brief's own examples show it's adversarial. Behavioral signals — like who's asking questions versus answering them — are weighted highest, because they're hard to fake.

> Those scores feed a weighted fusion engine that runs a softmax to turn them into a clean confidence distribution across participants. On top sits a three-state machine — uncertain, likely, confirmed — which is really a product decision: downstream fraud detectors shouldn't fully commit at 35% confidence, but they can start warming up at 40%, and fully commit past 75%. Crucially, this state can also move *down* if new evidence contradicts an earlier decision.

> Every decision produces a structured evidence log, which a narrator module turns into a plain-English explanation — the math decides, the explanation just narrates, so debugging a wrong call is straightforward."

### 3. Live demo (3:00 - 6:00)

Run 3 scenarios live, narrating as they play:

**Scenario 1 — `device_name_join`** (the "MacBook Pro" case):
> "Watch the confidence bars. At first it's uncertain between the two participants. As soon as 'MacBook Pro' says 'Hi, I'm Anshika,' the self-introduction signal fires, and confidence jumps to confirmed within seconds — even though the display name gives zero useful information."

**Scenario 3 — `wrong_calendar_name`**:
> "Here's an interesting one — I'll be upfront about a real limitation I found while testing this. At t=5 seconds, the system briefly locks onto the *wrong* participant, the interviewer, with 93% confidence — one utterance just isn't enough evidence yet. But by t=10 seconds, once the actual candidate starts answering questions, it corrects itself to 96% confidence on the right person. I think surfacing this honestly is more valuable than hiding it — it's a real calibration issue with a known fix, which I cover in the evaluation doc."

**Scenario 4 — `multiple_interviewers`**:
> "With two interviewers and one candidate, the system correctly isolates the candidate even though there are more 'wrong' participants than 'right' ones to get confused by."

### 4. Trade-offs (6:00 - 7:00)

**Say:**
> "A few deliberate trade-offs. First, I used weighted scoring with softmax instead of a full Bayesian belief update — Bayesian requires calibrated likelihood ratios that I'd essentially have to guess without real interview data, so I chose something I could actually justify and test correctly under time pressure. Second, I simulated the meeting environment instead of building real Zoom, Meet, or Teams integrations — that would have eaten the whole timeline on auth and SDK work instead of on the actual identification logic. Third, the question-answering role classifier is a keyword heuristic right now, not a trained model — that's the single highest-leverage upgrade path I identified."

### 5. What I'd improve next (7:00 - 8:00)

**Say:**
> "Three things, in priority order: replace the keyword heuristic with a small fine-tuned classifier for better accuracy without LLM latency; add a minimum-evidence gate so the system can't hit 'confirmed' before it's actually seen enough turns, which fixes the early-overconfidence issue I showed earlier; and move from hand-tuned signal weights to weights learned from real interview outcomes over time, so the system actually improves as Sherlock collects more data — which also happens to be one of the bonus points in the brief."

**Close:**
> "Thanks for the challenge — repo, README, and full evaluation writeup are linked below."

---

## Recording checklist
- [ ] Screen recording software tested (audio + screen both capturing)
- [ ] `server.py` running, dashboard loaded at localhost:5050 before you hit record
- [ ] Architecture diagram open in a second tab/window ready to screen-share
- [ ] Run through all 3 demo scenarios once *before* recording so timing feels natural
- [ ] Keep total length under 10 minutes — trim the trade-offs section first if you're running long, it's the most compressible part
