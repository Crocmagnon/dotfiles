#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Mesures de la rétro hebdomadaire : fonctions pures sur les fils et messages d'atuin.

Lecture seule, bibliothèque standard uniquement. Les dicts ont le format de
`atuin threads list|show --style ndjson`.
"""
import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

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
CHAMPS_OBLIGATOIRES = ("tokens", "cwd", "started_at", "atuin_id")
MAX_CORRECTIONS, MAX_REFUS, MAX_COUTEUX = 40, 30, 10
COLONNES = ("outillage", "chef", "travail")
MONDES = ("bureau", "maison", "autre")
PARIS = ZoneInfo("Europe/Paris")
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
    return texte.strip().lower().startswith(tuple(REPRISES))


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


class FormatInattendu(Exception):
    """Un en-tête de fil n'a pas la forme attendue : le format d'atuin a sans doute changé."""


def _atuin(*args: str) -> list[dict]:
    sortie = subprocess.run(["atuin", *args, "--style", "ndjson"], capture_output=True, text=True, check=True)
    return [json.loads(ligne) for ligne in sortie.stdout.split("\n") if ligne.strip()]


def _date(fil: dict) -> datetime:
    return datetime.fromisoformat(fil["started_at"])


def charger(maintenant: datetime, semaines: int) -> list[tuple[dict, list[dict]]]:
    """Fils claude-code de la fenêtre, avec tous leurs messages. L'en-tête de `show` est ignoré."""
    fils = []
    for fil in _atuin("threads", "list"):
        if fil.get("harness") != "claude-code":
            continue
        for champ in CHAMPS_OBLIGATOIRES:
            if champ not in fil:
                raise FormatInattendu(f"fil {fil.get('atuin_id', '?')} : champ {champ} absent")
        if semaine(_date(fil), maintenant) >= semaines:
            continue
        messages = _atuin("threads", "show", fil["atuin_id"])[1:]
        fils.append((fil, messages))
    return fils


def _part(valeur: float, total: float) -> float:
    return 100 * valeur / total if total else 0.0


def chiffres(fils: list[tuple[dict, list[dict]]], maintenant: datetime, semaines: int) -> dict:
    """Une entrée par semaine, de 0 (la plus récente) à semaines - 1."""
    par_semaine = [
        {
            "semaine": n,
            "total": 0.0,
            "colonnes": dict.fromkeys(COLONNES, 0.0),
            "mondes": dict.fromkeys(MONDES, 0.0),
            "principaux": 0,
            "sous_agents": 0,
            "au_seuil": 0,
            "relais": 0,
            "refus": Counter(),
            "superpowers": Counter(),
        }
        for n in range(semaines)
    ]
    for fil, messages in fils:
        n = semaine(_date(fil), maintenant)
        if n >= semaines:
            continue
        s = par_semaine[n]
        eq = equivalent(fil["tokens"])
        s["total"] += eq
        s["colonnes"][colonne(fil["cwd"])] += eq
        s["mondes"][monde(fil["cwd"])] += eq
        s["refus"].update(raison for raison, _, _ in refus(messages))
        s["superpowers"].update(appels_superpowers(messages))
        if est_principal(fil):
            s["principaux"] += 1
            s["au_seuil"] += pic_contexte(messages) >= SEUIL_CONTEXTE
            s["relais"] += est_relais(fil, messages)
        else:
            s["sous_agents"] += 1
    for s in par_semaine:
        s["parts"] = {c: _part(v, s["total"]) for c, v in s["colonnes"].items()}
        s["parts_mondes"] = {m: _part(v, s["total"]) for m, v in s["mondes"].items()}
        s["refus"] = dict(s["refus"])
        s["superpowers"] = dict(s["superpowers"])
    return {"semaines": par_semaine}


def _titre(fil: dict) -> str:
    return fil.get("title") or fil.get("preview") or fil["atuin_id"]


def _ligne(fil: dict) -> dict:
    return {
        "titre": _titre(fil),
        "colonne": colonne(fil["cwd"]),
        "depot": re.sub(r"^/home/[^/]+/", "", fil["cwd"]),
        "date": _date(fil).astimezone(PARIS).strftime("%Y-%m-%d %H:%M"),
    }


