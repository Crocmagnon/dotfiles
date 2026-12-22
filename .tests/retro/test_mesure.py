from collections import Counter
from datetime import datetime, timedelta, timezone

import mesure

MAINTENANT = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)


def assistant(input=0, cache_read=0, cache_write=0, output=0):
    return {
        "role": "assistant",
        "content": [{"type": "text", "text": "ok"}],
        "tokens": {"input": input, "output": output, "cache_read": cache_read, "cache_write": cache_write, "reasoning": 0},
    }


def user(texte):
    return {"role": "user", "content": [{"type": "text", "text": texte}]}


def test_equivalent():
    tokens = {"input": 10, "output": 2, "cache_read": 1000, "cache_write": 4, "reasoning": 7}
    assert mesure.equivalent(tokens) == 125.0


def test_equivalent_vide():
    assert mesure.equivalent({}) == 0.0


def test_colonne():
    base = "/home/gaugendre/.local/share/chezmoi"
    assert mesure.colonne(base + "/.claude/worktrees/x") == "outillage"
    assert mesure.colonne(base) == "outillage"
    assert mesure.colonne("/home/gaugendr/Projects/local/gaugendr/chef") == "chef"
    assert mesure.colonne("/home/gaugendre/Projects/github.com/Crocmagnon/nixos-config") == "travail"
    assert mesure.colonne("/home/gaugendre/Projects/github.com/Crocmagnon/arch-configX") == "travail"


def test_monde():
    assert mesure.monde("/home/gaugendr/Projects/ovh/x") == "bureau"
    assert mesure.monde("/home/gaugendre/x") == "maison"
    assert mesure.monde("/home/gaugendre") == "maison"
    assert mesure.monde("/tmp/claude-1000/s") == "autre"


def test_semaine():
    assert mesure.semaine(MAINTENANT - timedelta(hours=1), MAINTENANT) == 0
    assert mesure.semaine(MAINTENANT - timedelta(days=7, minutes=1), MAINTENANT) == 1
    assert mesure.semaine(MAINTENANT - timedelta(days=13), MAINTENANT) == 1
    assert mesure.semaine(MAINTENANT - timedelta(days=14, minutes=1), MAINTENANT) == 2


def test_est_principal():
    assert mesure.est_principal({})
    assert mesure.est_principal({"parent_kind": "fork"})
    assert not mesure.est_principal({"parent_kind": "subagent"})


def test_pic_contexte():
    messages = [assistant(1, 100, 10), user("x"), assistant(5, 300, 0)]
    assert mesure.pic_contexte(messages) == 305
    assert mesure.pic_contexte([]) == 0
    assert mesure.pic_contexte([user("x")]) == 0


def test_est_relais():
    clear = {"preview": "/clear"}
    assert mesure.est_relais(clear, [user("/clear"), user("Let's resume")])
    assert mesure.est_relais(clear, [user("/clear"), user("  on reprend ")])
    assert mesure.est_relais(clear, [user("/clear"), user("let's resume (previous conversation: abc-123)")])
    assert not mesure.est_relais(clear, [user("/clear"), user("autre chose")])
    assert not mesure.est_relais({"preview": "on reprend"}, [user("on reprend")])
    assert not mesure.est_relais({}, [user("on reprend")])


def appel(id, nom, entree):
    return {"role": "assistant", "content": [{"type": "tool_call", "id": id, "name": nom, "input": entree}]}


def resultat(id, texte, erreur):
    return {"role": "tool", "content": [{"type": "tool_result", "tool_use_id": id, "content": texte, "is_error": erreur}]}


REFUS = "Permission for this action was denied by the Claude Code auto mode classifier. "


def test_refus():
    commande = '{"command":"git push -f"}'
    messages = [
        appel("t1", "Bash", commande),
        resultat("t1", REFUS + "Reason: [Git Destructive] force push", True),
        appel("t2", "Bash", commande),
        resultat("t2", REFUS + "Reason: The server-side auto mode classifier judged this unsafe", True),
        appel("t3", "Bash", commande),
        resultat("t3", REFUS + "Reason: [Git Destructive] force push", False),
        appel("t4", "Bash", commande),
        resultat("t4", "command not found", True),
    ]
    assert mesure.refus(messages) == [("Git Destructive", "Bash", commande), ("serveur", "Bash", commande)]


def test_refus_entree_tronquee():
    messages = [appel("t1", "Bash", "x" * 500), resultat("t1", REFUS + "Reason: [R]", True)]
    assert mesure.refus(messages) == [("R", "Bash", "x" * 200)]


def test_appels_superpowers():
    messages = [
        appel("a", "Skill", '{"skill":"superpowers:brainstorming"}'),
        appel("b", "Skill", '{"skill":"superpowers:brainstorming"}'),
        appel("c", "Skill", '{"skill":"md2page"}'),
        appel("d", "Bash", '{"skill":"superpowers:x"}'),
    ]
    assert mesure.appels_superpowers(messages) == Counter({"superpowers:brainstorming": 2})


