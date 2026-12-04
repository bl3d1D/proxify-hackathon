import json
import subprocess
from pathlib import Path

import pytest

from app.core.config import REPO_ROOT
from app.core.exceptions import CatalogError
from app.domain.presets import PRESETS, ensure_presets
from app.domain.skill_graph import SkillCatalog

SKILLS_PATH = REPO_ROOT / "skills.json"


def test_copied_catalog_files_match_the_starter_blobs() -> None:
    expected = {
        "skills.json": "dbc9a11b77e9c1e0f7998b48a2c6b0332d96b51e",
        "STACK_TIERS.md": "16ce0acf4d392d1808e77fc62f5c768efca854f7",
        "docs/starter-README.md": "6414353b958ef08012eab47d4a74b8d870054a2a",
    }
    for relative, blob in expected.items():
        path = REPO_ROOT / relative
        actual = subprocess.check_output(["git", "hash-object", str(path)], text=True).strip()
        assert actual == blob


def test_catalog_is_a_closed_tree() -> None:
    catalog = SkillCatalog.load(SKILLS_PATH)

    assert len(catalog.skills) == 100
    fastapi = catalog.require(430)
    python = catalog.require(75)
    angular = catalog.require(181)
    typescript = catalog.require(26)
    django = catalog.require(57)

    assert fastapi.name == "FastAPI"
    assert fastapi.parent_id == python.id
    assert django.parent_id == python.id
    assert django.id != fastapi.id
    assert angular.name == "Angular"
    assert angular.parent_id == typescript.id
    assert typescript.parent_id == 7
    assert catalog.require(1319).name == "RAG"
    assert catalog.require(1319).parent_id is None

    ordered = catalog.parent_first()
    position = {skill.id: index for index, skill in enumerate(ordered)}
    assert position[python.id] < position[fastapi.id]
    assert position[typescript.id] < position[angular.id]
    for skill in ordered:
        if skill.parent_id is not None:
            assert position[skill.parent_id] < position[skill.id]


def test_presets_reference_real_catalog_ids() -> None:
    catalog = SkillCatalog.load(SKILLS_PATH)
    ensure_presets(catalog)
    assert {preset.id for preset in PRESETS} == {"angular-frontend", "python-api"}
    assert catalog.require(430).name == "FastAPI"
    assert 430 in PRESETS[1].skill_ids


def test_catalog_rejects_a_missing_parent(tmp_path: Path) -> None:
    path = _write(tmp_path, [{"id": 1, "name": "FastAPI", "parent_id": 75}])
    with pytest.raises(CatalogError, match="missing parent"):
        SkillCatalog.load(path)


def test_catalog_rejects_a_cycle(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        [
            {"id": 1, "name": "A", "parent_id": 2},
            {"id": 2, "name": "B", "parent_id": 1},
        ],
    )
    with pytest.raises(CatalogError, match="cycle"):
        SkillCatalog.load(path)


def test_catalog_rejects_duplicate_ids_and_extra_fields(tmp_path: Path) -> None:
    duplicate = _write(
        tmp_path / "dup",
        [
            {"id": 1, "name": "Python", "parent_id": None},
            {"id": 1, "name": "Python again", "parent_id": None},
        ],
    )
    extra = _write(
        tmp_path / "extra",
        [{"id": 1, "name": "Python", "parent_id": None, "level": 3}],
    )
    with pytest.raises(CatalogError, match="duplicated"):
        SkillCatalog.load(duplicate)
    with pytest.raises(CatalogError, match="only id, name, and parent_id"):
        SkillCatalog.load(extra)


def _write(path: Path, payload: list[dict[str, object]]) -> Path:
    if path.suffix == "":
        path.mkdir(parents=True, exist_ok=True)
        path = path / "skills.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path
