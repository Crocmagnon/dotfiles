#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Ouvre les brouillons de signalement dans Thunderbird. Rien n'est envoyé.

Le fichier JSON : {"pieces_jointes": [chemin, …], "brouillons": [{"a", "cc", "objet", "corps",
"pieces_jointes" (remplace la liste commune)}]}. Les chemins relatifs partent du fichier JSON.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

PAUSE = 3
CHAMPS = {"a", "cc", "objet", "corps", "pieces_jointes"}


class Erreur(Exception):
    pass


def sans_controle(texte: str, admis: str = "") -> bool:
    return all(c in admis or not unicodedata.category(c).startswith("C") for c in texte)


def chemins(liste, base: Path) -> list[Path]:
    if not isinstance(liste, list) or not all(isinstance(c, str) and c and sans_controle(c) for c in liste):
        raise Erreur("pieces_jointes doit être une liste de chemins")
    resolus = [(base / c).resolve() for c in liste]
    for chemin in resolus:
        if not chemin.is_file():
            raise Erreur(f"pièce jointe introuvable : {chemin}")
    return resolus


def charger(fichier: Path) -> list[dict]:
    """Valide tout le fichier avant qu'une seule fenêtre ne s'ouvre."""
    try:
        donnees = json.loads(fichier.read_text(encoding="utf-8"))
    except (OSError, ValueError) as erreur:
        raise Erreur(f"{fichier} illisible : {erreur}") from None
    if not isinstance(donnees, dict) or set(donnees) - {"pieces_jointes", "brouillons"}:
        raise Erreur("attendu : un objet avec « brouillons » et « pieces_jointes »")
    if not isinstance(donnees.get("brouillons"), list) or not donnees["brouillons"]:
        raise Erreur("aucun brouillon")
    base = fichier.resolve().parent
    communes = chemins(donnees.get("pieces_jointes", []), base)
    brouillons = []
    for n, brouillon in enumerate(donnees["brouillons"], 1):
        if not isinstance(brouillon, dict) or set(brouillon) - CHAMPS:
            raise Erreur(f"brouillon {n} : champs admis : {', '.join(sorted(CHAMPS))}")
        for champ in ("a", "cc", "objet", "corps"):
            valeur = brouillon.get(champ, "")
            if not isinstance(valeur, str) or (champ != "cc" and not valeur.strip()):
                raise Erreur(f"brouillon {n} : champ « {champ} » manquant ou invalide")
            if not sans_controle(valeur, "\n\t" if champ == "corps" else ""):
                raise Erreur(f"brouillon {n} : caractère de contrôle dans « {champ} »")
        if "'" in brouillon["a"] + brouillon.get("cc", ""):
            raise Erreur(f"brouillon {n} : apostrophe dans une adresse")
        if re.search(r"(?i)https?://", brouillon["objet"] + "\n" + brouillon["corps"]):
            raise Erreur(f"brouillon {n} : lien actif, à écrire hxxps://exemple[.]com/")
        jointes = brouillon.get("pieces_jointes")
        brouillons.append(
            {
                "a": brouillon["a"],
                "cc": brouillon.get("cc", ""),
                # L'analyseur de -compose ne sait pas échapper l'apostrophe.
                "objet": brouillon["objet"].replace("'", "’"),
                "corps": brouillon["corps"].replace("'", "’"),
                "pieces_jointes": communes if jointes is None else chemins(jointes, base),
            }
        )
    return brouillons


def argument_compose(brouillon: dict) -> str:
    champs = {
        "to": brouillon["a"],
        "cc": brouillon["cc"],
        "subject": brouillon["objet"],
        "body": brouillon["corps"],
        # as_uri encode les virgules et les apostrophes, qui couperaient la liste.
        "attachment": ",".join(p.as_uri() for p in brouillon["pieces_jointes"]),
        "format": "2",
    }
    return ",".join(f"{cle}='{valeur}'" for cle, valeur in champs.items() if valeur)


def afficher(brouillon: dict) -> None:
    print(f"À : {brouillon['a']}")
    if brouillon["cc"]:
        print(f"Cc : {brouillon['cc']}")
    print(f"Objet : {brouillon['objet']}")
    print(f"Pièces jointes : {', '.join(map(str, brouillon['pieces_jointes'])) or 'aucune'}")
    print(f"\n{brouillon['corps']}\n" + "-" * 72)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("fichier", type=Path, metavar="FICHIER.json")
    parser.add_argument("--afficher", action="store_true", help="afficher sans rien ouvrir")
    args = parser.parse_args(argv)
    try:
        brouillons = charger(args.fichier)
        if args.afficher:
            for brouillon in brouillons:
                afficher(brouillon)
            return 0
        if not shutil.which("thunderbird"):
            raise Erreur("thunderbird introuvable")
        for i, brouillon in enumerate(brouillons):
            if i:
                time.sleep(PAUSE)
            subprocess.Popen(
                ["thunderbird", "-compose", argument_compose(brouillon)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
    except (Erreur, OSError) as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 1
    print(f"{len(brouillons)} brouillon(s) ouvert(s), rien n'est envoyé.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