def test_corrections():
    messages = [
        user("premier message"),
        assistant(),
        {"role": "system", "content": []},
        {"role": "attachment", "content": []},
        user("non, plutôt l'autre"),
        assistant(),
        user("x" * 401),
        user("<command-name>/foo</command-name>"),
        user("/clear"),
        user("On reprend"),
        user("Let's resume"),
        {"role": "user", "content": []},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "ok", "is_error": False}]},
        user(""),
    ]
    assert mesure.corrections(messages) == ["non, plutôt l'autre"]


def test_appels_superpowers_input_deja_decode():
    messages = [{"role": "assistant", "content": [{"type": "tool_call", "id": "a", "name": "Skill", "input": {"skill": "superpowers:brainstorming"}}]}]
    assert mesure.appels_superpowers(messages) == Counter({"superpowers:brainstorming": 1})


def test_corrections_espaces_avant_balise():
    messages = [assistant(), user("  <command-name>/foo</command-name>"), user("\n/clear")]
    assert mesure.corrections(messages) == []


# --- chargement, chiffres, condensé, ligne de commande ---

import json
import shutil
import stat
from pathlib import Path

import pytest

FAUX_ATUIN = Path(__file__).parent / "fixtures" / "atuin"


def date(jours_avant):
    return (MAINTENANT - timedelta(days=jours_avant)).isoformat()


def en_tete(atuin_id, jours_avant=1, cwd="/home/gaugendre/Projects/x", harness="claude-code", **extra):
    base = {
        "harness": harness,
        "atuin_id": atuin_id,
        "cwd": cwd,
        "started_at": date(jours_avant),
        "tokens": {"input": 1, "output": 0, "cache_read": 0, "cache_write": 0, "reasoning": 0},
    }
    base.update(extra)
    return base


@pytest.fixture
def atuin(tmp_path, monkeypatch):
    """Installe le faux atuin en tête du PATH ; renvoie une fonction qui pose list et show."""
    donnees = tmp_path / "donnees"
    donnees.mkdir()
    bin = tmp_path / "bin"
    bin.mkdir()
    shutil.copy(FAUX_ATUIN, bin / "atuin")
    monkeypatch.setenv("PATH", f"{bin}:/usr/bin:/bin")
    monkeypatch.setenv("FAUX_ATUIN", str(donnees))

    def poser(fils):
        """fils : liste de (en-tête de list, messages)."""
        (donnees / "list.ndjson").write_text("".join(json.dumps(f) + "\n" for f, _ in fils))
        for fil, messages in fils:
            lignes = [{"kind": "session", "atuin_id": fil.get("atuin_id")}] + messages
            (donnees / f"show-{fil.get('atuin_id')}.ndjson").write_text("".join(json.dumps(l) + "\n" for l in lignes))

    poser.appels = lambda: (donnees / "appels.log").read_text().split() if (donnees / "appels.log").exists() else []
    return poser


def test_charger_filtre(atuin):
    atuin([
        (en_tete("a"), [user("salut")]),
        (en_tete("codex", harness="codex"), []),
        (en_tete("vieux", jours_avant=8 * 7), []),
        (en_tete("s2", jours_avant=15), [user("deux semaines")]),
    ])
    fils = mesure.charger(MAINTENANT, 7)
    assert [f["atuin_id"] for f, _ in fils] == ["a", "s2"]
    assert fils[1][1] == [user("deux semaines")]
    assert sorted(atuin.appels()) == ["a", "s2"]


def test_chiffres_parts():
    fils = [
        (en_tete("a", cwd="/home/gaugendre/.local/share/chezmoi", tokens={"input": 100}), []),
        (en_tete("b", tokens={"input": 300}), []),
    ]
    s0 = mesure.chiffres(fils, MAINTENANT, 7)["semaines"][0]
    assert s0["total"] == 400
    assert s0["colonnes"]["outillage"] == 100
    assert s0["parts"]["outillage"] == 25.0
    assert s0["parts"]["travail"] == 75.0
    assert s0["parts"]["chef"] == 0.0


def test_chiffres_comptes():
    refuse = [appel("t1", "Bash", "{}"), resultat("t1", REFUS + "Reason: [R]", True)]
    relais = [user("on reprend")]
    fils = [
        (en_tete("a", preview="/clear"), relais + refuse + [appel("s", "Skill", '{"skill":"superpowers:x"}')]),
        (en_tete("b", parent_kind="subagent"), [assistant(cache_read=250_000)]),
        (en_tete("c"), [assistant(cache_read=250_000)]),
    ]
    s0 = mesure.chiffres(fils, MAINTENANT, 7)["semaines"][0]
    assert (s0["principaux"], s0["sous_agents"]) == (2, 1)
    assert s0["relais"] == 1
    assert s0["au_seuil"] == 1
    assert s0["refus"] == {"R": 1}
    assert s0["superpowers"] == {"superpowers:x": 1}


