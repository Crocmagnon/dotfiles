#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Articles Readeck étiquetés `ia` ajoutés dans la fenêtre, en Markdown.

Lecture seule, bibliothèque standard uniquement. L'URL de l'instance et le jeton viennent de
`~/.config/readeck/config` et ne sont jamais affichés, ni en sortie ni dans les erreurs.
"""

import argparse
import http.client
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

TAILLE_PAGE = 50
ETIQUETTE = "ia"


class ErreurReadeck(Exception):
    """Erreur dont le message est sûr à afficher (ni hôte ni jeton)."""


def lire_config() -> tuple[str, str]:
    chemin = Path(os.environ.get("READECK_CONFIG") or Path.home() / ".config/readeck/config")
    try:
        lignes = chemin.read_text(encoding="utf-8").splitlines()
    except OSError:
        raise ErreurReadeck("fichier de configuration Readeck introuvable ou illisible") from None
    valeurs = {}
    for ligne in lignes:
        cle, sep, valeur = ligne.partition("=")
        if sep:
            valeurs[cle.strip()] = valeur.strip().strip("'\"")
    for cle in ("READECK_URL", "READECK_TOKEN"):
        if not valeurs.get(cle):
            raise ErreurReadeck(f"clé {cle} absente de la configuration Readeck")
    return valeurs["READECK_URL"].rstrip("/"), valeurs["READECK_TOKEN"]


class _SansRedirection(urllib.request.HTTPRedirectHandler):
    """Une redirection ferait suivre le jeton vers un autre hôte : elle devient une erreur HTTP."""

    def redirect_request(self, *args, **kwargs):
        return None


_OUVREUR = urllib.request.build_opener(_SansRedirection)


def appeler(base: str, jeton: str, chemin: str, params: dict | None = None):
    """Retourne (en-têtes, corps) ; l'erreur ne nomme que le chemin d'API."""
    url = base + chemin + ("?" + urllib.parse.urlencode(params) if params else "")
    try:
        requete = urllib.request.Request(url, headers={"Authorization": f"Bearer {jeton}"})
        with _OUVREUR.open(requete, timeout=30) as reponse:
            return reponse.headers, reponse.read()
    except urllib.error.HTTPError as e:
        raise ErreurReadeck(f"Readeck a répondu {e.code} sur {chemin}") from None
    except (urllib.error.URLError, OSError, ValueError, http.client.HTTPException):
        raise ErreurReadeck(f"Readeck injoignable ou URL invalide sur {chemin}") from None


def lister(base: str, jeton: str, depuis: date) -> list[dict]:
    signets: list[dict] = []
    while True:
        entetes, corps = appeler(
            base,
            jeton,
            "/api/bookmarks",
            {
                "labels": ETIQUETTE,
                "range_start": depuis.isoformat(),
                "sort": "-created",
                "limit": TAILLE_PAGE,
                "offset": len(signets),
            },
        )
        try:
            page = json.loads(corps)
        except ValueError:
            raise ErreurReadeck("réponse non JSON sur /api/bookmarks") from None
        signets += page
        try:
            total = int(entetes.get("Total-Count"))
        except (TypeError, ValueError):
            raise ErreurReadeck("en-tête Total-Count absent ou invalide sur /api/bookmarks") from None
        if not page or len(signets) >= total:
            return signets


def masquer_instance(texte: str, base: str) -> str:
    """Readeck réécrit les images et liens vers sa propre URL : on les remplace, l'hôte ne sort jamais."""
    hote = urllib.parse.urlparse(base).hostname
    if not hote:
        return texte
    cible = rf"\(<?(?:[A-Za-z][A-Za-z0-9+.-]*://)?{re.escape(hote)}[^)]*\)"
    texte = re.sub(rf"!\[[^\[\]]*\]{cible}", "[image]", texte)
    texte = re.sub(rf"\[([^\[\]]*)\]{cible}", r"\1", texte)
    return re.sub(rf"(?:[A-Za-z][A-Za-z0-9+.-]*://)?(?<![\w.-]){re.escape(hote)}(?![\w-])(?::\d+)?", "", texte)


def rendre(base: str, jeton: str, signets: list[dict]) -> str:
    if not signets:
        return "Aucun article Readeck étiqueté `ia` dans la fenêtre.\n"
    blocs = []
    for s in signets:
        try:
            ident = s["id"]
        except (KeyError, TypeError):
            raise ErreurReadeck("signet sans id dans la réponse de /api/bookmarks") from None
        _, corps = appeler(base, jeton, f"/api/bookmarks/{ident}/article.md")
        blocs.append(
            f"## {s.get('title') or ident}\n\n"
            f"Ajouté le {(s.get('created') or '?')[:10]} · {s.get('url') or ''}\n\n"
            f"{masquer_instance(corps.decode('utf-8', 'replace'), base).strip()}\n"
        )
    return "\n".join(blocs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Articles Readeck `ia` de la semaine.")
    parser.add_argument("--jours", type=int, default=7)
    parser.add_argument("--sortie", help="fichier de sortie (défaut : sortie standard)")
    args = parser.parse_args(argv)
    try:
        base, jeton = lire_config()
        texte = rendre(base, jeton, lister(base, jeton, date.today() - timedelta(days=args.jours)))
    except ErreurReadeck as erreur:
        print(erreur, file=sys.stderr)
        return 2
    if args.sortie:
        with open(args.sortie, "w", encoding="utf-8") as f:
            f.write(texte)
    else:
        sys.stdout.write(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
