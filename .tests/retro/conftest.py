import importlib.util
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
SCRIPT = RACINE / "dot_claude/skills/retro/executable_mesure.py"


def pytest_configure():
    spec = importlib.util.spec_from_file_location("mesure", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["mesure"] = module
    if SCRIPT.exists():
        spec.loader.exec_module(module)