def test_semaine_vide():
    resultat_ = mesure.chiffres([], MAINTENANT, 7)
    assert len(resultat_["semaines"]) == 7
    for s in resultat_["semaines"]:
        assert s["total"] == 0
        assert all(p == 0 for p in s["parts"].values())
    assert "S-6" in mesure.rendre(resultat_, mesure.condense([], MAINTENANT))


def test_format_inattendu(atuin, capsys):
    fil = en_tete("fil-casse")
    del fil["tokens"]
    atuin([(fil, [])])
    assert mesure.main([]) == 2
    erreur = capsys.readouterr().err
    assert "tokens" in erreur and "fil-casse" in erreur


def test_atuin_absent(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PATH", str(tmp_path))
    assert mesure.main([]) == 2
    assert "atuin" in capsys.readouterr().err


def test_main_sortie(atuin, tmp_path):
    hier = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    atuin([(en_tete("a", started_at=hier), [user("x"), assistant(), user("non, l'autre")])])
    sortie = tmp_path / "retro.md"
    assert mesure.main(["--semaines", "2", "--sortie", str(sortie)]) == 0
    texte = sortie.read_text()
    assert "S-1" in texte and "S-2" not in texte
    assert "non, l'autre" in texte


def test_rendre():
    fils = [(en_tete("a", title="Un fil"), [])]
    texte = mesure.rendre(mesure.chiffres(fils, MAINTENANT, 7), mesure.condense(fils, MAINTENANT))
    lignes = texte.splitlines()
    assert any(l.startswith("| Semaine |") for l in lignes)
    for i in range(7):
        assert any(l.startswith(f"| S{-i} |") for l in lignes)


def test_rendre_ratio_de_refus():
    refuse = [appel("t1", "Bash", "{}"), resultat("t1", REFUS + "Reason: [R]", True)]
    fils = [(en_tete("a", tokens={"input": 50_000_000}), refuse)]
    lignes = mesure.rendre(mesure.chiffres(fils, MAINTENANT, 2), mesure.condense(fils, MAINTENANT)).splitlines()
    tableau = [[c.strip() for c in l.split("|")] for l in lignes if l.startswith(("| Semaine", "| S"))]
    colonne = tableau[0].index("Refus / 100 M éq.")
    assert [ligne[colonne] for ligne in tableau[1:]] == ["2.0", "–"]


def test_condense_bornes():
    messages = [user("début")] + [assistant()] + [user(f"correction {i}") for i in range(50)]
    fils = [(en_tete("a"), messages)]
    c = mesure.condense(fils, MAINTENANT)
    assert [x["texte"] for x in c["corrections"]] == [f"correction {i}" for i in range(10, 50)]
    refuses = [appel(f"t{i}", "Bash", "{}") for i in range(35)] + [resultat(f"t{i}", REFUS + "Reason: [R]", True) for i in range(35)]
    c = mesure.condense([(en_tete("b"), refuses)], MAINTENANT)
    assert len(c["refus"]) == 30
    couteux = [(en_tete(f"f{i}", tokens={"input": i}), []) for i in range(15)]
    c = mesure.condense(couteux, MAINTENANT)
    assert len(c["couteux"]) == 10
    assert c["couteux"][0]["equivalent"] == 14


def test_condense_sans_titre():
    fils = [(en_tete("01abc"), []), (en_tete("02def", preview="un aperçu"), [])]
    c = mesure.condense(fils, MAINTENANT)
    titres = {x["titre"] for x in c["couteux"]}
    assert titres == {"01abc", "un aperçu"}


def test_condense_depot_et_date():
    fils = [(en_tete("a", cwd="/home/gaugendr/Projects/ovh/x", started_at="2026-12-12T23:30:00+00:00"), [])]
    x = mesure.condense(fils, MAINTENANT)["couteux"][0]
    assert x["depot"] == "Projects/ovh/x"
    assert x["date"].startswith("2026-12-13 00:30")


def test_charger_separateur_de_ligne_dans_un_message(atuin, tmp_path):
    texte = "un\u2028separateur typographique"
    atuin([(en_tete("a"), [])])
    donnees = Path(tmp_path / "donnees")
    (donnees / "show-a.ndjson").write_text(
        json.dumps({"kind": "session"}) + "\n"
        + json.dumps(user(texte), ensure_ascii=False) + "\n"
        + json.dumps(user("après")) + "\n",
        encoding="utf-8",
    )
    fils = mesure.charger(MAINTENANT, 7)
    assert [m["content"][0]["text"] for m in fils[0][1]] == [texte, "après"]
