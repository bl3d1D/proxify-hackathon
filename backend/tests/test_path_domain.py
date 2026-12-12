from datetime import date

import pytest

from app.domain.gap import BUCKET_MISSING, BUCKET_REFRESH, BUCKET_SKIP, PREREQUISITE, REFRESH
from app.domain.path import (
    PathOrderError,
    StepDraft,
    estimate_minutes,
    pack,
    prerequisite_indexes,
    selected_steps,
    shifted_start,
)


def _step(
    skill_id: int | None,
    name: str,
    *,
    transfer: str = "unrelated",
    bucket: str = BUCKET_MISSING,
    included: bool = True,
) -> StepDraft:
    return StepDraft(
        skill_id=skill_id,
        custom_name=None if skill_id is not None else name,
        name=name,
        transfer=transfer,
        bucket=bucket,
        reason="",
        required_proficiency="beginner",
        included=included,
    )


def test_estimates_follow_the_transfer_class() -> None:
    assert estimate_minutes(PREREQUISITE, None) == 90
    assert estimate_minutes(REFRESH, "intermediate") == 75
    assert estimate_minutes(REFRESH, "expert", "beginner") == 210
    assert estimate_minutes(REFRESH, "expert", "advanced") == 90
    assert estimate_minutes("unrelated", "beginner") == 90
    assert estimate_minutes("direct_foundation", "advanced") == 210


def test_selected_steps_keep_included_missing_and_refresh() -> None:
    items = [
        _step(75, "Python", transfer=PREREQUISITE),
        _step(57, "Django"),
        _step(9, "React.js", bucket=BUCKET_REFRESH, transfer=REFRESH),
        _step(7, "JavaScript", bucket=BUCKET_SKIP, transfer="skip"),
        _step(26, "TypeScript", included=False),
    ]
    assert [item.name for item in selected_steps(items)] == ["Python", "Django", "React.js"]


def test_a_parent_step_is_a_prerequisite_and_a_sibling_is_not() -> None:
    python_then_django = [_step(75, "Python"), _step(57, "Django")]
    assert prerequisite_indexes(python_then_django, {75: None, 57: 75}) == [(0, 1)]

    siblings = [_step(430, "FastAPI"), _step(57, "Django")]
    assert prerequisite_indexes(siblings, {430: 75, 57: 75}) == []


def test_a_child_before_its_parent_is_rejected() -> None:
    with pytest.raises(PathOrderError):
        prerequisite_indexes([_step(57, "Django"), _step(75, "Python")], {57: 75, 75: None})


def test_weeks_pack_what_fits_and_span_what_does_not() -> None:
    start = date(2026, 12, 7)
    assert pack([50, 50, 50], 100, start) == [start, start, date(2026, 12, 14)]
    assert pack([90, 90], 60, start) == [start, date(2026, 12, 21)]


def test_missed_days_move_the_start() -> None:
    assert shifted_start(date(2026, 12, 5), 2) == date(2026, 12, 7)
