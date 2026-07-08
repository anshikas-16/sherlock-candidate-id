"""
Belief fusion engine.

Combines all weak signals into a single confidence distribution over
participants using weighted scoring + softmax normalization (see README
for why this was chosen over a Bayesian posterior for this prototype).

Also implements the confidence state machine (UNCERTAIN / LIKELY / CONFIRMED)
that governs how downstream fraud detectors would consume the output.
"""

import math
from dataclasses import dataclass, field

from app.signals import WEIGHTED_SIGNALS, SignalContext


UNCERTAIN, LIKELY, CONFIRMED = "UNCERTAIN", "LIKELY", "CONFIRMED"
LIKELY_THRESHOLD = 0.40
CONFIRMED_THRESHOLD = 0.75


def softmax(scores: dict) -> dict:
    if not scores:
        return {}
    max_score = max(scores.values())
    exp_scores = {p: math.exp(s - max_score) for p, s in scores.items()}
    total = sum(exp_scores.values()) or 1e-9
    return {p: v / total for p, v in exp_scores.items()}


@dataclass
class FusionResult:
    timestamp: float
    confidence: dict            # participant_id -> probability
    state: str                  # UNCERTAIN / LIKELY / CONFIRMED
    top_participant: str
    explanations: dict          # participant_id -> list[str] of firing signals


def compute_confidence(participants: list, ctx: SignalContext, timestamp: float) -> FusionResult:
    raw_scores = {}
    explanations = {p.participant_id: [] for p in participants}

    for p in participants:
        total = 0.0
        for weight, signal_fn in WEIGHTED_SIGNALS:
            score = signal_fn(p, ctx)
            total += weight * score
            if score > 0.5:
                explanations[p.participant_id].append(
                    f"{signal_fn.__name__.replace('_signal', '').replace('_', ' ')}: "
                    f"{score:.2f} (weight {weight})"
                )
        raw_scores[p.participant_id] = total

    confidence = softmax(raw_scores)
    top_id = max(confidence, key=confidence.get)
    top_conf = confidence[top_id]

    if top_conf >= CONFIRMED_THRESHOLD:
        state = CONFIRMED
    elif top_conf >= LIKELY_THRESHOLD:
        state = LIKELY
    else:
        state = UNCERTAIN

    return FusionResult(
        timestamp=timestamp,
        confidence=confidence,
        state=state,
        top_participant=top_id,
        explanations=explanations,
    )


def run_scenario(scenario) -> list:
    """
    Replays a scenario chronologically, recomputing confidence after every
    new utterance -- this is what makes the system 'continuously update
    confidence in real time' rather than making a single one-shot decision.

    Returns a list[FusionResult], one per timestep.
    """
    results = []
    current_names = {p.participant_id: p.display_name for p in scenario.participants}
    sorted_events = sorted(scenario.transcript, key=lambda u: u.timestamp)

    for i, utterance in enumerate(sorted_events):
        now = utterance.timestamp

        # apply any rename events that have happened by "now"
        for rename_time, (pid, new_name) in scenario.rename_events.items():
            if rename_time <= now:
                current_names[pid] = new_name

        utterances_so_far = sorted_events[: i + 1]

        # only consider participants who have joined by "now"
        active_participants = [p for p in scenario.participants if p.join_time <= now]

        ctx = SignalContext(
            all_participants=scenario.participants,
            utterances_so_far=utterances_so_far,
            candidate_name=scenario.candidate_name,
            scheduled_start_offset=scenario.scheduled_start_offset,
            interviewer_names=scenario.interviewer_names,
            current_display_names=current_names,
        )

        result = compute_confidence(active_participants, ctx, timestamp=now)
        results.append(result)

    return results
