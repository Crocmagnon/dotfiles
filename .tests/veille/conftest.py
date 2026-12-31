import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "dot_local/bin/executable_veille"


def pytest_configure():
    # Le script n'a pas l'extension .py : il faut nommer le chargeur.
    spec = importlib.util.spec_from_loader("veille", SourceFileLoader("veille", str(SCRIPT)))
    module = importlib.util.module_from_spec(spec)
    sys.modules["veille"] = module
    sys.dont_write_bytecode, avant = True, sys.dont_write_bytecode
    spec.loader.exec_module(module)
    sys.dont_write_bytecode = avant
