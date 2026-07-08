"""
Mock meeting data generator.

Since building real Google Meet / Zoom / Teams integrations is out of scope
for a time-boxed prototype (see README -> Assumptions), this module simulates
realistic meeting sessions: participants, join/leave/rename events, and a
speaker-attributed transcript with timestamps.

Each scenario below is designed to stress-test ONE specific edge case called
out explicitly in the challenge brief.
"""

from dataclasses import dataclass, field


@dataclass
class Participant:
    participant_id: str
    display_name: str
    join_time: float  # seconds from meeting start


@dataclass
class Utterance:
    timestamp: float
    speaker_id: str
    text: str


@dataclass
class Scenario:
    name: str
    description: str
    scheduled_start_offset: float  # calendar invite start time, relative to t=0
    candidate_name: str
    candidate_email: str
    interviewer_names: list
    participants: list  # list[Participant]
    transcript: list  # list[Utterance], chronological
    rename_events: dict = field(default_factory=dict)  # {time: (participant_id, new_name)}


# ---------------------------------------------------------------------------
# Scenario 1: Candidate joins under a hardware/device name ("MacBook Pro")
# ---------------------------------------------------------------------------
SCENARIO_1_DEVICE_NAME = Scenario(
    name="device_name_join",
    description="Candidate joins the call with their laptop's default device name instead of their own name.",
    scheduled_start_offset=0.0,
    candidate_name="Anshika Srivastava",
    candidate_email="anshika@example.com",
    interviewer_names=["Priya Sharma"],
    participants=[
        Participant("p1", "Priya Sharma", join_time=-30.0),
        Participant("p2", "MacBook Pro", join_time=5.0),
    ],
    transcript=[
        Utterance(10.0, "p1", "Hi, thanks for joining. Can you start by introducing yourself?"),
        Utterance(15.0, "p2", "Sure, hi! I'm Anshika, I'm a final year CS student focused on ML."),
        Utterance(40.0, "p1", "Great. Walk me through a project you're proud of."),
        Utterance(45.0, "p2", "I built an emotion recognition system combining vision, speech and text models."),
        Utterance(90.0, "p1", "Nice, what was the hardest part of that build?"),
        Utterance(95.0, "p2", "Definitely the environment setup, I hit a few dependency conflicts."),
    ],
)

# ---------------------------------------------------------------------------
# Scenario 2: Candidate joins using a nickname, not their legal/calendar name
# ---------------------------------------------------------------------------
SCENARIO_2_NICKNAME = Scenario(
    name="nickname_join",
    description="Candidate joins using a casual nickname that doesn't match the calendar invite name.",
    scheduled_start_offset=0.0,
    candidate_name="Anshika Srivastava",
    candidate_email="anshika@example.com",
    interviewer_names=["Rohan Mehta"],
    participants=[
        Participant("p1", "Rohan Mehta", join_time=-60.0),
        Participant("p2", "Ansh", join_time=2.0),
    ],
    transcript=[
        Utterance(8.0, "p1", "Good morning! Ready to get started?"),
        Utterance(12.0, "p2", "Yes, good morning, I'm ready."),
        Utterance(20.0, "p1", "Tell me a bit about your background."),
        Utterance(25.0, "p2", "I'm currently in my final year, I've been building ML projects, mostly in Python."),
        Utterance(60.0, "p1", "What's your experience with model deployment?"),
        Utterance(65.0, "p2", "I've deployed a couple of models on Hugging Face Spaces."),
    ],
)

# ---------------------------------------------------------------------------
# Scenario 3: Interviewer enters the wrong candidate name in the scheduling tool
# ---------------------------------------------------------------------------
SCENARIO_3_WRONG_NAME = Scenario(
    name="wrong_calendar_name",
    description="The name on the calendar invite is simply wrong (typo / mismatched candidate record).",
    scheduled_start_offset=0.0,
    candidate_name="Ankita Srivastava",  # WRONG on purpose -- real candidate is "Anshika"
    candidate_email="wrong-email@example.com",
    interviewer_names=["Karan Verma"],
    participants=[
        Participant("p1", "Karan Verma", join_time=-45.0),
        Participant("p2", "Anshika Srivastava", join_time=0.0),
    ],
    transcript=[
        Utterance(5.0, "p1", "Hi Anshika, thanks for making the time today."),
        Utterance(10.0, "p2", "Of course, thanks for having me."),
        Utterance(30.0, "p1", "Let's start with a coding problem, are you comfortable with Python?"),
        Utterance(35.0, "p2", "Yes, Python is my primary language."),
    ],
)

