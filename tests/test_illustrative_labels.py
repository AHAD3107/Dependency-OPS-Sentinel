"""Scripts whose output is random or rule-based must say they are not DOS model output."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

SCRIPTS = [
    "simulations/demo_simulation.py",
    "simulations/ecommerce_case_study.py",
    "scripts/generate_visualizations.py",
    "examples/hello_world/hello_dos.py",
]

DOCS = [
    "docs/VISUALIZATION_GUIDE.md",
    "docs/QUICKSTART_GUIDE.md",
    "docs/SYSTEM_OVERVIEW.md",
    "examples/hello_world/README.md",
]


def _printed_strings(tree):
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "print"
        ):
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    yield arg.value


@pytest.mark.parametrize("rel", SCRIPTS)
def test_script_docstring_says_illustrative(rel):
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    docstring = ast.get_docstring(tree) or ""
    assert "ILLUSTRATIVE ONLY" in docstring
    assert "POST /analyze" in docstring


@pytest.mark.parametrize("rel", SCRIPTS)
def test_script_prints_illustrative_notice(rel):
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    assert any("Illustrative only" in s for s in _printed_strings(tree))


@pytest.mark.parametrize("rel", DOCS)
def test_docs_say_illustrative(rel):
    assert "**Illustrative only.**" in (ROOT / rel).read_text(encoding="utf-8")
