"""
Flask + SocketIO server for the Sherlock candidate identification demo.

Serves a dashboard where a mock scenario is "played back" in real time,
streaming confidence updates and explanations to the browser as the
transcript unfolds -- exactly as it would during a live interview.
"""

import time
import threading

from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO

from app.mock_data import ALL_SCENARIOS
from app.fusion import run_scenario
from app.explain import narrate

app = Flask(__name__)
app.config["SECRET_KEY"] = "sherlock-demo"
socketio = SocketIO(app, cors_allowed_origins="*")


@app.route("/")
def index():
    scenario_meta = [
        {"id": s.name, "description": s.description} for s in ALL_SCENARIOS.values()
    ]
    return render_template("index.html", scenarios=scenario_meta)


@app.route("/api/scenarios")
def api_scenarios():
    return jsonify([
        {"id": s.name, "description": s.description} for s in ALL_SCENARIOS.values()
    ])


def _play_scenario(scenario_id: str, speed: float):
    scenario = ALL_SCENARIOS[scenario_id]
    display_names = {p.participant_id: p.display_name for p in scenario.participants}
    results = run_scenario(scenario)

    socketio.emit("scenario_started", {
        "scenario_id": scenario_id,
        "participants": [
            {"id": p.participant_id, "name": p.display_name} for p in scenario.participants
        ],
    })

    prev_t = 0.0
    for r in results:
        wait = max(0.0, (r.timestamp - prev_t)) / speed
        wait = min(wait, 3.0)  # cap so the demo doesn't stall on long gaps
        time.sleep(wait)
        prev_t = r.timestamp

        # names may have changed by this point (rename events)
        current_names = dict(display_names)

        socketio.emit("confidence_update", {
            "timestamp": r.timestamp,
            "state": r.state,
            "top_participant": r.top_participant,
            "confidence": r.confidence,
            "names": current_names,
            "explanation": narrate(r, current_names),
        })

    socketio.emit("scenario_finished", {"scenario_id": scenario_id})


@socketio.on("run_scenario")
def handle_run_scenario(data):
    scenario_id = data.get("scenario_id")
    speed = float(data.get("speed", 8))
    if scenario_id not in ALL_SCENARIOS:
        socketio.emit("error", {"message": f"Unknown scenario {scenario_id}"})
        return
    threading.Thread(target=_play_scenario, args=(scenario_id, speed), daemon=True).start()


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5050, debug=True, allow_unsafe_werkzeug=True)
