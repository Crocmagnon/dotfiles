import importlib.util
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parents[2] / "dot_claude/skills/signaler-spam/scripts"


def pytest_configure():
    for nom in ("analyse", "brouillons"):
        spec = importlib.util.spec_from_file_location(nom, DOSSIER / f"executable_{nom}.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[nom] = module
        spec.loader.exec_module(module)
