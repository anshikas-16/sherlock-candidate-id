import sys
sys.path.insert(0, ".")

from app.mock_data import ALL_SCENARIOS
from app.fusion import run_scenario, CONFIRMED
from app.explain import narrate

for name, scenario in ALL_SCENARIOS.items():
    print(f"\n{'='*70}\nSCENARIO: {name}\n{scenario.description}\n{'='*70}")
    display_names = {p.participant_id: p.display_name for p in scenario.participants}
    results = run_scenario(scenario)

    final = results[-1]
    correct_pid = None
    for p in scenario.participants:
        if p.display_name == scenario.candidate_name or \
           (name == "rename_mid_call" and p.participant_id == "p2") or \
           (name == "device_name_join" and p.participant_id == "p2") or \
           (name == "nickname_join" and p.participant_id == "p2") or \
           (name == "wrong_calendar_name" and p.participant_id == "p2"):
            correct_pid = p.participant_id

    for r in results:
        print(f"  t={r.timestamp:>6.1f}s  state={r.state:<10}  " +
              "  ".join(f"{pid}:{conf*100:4.1f}%" for pid, conf in r.confidence.items()))

    print(f"\n  FINAL: {narrate(final, display_names)}")
    print(f"  Ground truth candidate participant_id: {correct_pid} | "
          f"System's top pick: {final.top_participant} | "
          f"{'CORRECT' if final.top_participant == correct_pid else 'INCORRECT'}")
