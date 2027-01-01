import json
import os

import pytest
import veille

SHELL = "/bin/bash -c source /home/x/.claude/shell-snapshots/snapshot-bash-abc.sh 2>/dev/null || true"


@pytest.fixture
def maintenant(monkeypatch):
    monkeypatch.setattr(veille.time, "time", lambda: 1_000_000.0)
    return 1_000_000.0


def session(pid, etat, nom="reader-kobo"):
    return {"pid": pid, "nom": nom, "etat": etat, "depuis": 0}


@pytest.mark.parametrize("etat", ["idle", "waiting"])
def test_session_arretee(etat, maintenant):
    assert veille.au_travail([session(1, etat)], [], maintenant) == []


@pytest.mark.parametrize("etat", ["busy", "shell", "nouvel-etat", "illisible"])
def test_session_au_travail(etat, maintenant):
    assert len(veille.au_travail([session(1, etat)], [], maintenant)) == 1


def test_commande_de_fond_d_une_session_inactive(maintenant):
    [raison] = veille.au_travail([session(1, "idle")], [(1, SHELL)], maintenant)
    assert raison.startswith("reader-kobo (commande en cours")


@pytest.mark.parametrize(("silence", "compte"), [(77 * 60, True), (2 * 3600 - 1, True), (2 * 3600, False)])
@pytest.mark.parametrize(("etat", "processus"), [("shell", []), ("idle", [(1, SHELL)])])
def test_commande_de_fond_qui_attend_dans_le_silence(etat, processus, silence, compte, maintenant):
    """01/01 : une commande attendait la fermeture d'une issue, toutes les sessions étaient arrêtées."""
    assert bool(veille.au_travail([session(1, etat)], processus, maintenant - silence)) == compte


@pytest.mark.parametrize("etat", ["busy", "nouvel-etat", "illisible"])
@pytest.mark.parametrize("processus", [[], [(1, SHELL)]])
def test_session_au_travail_sans_limite_de_silence(etat, processus, maintenant):
    assert len(veille.au_travail([session(1, etat)], processus, maintenant - 10 * 3600)) == 1


@pytest.mark.parametrize(("silence", "compte"), [(77 * 60, True), (2 * 3600, False)])
def test_observer_mesure_le_silence(silence, compte, maintenant, monkeypatch):
    monkeypatch.setattr(veille, "lire_sessions", lambda: [session(1, "shell")])
    monkeypatch.setattr(veille, "lire_processus", lambda: [])
    monkeypatch.setattr(veille, "derniere_ecriture", lambda: maintenant - silence)
    travail, activite = veille.observer()
    assert (bool(travail), activite) == (compte, maintenant - silence)


def test_serveurs_lsp_et_mcp_ignores(maintenant):
    processus = [(1, "rust-analyzer"), (1, "/tmp/.mount_x/usr/bin/solidcraft --cli mcp"), (99, SHELL)]
    assert veille.au_travail([session(1, "idle")], processus, maintenant) == []


def test_lire_sessions(tmp_path):
    (tmp_path / "sessions").mkdir()
    (tmp_path / "proc/10").mkdir(parents=True)
    (tmp_path / "proc/12").mkdir()
    (tmp_path / "proc/13").mkdir()
    (tmp_path / "proc/10/stat").write_text("10 (claude (x)) S " + " ".join(str(n) for n in range(4, 30)))
    (tmp_path / "proc/13/stat").write_text("13 (autre) S " + " ".join(str(n) for n in range(4, 30)))
    ecrire = lambda nom, texte: (tmp_path / "sessions" / nom).write_text(texte)
    ecrire("10.json", json.dumps({"pid": 10, "name": "a", "status": "idle", "statusUpdatedAt": 5000, "procStart": 22}))
    ecrire("11.json", json.dumps({"pid": 11, "name": "morte", "status": "busy"}))
    ecrire("12.json", '{"pid": 12, "na')
    ecrire("13.json", json.dumps({"pid": 13, "name": "PID repris", "status": "busy", "procStart": "999"}))
    ecrire("10.abc.key", "secret")
    sessions = sorted(veille.lire_sessions(tmp_path, tmp_path / "proc"), key=lambda s: s["pid"])
    assert [(s["nom"], s["etat"], s["depuis"]) for s in sessions] == [("a", "idle", 5.0), ("12", "illisible", 0.0)]


def test_sous_agent_d_avant_un_clear(tmp_path):
    ancien = tmp_path / "projects/depot/ancienne-session/subagents/agent-1.jsonl"
    courante = tmp_path / "projects/depot/session-courante.jsonl"
    ancien.parent.mkdir(parents=True)
    for fichier, date in ((ancien, 2000), (courante, 1000)):
        fichier.touch()
        os.utime(fichier, (date, date))
    assert veille.derniere_ecriture(tmp_path) == 2000


def test_transcription_touchee_sans_ecriture(tmp_path):
    """Claude Code met à jour chaque heure la date du fichier d'une session inactive."""
    (tmp_path / "projects/depot").mkdir(parents=True)
    fichier = tmp_path / "projects/depot/s.jsonl"
    fichier.write_text('{"timestamp":"2026-12-28T10:00:00.000Z","content":"cite \\"timestamp\\":\\"2026-12-30T10:00:00.000Z\\""}\n'
                       '{"type":"last-prompt"}\n')
    assert veille.derniere_ecriture(tmp_path) == 1798452000


