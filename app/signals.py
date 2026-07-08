"""
Signal extraction layer.

Each function below is an independent, weak evidence source. Every function
takes (participant, context) and returns a float in [0, 1] representing how
strongly that piece of evidence points to this participant being the
candidate. 0 = no evidence either way, 1 = very strong evidence.

Design principle (see README): NONE of these signals is trusted alone.
Metadata signals are intentionally weighted lower than behavioral signals,
because the challenge brief's own edge cases (wrong name, nickname, device
name) show metadata is unreliable / adversarial.
"""

import re
import difflib
from dataclasses import dataclass


INTRO_PATTERNS = [
    r"\bi'?m\s+[a-z]+",
    r"\bmy name is\b",
    r"\bi am\s+[a-z]+",
    r"\bthis is\s+[a-z]+\s+speaking\b",
]

FIRST_PERSON_WORDS = {"i", "i'm", "i've", "i'll", "my", "me", "myself"}

QUESTION_MARKERS = ("?", "tell me", "walk me through", "can you", "what", "how", "why", "describe")


@dataclass
class SignalContext:
    """Everything a signal function might need, bundled together."""
    all_participants: list          # list[Participant]
    utterances_so_far: list         # list[Utterance], up to "now"
    candidate_name: str
    scheduled_start_offset: float
    interviewer_names: list
    current_display_names: dict     # participant_id -> current display name (after renames)


def _participant_utterances(pid: str, ctx: SignalContext):
    return [u for u in ctx.utterances_so_far if u.speaker_id == pid]


# ---------------------------------------------------------------------------
# A. Metadata signals (weak -- see README for why these are weighted low)
# ---------------------------------------------------------------------------

def name_similarity_signal(participant, ctx: SignalContext) -> float:
    """Fuzzy match between current display name and candidate's calendar name."""
    current_name = ctx.current_display_names.get(participant.participant_id, participant.display_name)
    ratio = difflib.SequenceMatcher(None, current_name.lower(), ctx.candidate_name.lower()).ratio()
    return ratio


def join_timing_signal(participant, ctx: SignalContext) -> float:
    """Participants who join close to the scheduled start get a small boost."""
    delta = abs(participant.join_time - ctx.scheduled_start_offset)
    if delta <= 30:
        return 0.6
    if delta <= 90:
        return 0.3
    return 0.0


def not_known_interviewer_signal(participant, ctx: SignalContext) -> float:
    """Participants whose (current) display name does NOT match a known interviewer
    get a small boost -- candidates are, by definition, not on the interviewer list."""
    current_name = ctx.current_display_names.get(participant.participant_id, participant.display_name)
    for interviewer in ctx.interviewer_names:
        if difflib.SequenceMatcher(None, current_name.lower(), interviewer.lower()).ratio() > 0.75:
            return 0.0  # looks like a known interviewer -- no boost
    return 0.4


# ---------------------------------------------------------------------------
# B. Behavioral / conversational signals (strong -- weighted highest)
# ---------------------------------------------------------------------------

def self_introduction_signal(participant, ctx: SignalContext) -> float:
    """Detects self-introduction phrases in this participant's own utterances."""
    text = " ".join(u.text.lower() for u in _participant_utterances(participant.participant_id, ctx))
    for pattern in INTRO_PATTERNS:
        if re.search(pattern, text):
            return 0.95
    return 0.0


def question_answer_role_signal(participant, ctx: SignalContext) -> float:
    """
    Classifies each utterance as a 'question' (interviewer-like) or 'answer'
    (candidate-like) turn using lightweight heuristics, then scores the
    participant by how strongly their turns skew towards 'answering'.

    In production this heuristic would be replaced by an LLM call or a small
    fine-tuned classifier for higher accuracy (see EVALUATION.md).
    """
    own = _participant_utterances(participant.participant_id, ctx)
    if not own:
        return 0.0

    question_turns = 0
    for u in own:
        lowered = u.text.lower()
        if any(marker in lowered for marker in QUESTION_MARKERS):
            question_turns += 1

    answer_ratio = 1 - (question_turns / len(own))
    return answer_ratio


def first_person_narrative_signal(participant, ctx: SignalContext) -> float:
    """Measures density of first-person self-referential language."""
    own = _participant_utterances(participant.participant_id, ctx)
    if not own:
        return 0.0
    words = " ".join(u.text.lower() for u in own).split()
    if not words:
        return 0.0
    fp_count = sum(1 for w in words if w.strip(".,!?") in FIRST_PERSON_WORDS)
    density = fp_count / len(words)
    return min(density * 6, 1.0)  # scale up, density is naturally small


# ---------------------------------------------------------------------------
# C. Meta-reasoning signals (handle "wrong name" / live-conversation override)
# ---------------------------------------------------------------------------

def addressed_by_candidate_name_signal(participant, ctx: SignalContext) -> float:
    """
    If ANOTHER participant addresses this participant using the candidate's
    first name, and this participant then speaks shortly after, that's strong
    live evidence -- it lets real conversation override stale/wrong metadata.
    """
    first_name = ctx.candidate_name.split()[0].lower()
    own_times = [u.timestamp for u in _participant_utterances(participant.participant_id, ctx)]
    if not own_times:
        return 0.0

    for u in ctx.utterances_so_far:
        if u.speaker_id == participant.participant_id:
            continue
        if first_name in u.text.lower():
            # was this participant's next utterance shortly after being addressed?
            later = [t for t in own_times if t > u.timestamp]
            if later and (later[0] - u.timestamp) < 30:
                return 0.9
    return 0.0


# Weighted signal registry: (weight, function)
WEIGHTED_SIGNALS = [
    (1.0, name_similarity_signal),
    (0.5, join_timing_signal),
    (0.5, not_known_interviewer_signal),
    (3.0, self_introduction_signal),
    (3.5, question_answer_role_signal),
    (2.5, first_person_narrative_signal),
    (2.5, addressed_by_candidate_name_signal),
]
