"""
Typed data models for the Bureaucracy Navigation Environment.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ApplicationStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    VERIFICATION_PENDING = "verification_pending"
    APPROVAL_PENDING = "approval_pending"
    REJECTED = "rejected"
    APPROVED = "approved"
    COMPLETED = "completed"


class ActionType(str, Enum):
    SUGGEST_STEP = "suggest_step"
    ASK_QUESTION = "ask_question"


# ---------------------------------------------------------------------------
# Action Model
# ---------------------------------------------------------------------------

@dataclass
class Action:
    action_type: ActionType
    content: str
    target_document: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_type": self.action_type.value,
            "content": self.content,
            "target_document": self.target_document,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Action":
        """
        Safe parsing from LLM output.
        Prevents crashes due to malformed JSON.
        """
        try:
            action_type = ActionType(d.get("action_type"))
        except Exception:
            action_type = ActionType.ASK_QUESTION

        content = d.get("content", "").strip()

        if not content:
            content = "What should I do next?"

        return cls(
            action_type=action_type,
            content=content,
            target_document=d.get("target_document"),
        )


# ---------------------------------------------------------------------------
# Observation Model
# ---------------------------------------------------------------------------

@dataclass
class Observation:
    user_goal: str
    current_step: str
    documents_user_has: List[str]
    missing_documents: List[str]
    application_status: ApplicationStatus
    history: List[Dict[str, Any]]
    pending_turns: int = 0
    rejection_reason: Optional[str] = None
    hints: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_goal": self.user_goal,
            "current_step": self.current_step,
            "documents_user_has": list(self.documents_user_has),
            "missing_documents": list(self.missing_documents),
            "application_status": self.application_status.value,
            "history": list(self.history),
            "pending_turns": self.pending_turns,
            "rejection_reason": self.rejection_reason,
            "hints": list(self.hints),
        }


# ---------------------------------------------------------------------------
# Step Definition
# ---------------------------------------------------------------------------

@dataclass
class StepDefinition:
    step_id: str
    description: str
    required_documents: List[str]
    valid_actions: List[str]
    next_steps: List[str]
    delay_turns: int = 0
    is_terminal: bool = False
    conditional: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Task Definition
# ---------------------------------------------------------------------------

@dataclass
class TaskDefinition:
    task_id: str
    name: str
    difficulty: str
    user_goal: str
    initial_documents: List[str]
    required_documents: List[str]
    optional_documents: List[str]
    steps: List[StepDefinition]
    initial_step_id: str
    terminal_step_ids: List[str]
    hidden_rules: List[str] = field(default_factory=list)
    max_steps: int = 30


# ---------------------------------------------------------------------------
# Episode State
# ---------------------------------------------------------------------------

@dataclass
class EpisodeState:
    task: TaskDefinition
    current_step_id: str
    documents_acquired: List[str]
    application_status: ApplicationStatus
    history: List[Dict[str, Any]]

    step_count: int = 0
    pending_turns: int = 0
    rejection_count: int = 0
    completed: bool = False

    total_reward: float = 0.0
    rewards: List[float] = field(default_factory=list)

    visited_steps: Dict[str, int] = field(default_factory=dict)
    last_action: Optional[Action] = None

    def add_history(self, entry: Dict[str, Any], max_history: int = 100) -> None:
        """
        Safe history append with cap (prevents memory explosion).
        """
        self.history.append(entry)

        if len(self.history) > max_history:
            self.history = self.history[-max_history:]