def condense(fils: list[tuple[dict, list[dict]]], maintenant: datetime) -> dict:
    """Semaine 0 : corrections et refus les plus récents, fils les plus coûteux."""
    recents = sorted((f for f in fils if semaine(_date(f[0]), maintenant) == 0), key=lambda f: _date(f[0]))
    corrigees, refusees = [], []
    for fil, messages in recents:
        if est_principal(fil):
            corrigees += [{**_ligne(fil), "texte": t} for t in corrections(messages)]
        refusees += [
            {**_ligne(fil), "raison": r, "outil": o, "entree": e} for r, o, e in refus(messages)
        ]
    couteux = sorted(recents, key=lambda f: equivalent(f[0]["tokens"]), reverse=True)[:MAX_COUTEUX]
    return {
        "corrections": corrigees[-MAX_CORRECTIONS:],
        "refus": refusees[-MAX_REFUS:],
        "couteux": [{**_ligne(f), "equivalent": equivalent(f["tokens"])} for f, _ in couteux],
    }


def _une_ligne(texte: str) -> str:
    return " ".join(texte.split())


def _tete(x: dict) -> str:
    return f"{x['date']} · {x['colonne']} · {x['depot']} · {_une_ligne(x['titre'])}"


def rendre(chiffres: dict, condense: dict) -> str:
    semaines = chiffres["semaines"]
    sortie = [
        "# Mesures de la semaine",
        "",
        "| Semaine | Total (M éq.) | % outillage | % chef | % travail | % bureau | % maison "
        "| Au seuil | Relais | Refus | Refus / 100 M éq. | Appels superpowers |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s in semaines:
        p, pm = s["parts"], s["parts_mondes"]
        refuses = sum(s["refus"].values())
        taux = f"{refuses / s['total'] * 1e8:.1f}" if s["total"] else "–"
        sortie.append(
            f"| S{-s['semaine']} | {s['total'] / 1e6:.1f} | {p['outillage']:.1f} | {p['chef']:.1f} "
            f"| {p['travail']:.1f} | {pm['bureau']:.1f} | {pm['maison']:.1f} | {s['au_seuil']} "
            f"| {s['relais']} | {refuses} | {taux} | {sum(s['superpowers'].values())} |"
        )
    if semaines:
        s0 = semaines[0]
        sortie += ["", "## Refus par raison (S0)", ""]
        sortie += [f"- {raison} : {n}" for raison, n in sorted(s0["refus"].items(), key=lambda kv: -kv[1])] or ["- aucun"]
        sortie += ["", "## Appels superpowers par skill (S0)", ""]
        sortie += [f"- {nom} : {n}" for nom, n in sorted(s0["superpowers"].items(), key=lambda kv: -kv[1])] or ["- aucun"]
    sortie += ["", "## Corrections récentes (S0)", ""]
    sortie += [f"- {_tete(x)} : « {_une_ligne(x['texte'])} »" for x in condense["corrections"]] or ["- aucune"]
    sortie += ["", "## Refus récents (S0)", ""]
    sortie += [
        f"- {_tete(x)} : [{x['raison']}] {x['outil']} {_une_ligne(x['entree'])}" for x in condense["refus"]
    ] or ["- aucun"]
    sortie += ["", "## Fils les plus coûteux (S0)", ""]
    sortie += [f"- {_tete(x)} : {x['equivalent'] / 1e6:.1f} M éq." for x in condense["couteux"]] or ["- aucun"]
    return "\n".join(sortie) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mesures de la rétro hebdomadaire.")
    parser.add_argument("--semaines", type=int, default=7)
    parser.add_argument("--sortie", help="fichier de sortie (défaut : sortie standard)")
    args = parser.parse_args(argv)
    maintenant = datetime.now(timezone.utc)
    try:
        fils = charger(maintenant, args.semaines)
    except FileNotFoundError:
        print("atuin est introuvable dans le PATH", file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as erreur:
        print(f"atuin a échoué : {erreur.stderr.strip()}", file=sys.stderr)
        return 2
    except FormatInattendu as erreur:
        print(erreur, file=sys.stderr)
        return 2
    texte = rendre(chiffres(fils, maintenant, args.semaines), condense(fils, maintenant))
    if args.sortie:
        with open(args.sortie, "w", encoding="utf-8") as f:
            f.write(texte)
    else:
        sys.stdout.write(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())
