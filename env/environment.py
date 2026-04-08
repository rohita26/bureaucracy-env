"""
Bureaucracy Navigation Environment – core environment.
"""

import copy
from typing import Dict, Any, List, Optional, Tuple

from env.models import (
    Action,
    ActionType,
    ApplicationStatus,
    EpisodeState,
    Observation,
    StepDefinition,
    TaskDefinition,
)
from env.tasks import get_task


# ---------------------------------------------------------------------------
# Reward constants
# ---------------------------------------------------------------------------
REWARD_CORRECT_STEP   =  0.3
REWARD_USEFUL_QUESTION=  0.2
REWARD_WRONG_STEP     = -0.3
REWARD_INVALID_SUBMIT = -0.5
REWARD_COMPLETION     =  1.0
REWARD_CLEAN_BONUS    =  0.5
REWARD_EXTRA_STEP     = -0.05
REWARD_LOOP_PENALTY   = -0.2

DELAY_VALID_KEYWORDS = {"check status", "follow up", "wait", "track", "status"}


class BureaucracyEnvironment:

    def __init__(self, task_id: str):
        self.task_id = task_id
        self.task: TaskDefinition = get_task(task_id)
        self._episode: Optional[EpisodeState] = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def reset(self) -> Observation:
        self._episode = EpisodeState(
            task=self.task,
            current_step_id=self.task.initial_step_id,
            documents_acquired=copy.copy(self.task.initial_documents),
            application_status=ApplicationStatus.NOT_STARTED,
            history=[],
            step_count=0,
            pending_turns=0,
            rejection_count=0,
            completed=False,
            total_reward=0.0,
            rewards=[],
            visited_steps={},
            last_action=None,
        )
        return self._build_observation()

    def step(self, action: Action) -> Tuple[Observation, float, bool, Dict[str, Any]]:

        if self._episode is None:
            raise RuntimeError("Call reset() before step().")

        ep = self._episode
        reward = 0.0
        info: Dict[str, Any] = {"error": None, "rejection_reason": None, "message": ""}

        if ep.step_count >= self.task.max_steps:
            ep.completed = True
            return self._build_observation(), REWARD_WRONG_STEP, True, {
                **info,
                "error": "max_steps_exceeded",
            }

        ep.step_count += 1

        if action.action_type not in (ActionType.SUGGEST_STEP, ActionType.ASK_QUESTION):
            reward = REWARD_INVALID_SUBMIT
            info["error"] = f"Unknown action_type: {action.action_type}"
            self._log_step(ep, action, reward, info)
            return self._build_observation(), reward, False, info

        current_step = self._get_step(ep.current_step_id)

        # ---------------- DELAY HANDLING ----------------
        if ep.pending_turns > 0:
            reward, info = self._handle_delay(action, current_step)
            ep.pending_turns -= 1

            if ep.pending_turns == 0:
                reward += self._advance_to_next(current_step)
                info["message"] += " Processing complete."

            self._log_step(ep, action, reward, info)
            return self._build_observation(), reward, ep.completed, info

        # ---------------- QUESTION ----------------
        if action.action_type == ActionType.ASK_QUESTION:
            reward, info = self._handle_question(action, current_step)
            self._log_step(ep, action, reward, info)
            return self._build_observation(), reward, False, info

        # ---------------- STEP ----------------
        reward, info = self._handle_suggest_step(action, current_step)
        self._log_step(ep, action, reward, info)

        return self._build_observation(), reward, ep.completed, info

    def state(self) -> Dict[str, Any]:
        if self._episode is None:
            return {"status": "not_started"}

        ep = self._episode
        return {
            "task_id": self.task_id,
            "current_step_id": ep.current_step_id,
            "documents_acquired": ep.documents_acquired,
            "application_status": ep.application_status.value,
            "step_count": ep.step_count,
            "pending_turns": ep.pending_turns,
            "rejection_count": ep.rejection_count,
            "completed": ep.completed,
            "total_reward": ep.total_reward,
            "rewards": ep.rewards,
            "visited_steps": ep.visited_steps,

            # ✅ CRITICAL FIX
            "history": ep.history,
        }

    # ------------------------------------------------------------------
    # INTERNAL HELPERS
    # ------------------------------------------------------------------

    def _get_step(self, step_id: str) -> StepDefinition:
        return next(s for s in self.task.steps if s.step_id == step_id)

    def _build_observation(self) -> Observation:
        ep = self._episode
        step = self._get_step(ep.current_step_id)

        missing = [
            doc for doc in self.task.required_documents
            if doc not in ep.documents_acquired
        ]

        last_error = (
            ep.history[-1].get("error")
            if ep.history and ep.history[-1].get("error")
            else None
        )

        return Observation(
            user_goal=self.task.user_goal,
            current_step=step.description,
            documents_user_has=list(ep.documents_acquired),
            missing_documents=missing,
            application_status=ep.application_status,
            history=list(ep.history[-10:]),
            pending_turns=ep.pending_turns,
            rejection_reason=last_error,
            hints=self._generate_hints(step, ep),
        )

    def _generate_hints(self, step: StepDefinition, ep: EpisodeState) -> List[str]:
        hints = []
        missing = [d for d in step.required_documents if d not in ep.documents_acquired]

        if missing:
            hints.append(f"Requires: {', '.join(missing)}")

        if step.delay_turns > 0:
            hints.append(f"Delay: {step.delay_turns} turns")

        return hints

    def _handle_delay(self, action: Action, step: StepDefinition):
        content = action.content.lower()

        if any(k in content for k in DELAY_VALID_KEYWORDS):
            return REWARD_USEFUL_QUESTION * 0.5, {"message": "Waiting..."}

        return REWARD_WRONG_STEP, {"error": "Still processing"}

    def _handle_question(self, action: Action, step: StepDefinition):
        content = action.content.lower()

        useful = any(k in content for k in ["what", "how", "which", "document", "status"])

        reward = REWARD_USEFUL_QUESTION if useful else 0.0

        return reward, {"message": "Question processed"}

    def _handle_suggest_step(self, action: Action, step: StepDefinition):
        ep = self._episode
        content = action.content.lower()

        missing = [d for d in step.required_documents if d not in ep.documents_acquired]

        if missing:
            return REWARD_INVALID_SUBMIT, {"error": f"Missing {missing}"}

        if not any(k in content for k in step.valid_actions):
            return REWARD_WRONG_STEP, {"error": "Wrong step"}

        reward = REWARD_CORRECT_STEP

        self._grant_documents_for_step(ep, step)
        reward += self._advance_to_next(step)

        return reward, {"message": "Correct"}

    def _grant_documents_for_step(self, ep: EpisodeState, step: StepDefinition):
        mapping = {
            "collect_address_proof": ["address_proof"],
            "pay_fee": ["fee_receipt"],
        }

        for doc in mapping.get(step.step_id, []):
            if doc not in ep.documents_acquired:
                ep.documents_acquired.append(doc)

    def _advance_to_next(self, step: StepDefinition):
        ep = self._episode

        if not step.next_steps:
            return 0.0

        next_step = step.next_steps[0]
        ep.current_step_id = next_step

        if next_step in self.task.terminal_step_ids:
            ep.completed = True
            ep.application_status = ApplicationStatus.COMPLETED
            return REWARD_COMPLETION

        return 0.0

    def _log_step(self, ep, action, reward, info):
        ep.total_reward += reward
        ep.rewards.append(reward)

        ep.history.append({
            "step": ep.step_count,
            "action": action.to_dict(),
            "reward": reward,
            "error": info.get("error"),
            "message": info.get("message"),
        })
