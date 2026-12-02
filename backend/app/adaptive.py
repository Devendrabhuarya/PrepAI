from typing import Literal


def choose_next_action(score: int, mastery: float, difficulty: str) -> str:
    """Deterministic policy. Keep adaptation explainable before adding a learned policy."""
    if score < 6 or mastery < 0.45:
        return "targeted_review"
    if score >= 8 and mastery >= 0.72:
        return "increase_difficulty" if difficulty != "advanced" else "advanced_practice"
    return "similar_difficulty"


def next_difficulty(last_score: int | None, mastery: float, current_difficulty: str) -> Literal["beginner", "intermediate", "advanced"]:
    levels: list[Literal["beginner", "intermediate", "advanced"]] = ["beginner", "intermediate", "advanced"]
    current = current_difficulty if current_difficulty in levels else "intermediate"
    index = levels.index(current)  # type: ignore[arg-type]
    if last_score is not None and (last_score < 6 or mastery < 0.45):
        index = max(0, index - 1)
    elif last_score is not None and last_score >= 8 and mastery >= 0.7:
        index = min(len(levels) - 1, index + 1)
    return levels[index]
