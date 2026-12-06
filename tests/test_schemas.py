"""Validate every recipe JSON and authored.yaml on disk against Pydantic models.

Failures point at the offending file + field — catches authoring errors before
a 10-minute render."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from agent.models import AuthoredYaml, Recipe

REPO = Path(__file__).resolve().parent.parent
RECIPES_DIR = REPO / "remotion/public/recipes"
CONTENT_DIR = REPO / "content/gita"


def _recipe_files() -> list[Path]:
    return sorted(RECIPES_DIR.glob("*.json"))


def _authored_files() -> list[Path]:
    return sorted(
        p
        for d in CONTENT_DIR.iterdir()
        if d.is_dir() and not d.name.startswith("_")
        for p in [d / "authored.yaml"]
        if p.exists()
    )


@pytest.mark.parametrize("path", _recipe_files(), ids=lambda p: p.name)
def test_recipe_valid(path: Path) -> None:
    data = json.loads(path.read_text())
    try:
        Recipe.model_validate(data)
    except ValidationError as exc:
        pytest.fail(f"{path.name}: {exc}")


@pytest.mark.parametrize("path", _authored_files(), ids=lambda p: p.parent.name)
def test_authored_valid(path: Path) -> None:
    data = yaml.safe_load(path.read_text())
    try:
        AuthoredYaml.model_validate(data)
    except ValidationError as exc:
        pytest.fail(f"{path}: {exc}")