# ---------------------------------------------------------------------------
# Scenario 4: Multiple interviewers present in the same call
# ---------------------------------------------------------------------------
SCENARIO_4_MULTI_INTERVIEWER = Scenario(
    name="multiple_interviewers",
    description="Two interviewers are present alongside the candidate.",
    scheduled_start_offset=0.0,
    candidate_name="Anshika Srivastava",
    candidate_email="anshika@example.com",
    interviewer_names=["Priya Sharma", "Karan Verma"],
    participants=[
        Participant("p1", "Priya Sharma", join_time=-60.0),
        Participant("p2", "Karan Verma", join_time=-55.0),
        Participant("p3", "Anshika Srivastava", join_time=0.0),
    ],
    transcript=[
        Utterance(5.0, "p1", "Hi Anshika, this is Karan, he'll be joining me today."),
        Utterance(10.0, "p3", "Hi both, nice to meet you."),
        Utterance(20.0, "p2", "Let's dive in, tell us about your most recent project."),
        Utterance(25.0, "p3", "I built a multimodal emotion recognition system for my bootcamp."),
        Utterance(60.0, "p1", "How did you handle the audio pipeline?"),
        Utterance(65.0, "p3", "I used wav2vec2 for speech emotion classification."),
    ],
)

# ---------------------------------------------------------------------------
# Scenario 5: Candidate changes display name mid-call
# ---------------------------------------------------------------------------
SCENARIO_5_RENAME_MIDCALL = Scenario(
    name="rename_mid_call",
    description="Candidate joins with an unclear name, then updates their display name partway through.",
    scheduled_start_offset=0.0,
    candidate_name="Anshika Srivastava",
    candidate_email="anshika@example.com",
    interviewer_names=["Rohan Mehta"],
    participants=[
        Participant("p1", "Rohan Mehta", join_time=-30.0),
        Participant("p2", "Guest User 4821", join_time=3.0),
    ],
    transcript=[
        Utterance(8.0, "p1", "Hi, can you hear me okay?"),
        Utterance(12.0, "p2", "Yes, loud and clear! Sorry, my display name is odd, let me fix that."),
        Utterance(45.0, "p1", "No problem. Tell me about your technical background."),
        Utterance(50.0, "p2", "I'm a final year student, mainly working in ML and backend development."),
    ],
    rename_events={20.0: ("p2", "Anshika Srivastava")},
)

# ---------------------------------------------------------------------------
# Scenario 6: Multiple silent observers join without speaking
# ---------------------------------------------------------------------------
SCENARIO_6_SILENT_OBSERVERS = Scenario(
    name="silent_observers",
    description="Two silent observers (e.g. hiring manager shadowing) join without ever speaking.",
    scheduled_start_offset=0.0,
    candidate_name="Anshika Srivastava",
    candidate_email="anshika@example.com",
    interviewer_names=["Priya Sharma"],
    participants=[
        Participant("p1", "Priya Sharma", join_time=-40.0),
        Participant("p2", "Anshika Srivastava", join_time=0.0),
        Participant("p3", "Observer 1", join_time=-20.0),
        Participant("p4", "Observer 2", join_time=-15.0),
    ],
    transcript=[
        Utterance(5.0, "p1", "Hi Anshika, before we begin -- a couple of colleagues are silently observing today, hope that's okay."),
        Utterance(12.0, "p2", "Of course, no problem at all."),
        Utterance(30.0, "p1", "Let's start, tell me about yourself."),
        Utterance(35.0, "p2", "I'm a final year CS student specializing in AI and ML."),
        Utterance(70.0, "p1", "What are you most proud of building?"),
        Utterance(75.0, "p2", "Probably my multimodal emotion recognition system, it's live on Hugging Face."),
    ],
)


ALL_SCENARIOS = {
    s.name: s
    for s in [
        SCENARIO_1_DEVICE_NAME,
        SCENARIO_2_NICKNAME,
        SCENARIO_3_WRONG_NAME,
        SCENARIO_4_MULTI_INTERVIEWER,
        SCENARIO_5_RENAME_MIDCALL,
        SCENARIO_6_SILENT_OBSERVERS,
    ]
}


def get_scenario(name: str) -> Scenario:
    if name not in ALL_SCENARIOS:
        raise ValueError(f"Unknown scenario '{name}'. Available: {list(ALL_SCENARIOS)}")
    return ALL_SCENARIOS[name]
