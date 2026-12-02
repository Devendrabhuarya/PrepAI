from app.adaptive import choose_next_action, next_difficulty


def test_low_score_recommends_review():
    assert choose_next_action(4, 0.7, "intermediate") == "targeted_review"


def test_strong_score_and_mastery_raise_difficulty():
    assert choose_next_action(9, 0.8, "intermediate") == "increase_difficulty"
    assert next_difficulty(9, 0.8, "intermediate") == "advanced"


def test_advanced_difficulty_does_not_exceed_cap():
    assert next_difficulty(10, 0.95, "advanced") == "advanced"


def test_moderate_performance_keeps_level():
    assert next_difficulty(7, 0.6, "intermediate") == "intermediate"
