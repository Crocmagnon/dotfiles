#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Mesures de la rétro hebdomadaire : fonctions pures sur les fils et messages d'atuin.

Lecture seule, bibliothèque standard uniquement. Les dicts ont le format de
`atuin threads show --style ndjson`.
"""
import json
import re
from collections import Counter
from datetime import datetime, timedelta

# Poids d'un token en équivalent entrée (rapport des tarifs). Le raisonnement est déjà compris
# dans la sortie.
POIDS = {"input": 1.0, "output": 5.0, "cache_write": 1.25, "cache_read": 0.1, "reasoning": 0.0}
SEUIL_CONTEXTE = 200_000

# Préfixes de cwd, comparés avec le « / » final.
PREFIXES_OUTILLAGE = (
    "/home/gaugendre/.local/share/chezmoi/",
    "/home/gaugendr/.local/share/chezmoi/",
    "/home/gaugendr/Projects/codeberg/Crocmagnon/dotfiles/",
    "/home/gaugendre/Projects/codeberg.org/Crocmagnon/arch-config/",
    "/home/gaugendre/Projects/github.com/Crocmagnon/arch-config/",
)
PREFIXES_CHEF = (
    "/home/gaugendre/Projects/github.com/Crocmagnon/chef-board/",
    "/home/gaugendre/Projects/github.com/Crocmagnon/claude-chef-ui/",
    "/home/gaugendr/Projects/local/gaugendr/chef/",
)
PREFIXE_BUREAU = "/home/gaugendr/"
PREFIXE_MAISON = "/home/gaugendre/"

REPRISES = {"let's resume", "on reprend"}
TAILLE_MAX_CORRECTION = 400
TAILLE_MAX_ENTREE = 200
DEBUT_REFUS = "Permission for this action was denied by the Claude Code auto mode classifier."
RAISON = re.compile(r"Reason: \[([^\]]*)\]")


def equivalent(tokens: dict[str, int]) -> float:
    """Tokens en équivalent entrée ; les clés absentes comptent pour 0."""
    return sum(POIDS[genre] * tokens.get(genre, 0) for genre in POIDS)


def _sous(cwd: str, prefixes: tuple[str, ...] | str) -> bool:
    if isinstance(prefixes, str):
        prefixes = (prefixes,)
    return (cwd.rstrip("/") + "/").startswith(prefixes)


def colonne(cwd: str) -> str:
    if _sous(cwd, PREFIXES_OUTILLAGE):
        return "outillage"
    if _sous(cwd, PREFIXES_CHEF):
        return "chef"
    return "travail"


def monde(cwd: str) -> str:
    if _sous(cwd, PREFIXE_BUREAU):
        return "bureau"
    if _sous(cwd, PREFIXE_MAISON):
        return "maison"
    return "autre"


def semaine(started_at: datetime, maintenant: datetime) -> int:
    """0 pour les 7 derniers jours, 1 pour les 7 d'avant, etc. ; un fil du futur compte pour 0."""
    return max(0, (maintenant - started_at) // timedelta(days=7))


def est_principal(fil: dict) -> bool:
    return fil.get("parent_kind") in (None, "fork")


def pic_contexte(messages: list[dict]) -> int:
    """Plus gros contexte (entrée + cache lu + cache écrit) vu par un message assistant."""
    pic = 0
    for message in messages:
        tokens = message.get("tokens")
        if message.get("role") == "assistant" and tokens:
            pic = max(pic, tokens.get("input", 0) + tokens.get("cache_read", 0) + tokens.get("cache_write", 0))
    return pic


def _textes(message: dict) -> list[str]:
    return [b.get("text", "") for b in message.get("content") or [] if b.get("type") == "text"]


def _est_reprise(texte: str) -> bool:
    return texte.strip().lower() in REPRISES


def est_relais(fil: dict, messages: list[dict]) -> bool:
    """Fil ouvert par /clear, dont un message utilisateur dit « on reprend »."""
    if fil.get("preview") != "/clear":
        return False
    return any(
        _est_reprise(texte) for m in messages if m.get("role") == "user" for texte in _textes(m)
    )


def refus(messages: list[dict]) -> list[tuple[str, str, str]]:
    """Refus du classifieur du mode auto : (raison, outil refusé, son input tronqué)."""
    appels = {
        b["id"]: b
        for m in messages
        for b in m.get("content") or []
        if b.get("type") == "tool_call"
    }
    trouves = []
    for m in messages:
        for b in m.get("content") or []:
            if b.get("type") != "tool_result" or b.get("is_error") is not True:
                continue
            texte = b.get("content")
            if not isinstance(texte, str) or not texte.startswith(DEBUT_REFUS):
                continue
            correspondance = RAISON.search(texte)
            raison = correspondance.group(1) if correspondance else "serveur"
            appel = appels.get(b.get("tool_use_id"), {})
            entree = appel.get("input", "")
            if not isinstance(entree, str):
                entree = json.dumps(entree)
            trouves.append((raison, appel.get("name", "?"), entree[:TAILLE_MAX_ENTREE]))
    return trouves


def appels_superpowers(messages: list[dict]) -> Counter[str]:
    compte: Counter[str] = Counter()
    for m in messages:
        for b in m.get("content") or []:
            if b.get("type") != "tool_call" or b.get("name") != "Skill":
                continue
            entree = b.get("input") or "{}"
            try:
                if isinstance(entree, str):
                    entree = json.loads(entree)
                nom = entree.get("skill", "")
            except (ValueError, AttributeError):
                continue
            if isinstance(nom, str) and nom.startswith("superpowers:"):
                compte[nom] += 1
    return compte


def corrections(messages: list[dict]) -> list[str]:
    """Messages courts de l'utilisateur après au moins une réponse de l'assistant."""
    trouvees = []
    assistant_vu = False
    for m in messages:
        role = m.get("role")
        if role == "assistant":
            assistant_vu = True
        elif role == "user" and assistant_vu:
            for texte in _textes(m):
                if (
                    1 <= len(texte) <= TAILLE_MAX_CORRECTION
                    and not texte.lstrip().startswith(("<", "/"))
                    and not _est_reprise(texte)
                ):
                    trouvees.append(texte)
                    break
    return trouvees