def test_dates_imbriquees_illisible_ou_future(tmp_path):
    fichier = tmp_path / "s.jsonl"
    fichier.write_text('{"r":{"timestamp":"10:42:07"},"timestamp":"2026-12-28T10:00:00Z"}\n')
    assert veille.date_du_contenu(fichier) == 1798452000
    fichier.write_text('{"r":{"timestamp":"2099-01-01T10:00:00Z"},"timestamp":"2026-12-28T10:00:00Z"}\n')
    assert veille.date_du_contenu(fichier) == fichier.stat().st_mtime


def test_processus_sans_titre(monkeypatch):
    sortie = f"      1 {SHELL}\n      2  \n      3\n"
    monkeypatch.setattr(veille.subprocess, "run", lambda *_, **__: type("R", (), {"stdout": sortie}))
    assert veille.lire_processus()[0] == (1, SHELL)


class Monde:
    """Horloge, sessions et notification simulées."""

    def __init__(self, monkeypatch):
        self.t = 1_000_000.0
        self.activite = self.t
        self.travail = []
        self.endormi = 0.0
        self.evenements = {}  # instant relatif au début → action
        self.debut = self.t
        self.notifications = []
        self.bouton = False
        self.pendant_observation = None
        self.commandes = []
        monde = self

        class Annonce:
            def __init__(self, texte):
                monde.notifications.append(texte)

            def annulee(self):
                return monde.bouton

            def remplacer(self, texte):
                monde.notifications.append(texte)

        def lancer(commande, **_):
            monde.commandes.append((commande, monde.t - monde.debut))
            return type("R", (), {"returncode": 0})

        monkeypatch.setattr(veille, "Annonce", Annonce)
        monkeypatch.setattr(veille, "observer", self.observer)
        monkeypatch.setattr(veille, "temps_endormi", lambda: self.endormi)
        monkeypatch.setattr(veille.time, "time", lambda: self.t)
        monkeypatch.setattr(veille.time, "sleep", self.dormir)
        monkeypatch.setattr(veille.subprocess, "run", lancer)
        monkeypatch.setattr(veille.sys, "argv", ["veille"])

    def observer(self):
        if self.pendant_observation:
            self.pendant_observation()
        return self.travail, self.activite

    def dormir(self, duree):
        self.t += duree
        for quand in sorted(q for q in self.evenements if q <= self.t - self.debut):
            self.evenements.pop(quand)()


@pytest.fixture
def monde(monkeypatch):
    return Monde(monkeypatch)


def test_veille_apres_le_calme_et_le_delai(monde):
    assert veille.main() == 0
    [(commande, quand)] = monde.commandes
    assert commande == ["systemctl", "suspend"]
    assert veille.CALME + veille.DELAI <= quand < veille.CALME + veille.DELAI + veille.PAUSE + 2


def test_pas_de_veille_tant_qu_une_session_travaille(monde):
    monde.travail = ["reader-kobo"]

    def fini():
        monde.travail, monde.activite = [], monde.t

    monde.evenements[7200] = fini
    veille.main()
    assert monde.commandes[0][1] >= 7200 + veille.CALME + veille.DELAI


def test_reprise_pendant_le_delai(monde):
    def reprise():
        monde.activite = monde.t

    monde.evenements[veille.CALME + 60] = reprise
    veille.main()
    assert any("Repoussée" in n for n in monde.notifications)
    assert len(monde.commandes) == 1
    assert monde.commandes[0][1] >= 2 * veille.CALME + 60 + veille.DELAI


def test_bouton_annuler(monde):
    monde.evenements[veille.CALME + 60] = lambda: setattr(monde, "bouton", True)
    assert veille.main() == 0
    assert monde.commandes == []
    assert monde.notifications[-1] == "Annulée."


@pytest.mark.parametrize("quand", [60, veille.CALME + 60])
def test_ctrl_c(monde, quand):
    def ctrl_c():
        raise KeyboardInterrupt

    monde.evenements[quand] = ctrl_c
    assert veille.main() == 0
    assert monde.commandes == []


@pytest.mark.parametrize("quand", [60, veille.CALME + 60])
def test_pc_deja_endormi_puis_reveille(monde, quand):
    def reveil():
        monde.t += 8 * 3600
        monde.endormi = 8 * 3600.0

    monde.evenements[quand] = reveil
    assert veille.main() == 0
    assert monde.commandes == []


def test_clic_pendant_la_derniere_verification(monde):
    def clic():
        if monde.t - monde.debut >= veille.CALME + veille.DELAI:
            monde.bouton = True

    monde.pendant_observation = clic
    assert veille.main() == 0
    assert monde.commandes == []


def test_observation_impossible_puis_retablie(monde):
    def echec():
        if monde.t - monde.debut < 3600:
            raise TypeError("fichier interne changé")

    monde.pendant_observation = echec
    veille.main()
    assert monde.commandes[0][1] >= 3600 + veille.DELAI
