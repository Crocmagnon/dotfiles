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
