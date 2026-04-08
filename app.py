from flask import Flask, jsonify, render_template
from env import BureaucracyEnvironment, Action, ActionType

app = Flask(__name__)


# -------------------------------
# Home Route (UI)
# -------------------------------
@app.route("/")
def home():
    return render_template("index.html")


# -------------------------------
# Run Task Route
# -------------------------------
@app.route("/run/<task_id>")
def run_task(task_id):
    try:
        env = BureaucracyEnvironment(task_id)
    except Exception as e:
        return jsonify({"error": str(e)})

    obs = env.reset()

    done = False
    steps = []

    while not done:
        obs_dict = obs.to_dict()

        # -------------------------------
        # Simple Rule-Based Agent
        # -------------------------------
        current_step = obs_dict["current_step"].lower()
        missing_docs = obs_dict["missing_documents"]

        if "address" in current_step and "address_proof" in str(missing_docs):
            action = Action(
                action_type=ActionType.SUGGEST_STEP,
                content="Obtain address proof like a utility bill or bank statement",
                target_document="address_proof",
            )

        elif "form" in current_step:
            action = Action(
                action_type=ActionType.SUGGEST_STEP,
                content="Fill the application form correctly",
            )

        elif "appointment" in current_step:
            action = Action(
                action_type=ActionType.SUGGEST_STEP,
                content="Book an appointment online",
            )

        elif "pending" in current_step:
            action = Action(
                action_type=ActionType.ASK_QUESTION,
                content="Check status of the application",
            )

        else:
            action = Action(
                action_type=ActionType.SUGGEST_STEP,
                content="Proceed to the next step",
            )

        # Step environment
        obs, reward, done, info = env.step(action)

        steps.append({
            "step": env.state()["step_count"],
            "action": action.content,
            "current_step": obs.current_step,
            "reward": reward,
            "done": done,
            "error": info.get("error"),
        })

        # Safety break
        if len(steps) > 30:
            break

    return jsonify({
        "task": task_id,
        "steps": steps,
        "final_state": env.state()
    })


# -------------------------------
# Run Server
# -------------------------------
if __name__ == "__main__":
    app.run(debug=True)