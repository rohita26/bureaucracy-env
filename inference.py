"""
inference.py – Agent inference loop for the Bureaucracy Navigation Environment.
"""

import json
import os
import sys
from typing import List, Optional

from openai import OpenAI

from env.environment import BureaucracyEnvironment
from env.models import Action, ActionType
from env.grader import grade
from env.tasks import TASKS

ENV_NAME = "BureaucracyNavigationEnvironment"


# ---------------------------------------------------------------------------
# Logging helpers (STRICT FORMAT)
# ---------------------------------------------------------------------------

def log_start(task_name: str, model: str) -> None:
    print(f"[START] task={task_name} env={ENV_NAME} model={model}", flush=True)


def log_step(step: int, action: str, reward: float, done: bool, error: Optional[str]) -> None:
    error_str = error if error else "null"
    done_str = "true" if done else "false"

    print(
        f"[STEP] step={step} action={json.dumps(action)} "
        f"reward={reward:.2f} done={done_str} error={error_str}",
        flush=True,
    )


def log_end(success: bool, steps: int, score: float, rewards: List[float]) -> None:
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    success_str = "true" if success else "false"

    print(
        f"[END] success={success_str} steps={steps} "
        f"score={score:.4f} rewards={rewards_str}",
        flush=True,
    )


# ---------------------------------------------------------------------------
# SYSTEM PROMPT
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are an expert bureaucracy navigator AI.

You help users complete government processes step-by-step.

Return ONLY valid JSON in this format:
{
  "action_type": "suggest_step" | "ask_question",
  "content": "<clear instruction or question>",
  "target_document": null
}

Rules:
- Suggest correct next steps in order
- Ask useful clarification questions when needed
- Do NOT repeat actions
- Handle delays by asking status or follow-up
- Be concise and realistic
- NO extra text outside JSON
"""


# ---------------------------------------------------------------------------
# USER PROMPT BUILDER
# ---------------------------------------------------------------------------

def build_user_prompt(obs_dict: dict, step_num: int) -> str:
    return f"""Step {step_num}

Goal: {obs_dict["user_goal"]}

Current Step:
{obs_dict["current_step"]}

Documents Available:
{obs_dict["documents_user_has"]}

Missing Documents:
{obs_dict["missing_documents"]}

Application Status:
{obs_dict["application_status"]}

Pending Turns:
{obs_dict["pending_turns"]}

Hints:
{chr(10).join("- " + h for h in obs_dict["hints"]) if obs_dict["hints"] else "None"}

Recent History:
{json.dumps(obs_dict["history"][-5:], indent=2)}

What should be done next?
Return JSON only.
"""


# ---------------------------------------------------------------------------
# SAFE ACTION PARSER
# ---------------------------------------------------------------------------

def safe_parse_action(raw_content: str) -> (Action, Optional[str]):
    try:
        data = json.loads(raw_content)
        return Action.from_dict(data), None
    except Exception as e:
        # fallback action
        fallback = Action(
            action_type=ActionType.ASK_QUESTION,
            content="What documents are required for the current step?",
        )
        return fallback, f"parse_error: {str(e)}"


# ---------------------------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------------------------

def run_inference(task_id: str) -> None:
    api_base = os.environ.get("API_BASE_URL", "https://api.openai.com/v1")
    model_name = os.environ.get("MODEL_NAME", "gpt-4o-mini")
    hf_token = os.environ.get("HF_TOKEN", "")

    client = OpenAI(
        base_url=api_base,
        api_key=hf_token or "sk-placeholder"
    )

    if task_id not in TASKS:
        print(f"ERROR: Unknown task '{task_id}'")
        sys.exit(1)

    log_start(task_id, model_name)

    env = BureaucracyEnvironment(task_id)
    obs = env.reset()

    rewards: List[float] = []
    done = False
    step_num = 0
    conversation_history = []

    while not done:
        step_num += 1

        obs_dict = obs.to_dict()
        user_prompt = build_user_prompt(obs_dict, step_num)

        conversation_history.append({
            "role": "user",
            "content": user_prompt
        })

        # -------- MODEL CALL --------
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT}
                ] + conversation_history,
                temperature=0.2,
                max_tokens=200,
            )

            raw_content = response.choices[0].message.content.strip()

        except Exception as e:
            log_step(step_num, "API_ERROR", -0.5, False, str(e))
            rewards.append(-0.5)
            break

        # -------- PARSE ACTION --------
        action, parse_error = safe_parse_action(raw_content)

        # -------- ENV STEP --------
        obs, reward, done, info = env.step(action)
        rewards.append(reward)

        # -------- STORE HISTORY --------
        conversation_history.append({
            "role": "assistant",
            "content": raw_content
        })

        error_msg = parse_error or info.get("error")

        log_step(step_num, action.content, reward, done, error_msg)

        if step_num >= TASKS[task_id].max_steps:
            break

    # ------------------------------------------------------------------
    # FINAL STATE + GRADING
    # ------------------------------------------------------------------

    final_state = env.state()

    grade_result = grade(
        task_id,
        final_state,
        []  # history optional depending on grader
    )

    success = final_state.get("completed", False)
    score = grade_result.score

    log_end(success, step_num, score, rewards)

    print("\n--- FINAL RESULT ---")
    print(f"Success: {success}")
    print(f"Score: {score:.4f}")
    print("\n--- Breakdown ---")

    for k, v in grade_result.to_dict().items():
        print(f"{k}: {v}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    task_id = sys.argv[1] if len(sys.argv) > 1 else "passport_easy"
    run_inference(task_id)
