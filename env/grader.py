"""
Deterministic grader for the Bureaucracy Navigation Environment.
"""

from dataclasses import dataclass
from typing import Dict, Any, List


@dataclass
class GradeResult:
    score: float
    completion_score: float
    correctness_score: float
    efficiency_score: float
    ordering_score: float
    notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "score": round(self.score, 4),
            "completion_score": round(self.completion_score, 4),
            "correctness_score": round(self.correctness_score, 4),
            "efficiency_score": round(self.efficiency_score, 4),
            "ordering_score": round(self.ordering_score, 4),
            "notes": self.notes,
        }


# ---------------------------------------------------------------------------
# Core Metrics
# ---------------------------------------------------------------------------

def _completion_score(state: Dict[str, Any]) -> float:
    return 1.0 if state.get("completed") else 0.0


def _correctness_score(state: Dict[str, Any]) -> float:
    rejections = state.get("rejection_count", 0)
    return max(0.0, 1.0 - 0.15 * rejections)


def _efficiency_score(state: Dict[str, Any], optimal_steps: int, max_steps: int) -> float:
    actual = state.get("step_count", max_steps)

    if actual <= optimal_steps:
        return 1.0

    if actual >= max_steps:
        return 0.0

    return 1.0 - ((actual - optimal_steps) / (max_steps - optimal_steps))


def _ordering_score(history: List[Dict[str, Any]], expected_order: List[str]) -> float:
    """
    Robust ordering:
    - Uses first occurrence of each step
    - Checks correct sequence progression
    """

    if not history:
        return 0.0

    visited = []
    for h in history:
        step_id = h.get("current_step_id")
        if step_id and step_id not in visited:
            visited.append(step_id)

    score = 0
    total = len(expected_order) - 1

    for i in range(total):
        if expected_order[i] in visited and expected_order[i + 1] in visited:
            if visited.index(expected_order[i]) < visited.index(expected_order[i + 1]):
                score += 1

    return score / total if total > 0 else 1.0


# ---------------------------------------------------------------------------
# Task configs
# ---------------------------------------------------------------------------

PASSPORT_OPTIMAL = 7
PASSPORT_MAX = 20
PASSPORT_ORDER = [
    "start",
    "collect_address_proof",
    "fill_form",
    "book_appointment",
    "attend_kendra",
    "verification_pending",
    "approved",
]

LICENSE_OPTIMAL = 8
LICENSE_MAX = 25
LICENSE_ORDER = [
    "start",
    "get_medical_cert",
    "collect_address_proof",
    "fill_form",
    "pay_fee",
    "submit_rto",
    "approval_pending",
    "approved",
]

BUSINESS_OPTIMAL = 10
BUSINESS_MAX = 40
BUSINESS_ORDER = [
    "start",
    "obtain_address_proof",
    "obtain_municipal_noc",
    "apply_trade_license",
    "apply_shop_establishment",
    "apply_gst",
    "compile_final_submission",
    "approval_pending",
    "approved",
]


# ---------------------------------------------------------------------------
# Task graders
# ---------------------------------------------------------------------------

def grade_passport(state, history):
    notes = []

    c = _completion_score(state)
    cor = _correctness_score(state)
    eff = _efficiency_score(state, PASSPORT_OPTIMAL, PASSPORT_MAX)
    ords = _ordering_score(history, PASSPORT_ORDER)

    if c == 0:
        notes.append("Not completed")
    if state.get("rejection_count", 0) > 0:
        notes.append("Rejections occurred")

    score = 0.4*c + 0.25*cor + 0.2*eff + 0.15*ords

    return GradeResult(score, c, cor, eff, ords, notes)


def grade_license(state, history):
    notes = []

    c = _completion_score(state)
    cor = _correctness_score(state)
    eff = _efficiency_score(state, LICENSE_OPTIMAL, LICENSE_MAX)
    ords = _ordering_score(history, LICENSE_ORDER)

    # Critical dependency check
    steps = [h.get("current_step_id") for h in history]

    if "fill_form" in steps and "get_medical_cert" in steps:
        if steps.index("fill_form") < steps.index("get_medical_cert"):
            ords *= 0.5
            notes.append("Wrong order: form before medical")

    score = 0.35*c + 0.25*cor + 0.2*eff + 0.2*ords

    return GradeResult(score, c, cor, eff, ords, notes)


def grade_business(state, history):
    notes = []

    c = _completion_score(state)
    cor = _correctness_score(state)
    eff = _efficiency_score(state, BUSINESS_OPTIMAL, BUSINESS_MAX)
    ords = _ordering_score(history, BUSINESS_ORDER)

    if state.get("rejection_count", 0) > 2:
        notes.append("Too many rejections")

    score = 0.4*c + 0.25*cor + 0.2*eff + 0.15*ords

    return GradeResult(score, c, cor, eff, ords, notes)


# ---------------------------------------------------------------------------
# Entry
# ---------------------------------------------------------------------------

GRADERS = {
    "passport_application": grade_passport,
    "driving_license_renewal": grade_license,
    "business_license_approval": grade_business,
}


def grade(task_id: str, state: Dict[str, Any], history: List[Dict[str, Any]]) -> GradeResult:
    if task_id not in GRADERS:
        raise ValueError(f"No grader for {task_id}")
    return GRADERS[task_id](state, history)
