from app.core.config import REPO_ROOT
from app.domain.gap import (
    DIRECT,
    PARTIAL,
    PREREQUISITE,
    REFRESH,
    RELATED,
    SKIP,
    UNRELATED,
    GoalTarget,
    HeldSkill,
    analyze,
    check_upskill_opportunities,
    rewrite_reason,
)
from app.domain.skill_graph import SkillCatalog

CATALOG = SkillCatalog.load(REPO_ROOT / "skills.json")


def _names(entries, transfer: str | None = None) -> list[str]:
    chosen = entries
    if transfer is not None:
        chosen = [entry for entry in entries if entry.transfer == transfer]
    return [entry.name for entry in chosen]


def test_react_toward_angular_is_related_and_parents_are_missing() -> None:
    entries = analyze(
        CATALOG,
        (HeldSkill(skill_id=9, custom_name=None, proficiency="intermediate"),),
        (GoalTarget(skill_id=181, custom_name=None, required_proficiency="beginner"),),
    )
    angular = next(entry for entry in entries if entry.skill_id == 181)
    assert angular.transfer == RELATED
    assert angular.bucket == "missing"
    assert "React.js" in angular.reason
    assert "JavaScript" in angular.reason
    assert _names(entries, PREREQUISITE) == ["JavaScript", "TypeScript"]
    assert "Django" not in _names(entries)


def test_javascript_and_python_are_unrelated() -> None:
    entries = analyze(
        CATALOG,
        (HeldSkill(skill_id=7, custom_name=None, proficiency="expert"),),
        (GoalTarget(skill_id=75, custom_name=None, required_proficiency="beginner"),),
    )
    python = next(entry for entry in entries if entry.skill_id == 75)
    assert python.transfer == UNRELATED
    assert python.bucket == "missing"
    assert _names(entries, PREREQUISITE) == []
    assert "JavaScript" in python.reason


def test_django_does_not_cover_fastapi() -> None:
    entries = analyze(
        CATALOG,
        (HeldSkill(skill_id=57, custom_name=None, proficiency="advanced"),),
        (GoalTarget(skill_id=430, custom_name=None, required_proficiency="beginner"),),
    )
    fastapi = next(entry for entry in entries if entry.skill_id == 430)
    assert fastapi.transfer == PARTIAL
    assert "Django" in fastapi.reason
    assert _names(entries, PREREQUISITE) == ["Python"]


def test_javascript_is_a_one_step_foundation_for_typescript() -> None:
    entries = analyze(
        CATALOG,
        (HeldSkill(skill_id=7, custom_name=None, proficiency="intermediate"),),
        (GoalTarget(skill_id=26, custom_name=None, required_proficiency="beginner"),),
    )
    typescript = next(entry for entry in entries if entry.skill_id == 26)
    assert typescript.transfer == DIRECT
    assert typescript.hops == 1
    assert _names(entries, PREREQUISITE) == []


def test_javascript_is_two_steps_from_angular() -> None:
    entries = analyze(
        CATALOG,
        (HeldSkill(skill_id=7, custom_name=None, proficiency="beginner"),),
        (GoalTarget(skill_id=181, custom_name=None, required_proficiency="beginner"),),
    )
    angular = next(entry for entry in entries if entry.skill_id == 181)
    assert angular.transfer == DIRECT
    assert angular.hops == 2
    assert _names(entries, PREREQUISITE) == ["TypeScript"]


def test_level_can_skip_or_refresh_the_same_skill() -> None:
    held = (HeldSkill(skill_id=181, custom_name=None, proficiency="beginner"),)
    covered = analyze(
        CATALOG,
        held,
        (GoalTarget(skill_id=181, custom_name=None, required_proficiency="beginner"),),
    )
    short = analyze(
        CATALOG,
        held,
        (GoalTarget(skill_id=181, custom_name=None, required_proficiency="advanced"),),
    )
    assert next(entry for entry in covered if entry.skill_id == 181).transfer == SKIP
    assert next(entry for entry in short if entry.skill_id == 181).transfer == REFRESH


def test_custom_goal_skill_has_no_inferred_parent() -> None:
    entries = analyze(
        CATALOG,
        (),
        (GoalTarget(skill_id=None, custom_name="Board games", required_proficiency="beginner"),),
    )
    assert len(entries) == 1
    assert entries[0].transfer == UNRELATED
    assert entries[0].reason == "Learn Board games from the beginning."


def test_saved_card_sentences_drop_parent_and_profile() -> None:
    assert (
        rewrite_reason("DevOps is the parent of Kubernetes, and it is not on the profile.")
        == "Learn DevOps before you learn Kubernetes."
    )
    assert (
        rewrite_reason("React.js and Kubernetes do not share a parent in the catalog.")
        == "React.js does not prepare you for Kubernetes. Start Kubernetes from the beginning."
    )
    assert rewrite_reason("You added Docker to this gap.") == "You added Docker to this goal."
    assert (
        rewrite_reason("You already know Python. Django is the next thing to learn.")
        == "You already know Python. Learn Django next."
    )


def test_upskill_opportunities_flags_non_expert_skills() -> None:
    held = (
        HeldSkill(skill_id=9, custom_name=None, proficiency="beginner"),
        HeldSkill(skill_id=7, custom_name=None, proficiency="expert"),
        HeldSkill(skill_id=75, custom_name=None, proficiency="advanced"),
    )
    active = (GoalTarget(skill_id=9, custom_name=None, required_proficiency="expert"),)
    results = check_upskill_opportunities(CATALOG, held, active)
    assert [item.name for item in results] == ["React.js", "Python"]
    assert results[0].current_proficiency == "beginner"
    assert results[0].next_proficiency == "intermediate"
    assert results[0].levels_to_expert == 3
    assert results[0].has_active_goal is True
    assert results[1].current_proficiency == "advanced"
    assert results[1].next_proficiency == "expert"
    assert results[1].has_active_goal is False
