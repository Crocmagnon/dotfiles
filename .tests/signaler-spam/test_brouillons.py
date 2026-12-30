import json

import brouillons
import pytest


@pytest.fixture
def ecrire(tmp_path):
    (tmp_path / "a, l'un.txt").write_text("x")

    def ecrire(**brouillon):
        base = {"a": "abuse@heberge.test", "objet": "L'objet", "corps": "Voir hxxps://a[.]test/"}
        chemin = tmp_path / "b.json"
        chemin.write_text(
            json.dumps({"pieces_jointes": ["a, l'un.txt"], "brouillons": [base, base | brouillon]})
        )
        return chemin

    return ecrire


@pytest.fixture
def lances(monkeypatch):
    lances = []
    monkeypatch.setattr(brouillons.subprocess, "Popen", lambda args, **k: lances.append((args, k)))
    monkeypatch.setattr(brouillons.shutil, "which", lambda _: "/faux/thunderbird")
    monkeypatch.setattr(brouillons.time, "sleep", lambda _: None)
    return lances


def test_ouvre(ecrire, lances):
    assert brouillons.main([str(ecrire(cc="c@heberge.test"))]) == 0
    assert len(lances) == 2
    args, options = lances[1]
    assert args[:2] == ["thunderbird", "-compose"]
    assert options["start_new_session"]
    assert "subject='L’objet'" in args[2] and "format='2'" in args[2]
    assert "a%2C%20l%27un.txt'" in args[2]
    assert "cc='c@heberge.test'" in args[2]


@pytest.mark.parametrize(
    "faute",
    [
        {"corps": "voir HTTPS://a.test"},
        {"objet": "http://a.test"},
        {"a": ""},
        {"corp": "faute de frappe"},
        {"pieces_jointes": ["absent.txt"]},
        {"a": "x@heberge.test\n"},
        {"cc": "x\x00@heberge.test"},
        {"objet": "a\nb"},
        {"corps": "a\r\nb"},
        {"corps": "a\x1b[0m"},
    ],
)
def test_rien_ouvert_si_invalide(ecrire, lances, faute):
    assert brouillons.main([str(ecrire(**faute))]) == 1
    assert lances == []


def test_afficher(ecrire, lances, capsys):
    assert brouillons.main([str(ecrire(pieces_jointes=[])), "--afficher"]) == 0
    assert lances == []
    assert "Pièces jointes : aucune" in capsys.readouterr().out
