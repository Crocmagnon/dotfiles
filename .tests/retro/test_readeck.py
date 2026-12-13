import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "dot_claude/skills/retro/executable_readeck.py"


def charger_module():
    spec = importlib.util.spec_from_file_location("readeck", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


JETON = "jeton-secret-xyz"


def signet(i):
    return {
        "id": f"id{i}",
        "title": f"Titre {i}",
        "created": f"2026-12-1{i}T10:00:00Z",
        "url": f"https://exemple.org/article-{i}",
    }


@pytest.fixture
def serveur(tmp_path, monkeypatch):
    etat = {"requetes": [], "signets": [signet(1), signet(2), signet(3)], "statut": 200}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            etat["requetes"].append((url.path, parse_qs(url.query), self.headers.get("Authorization")))
            if etat["statut"] != 200:
                self.send_response(etat["statut"])
                if "location" in etat:
                    self.send_header("Location", etat["location"])
                self.end_headers()
                return
            if url.path == "/api/bookmarks":
                q = parse_qs(url.query)
                debut = int(q["offset"][0])
                taille = int(q["limit"][0])
                corps = etat.get("brut") or json.dumps(etat["signets"][debut : debut + taille]).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Total-Count", str(len(etat["signets"])))
                self.end_headers()
                self.wfile.write(corps)
            elif url.path == "/autre-hote":
                etat["suivi"] = True
                self.send_response(200)
                self.end_headers()
            elif url.path.endswith("/article.md"):
                ident = url.path.split("/")[3]
                self.send_response(200)
                self.send_header("Content-Type", "text/markdown")
                self.end_headers()
                hote = f"http://127.0.0.1:{self.server.server_port}"
                self.wfile.write(
                    f"Texte de {ident}\n\n![](<{hote}/bm/ab/{ident}/_resources/x.png>)\n"
                    f"![legende]({hote}/img/image.png) [lien]({hote}/bm/{ident}) {hote}/nu\n".encode()
                )
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, *args):
            pass

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    config = tmp_path / "config"
    config.write_text(f"READECK_URL=http://127.0.0.1:{srv.server_port}\nREADECK_TOKEN={JETON}\n")
    monkeypatch.setenv("READECK_CONFIG", str(config))
    etat["config"] = config
    etat["port"] = srv.server_port
    yield etat
    srv.shutdown()


def test_pagination_sur_deux_pages(serveur, capsys):
    readeck = charger_module()
    readeck.TAILLE_PAGE = 2
    assert readeck.main(["--jours", "7"]) == 0
    sortie = capsys.readouterr().out
    for i in (1, 2, 3):
        assert f"Titre {i}" in sortie
        assert f"Texte de id{i}" in sortie
        assert f"https://exemple.org/article-{i}" in sortie
    offsets = [r[1]["offset"][0] for r in serveur["requetes"] if r[0] == "/api/bookmarks"]
    assert offsets == ["0", "2"]


def test_filtre_et_bearer(serveur):
    readeck = charger_module()
    readeck.main(["--jours", "7"])
    chemin, q, auth = serveur["requetes"][0]
    assert q["labels"] == ["ia"]
    assert q["sort"] == ["-created"]
    assert len(q["range_start"][0]) == 10
    assert auth == f"Bearer {JETON}"


def test_aucun_signet(serveur, capsys):
    serveur["signets"] = []
    readeck = charger_module()
    assert readeck.main([]) == 0
    assert "Aucun" in capsys.readouterr().out


def test_sortie_fichier(serveur, tmp_path, capsys):
    readeck = charger_module()
    cible = tmp_path / "out.md"
    assert readeck.main(["--sortie", str(cible)]) == 0
    assert "Titre 1" in cible.read_text()
    assert capsys.readouterr().out == ""


def test_config_absente(serveur, monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("READECK_CONFIG", str(tmp_path / "absent"))
    assert charger_module().main([]) == 2
    assert capsys.readouterr().err.strip()


def test_cle_manquante(serveur, capsys):
    serveur["config"].write_text("READECK_URL=http://127.0.0.1:1\n")
    assert charger_module().main([]) == 2
    err = capsys.readouterr().err
    assert "READECK_TOKEN" in err
    assert "127.0.0.1" not in err


def test_erreur_http_sans_secret(serveur, capsys):
    serveur["statut"] = 403
    assert charger_module().main([]) == 2
    err = capsys.readouterr().err
    assert "403" in err
    assert "/api/bookmarks" in err
    assert JETON not in err
    assert "127.0.0.1" not in err


def test_hote_de_l_instance_absent_de_la_sortie(serveur, capsys):
    assert charger_module().main([]) == 0
    sortie = capsys.readouterr().out
    assert "127.0.0.1" not in sortie
    assert "Texte de id1" in sortie
    assert "[image]" in sortie


def test_url_mal_formee(serveur, capsys):
    serveur["config"].write_text(f"READECK_URL=127.0.0.1:{serveur['port']}\nREADECK_TOKEN={JETON}\n")
    assert charger_module().main([]) == 2
    err = capsys.readouterr().err
    assert "127.0.0.1" not in err
    assert JETON not in err
    serveur["config"].write_text(f"READECK_URL=http://127.0.0.1:{serveur['port']} x\nREADECK_TOKEN={JETON}\n")
    assert charger_module().main([]) == 2
    assert "127.0.0.1" not in capsys.readouterr().err


def test_redirection_refusee(serveur, capsys):
    serveur["statut"] = 302
    serveur["location"] = f"http://localhost:{serveur['port']}/autre-hote"
    assert charger_module().main([]) == 2
    assert "302" in capsys.readouterr().err
    assert not serveur.get("suivi")
    assert all(r[0] != "/autre-hote" for r in serveur["requetes"])


def test_masque_variante_http_et_hote_nu(serveur, capsys):
    readeck = charger_module()
    texte = "![a](https://127.0.0.1:9/x.png) [l](http://127.0.0.1/y) 127.0.0.1:8080/z 127.0.0.1"
    sortie = readeck.masquer_instance(texte, "http://127.0.0.1:9")
    assert "127.0.0.1" not in sortie
    assert "[image]" in sortie


def test_crochet_non_ferme(serveur):
    readeck = charger_module()
    sortie = readeck.masquer_instance("[texte non ferme et [lien](http://127.0.0.1:9/a) fin", "http://127.0.0.1:9")
    assert sortie == "[texte non ferme et lien fin"


def test_corps_non_json(serveur, capsys):
    serveur["brut"] = b"pas du json"
    assert charger_module().main([]) == 2
    assert "/api/bookmarks" in capsys.readouterr().err


def test_signet_sans_id_et_created_nul(serveur, capsys):
    serveur["signets"] = [{"title": "x", "created": None}]
    assert charger_module().main([]) == 2
    serveur["signets"] = [{"id": "id1", "title": "x", "created": None, "url": "u"}]
    assert charger_module().main([]) == 0


def test_hote_nu_borne(serveur):
    readeck = charger_module()
    sortie = readeck.masquer_instance("voir https://nerd.example.org/x et rd.example/a", "https://rd.example")
    assert "https://nerd.example.org/x" in sortie
    assert "rd.example" not in sortie.replace("nerd.example", "")
