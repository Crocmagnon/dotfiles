#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Recherche, lit et analyse les spams reçus, depuis le profil Thunderbird.

Lecture seule sur le profil, bibliothèque standard uniquement. Les liens des mails ne sont jamais
ouverts : seuls le DNS et les annuaires RDAP sont interrogés. Le contenu des mails n'est pas fiable.
"""

import argparse
import binascii
import collections
import configparser
import email
import html
import http.client
import ipaddress
import json
import quopri
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email import policy
from email.header import decode_header, make_header
from email.utils import getaddresses, parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path

DOSSIERS_DEFAUT = ("INBOX", "Junk")
DOSSIERS_AUTRES = ("Trash", "Archive", "Sent")
EXPURGE = 0x0008
DELAI = 10
AGENT = "signaler-spam/1.0"
FOURNISSEUR = "migadu.com"
MASQUE = "REDACTED"
INVISIBLES = re.compile("[\u00ad\u034f\u180e\u200b-\u200f\u2028-\u202e\u2060-\u2064\ufeff]")
PROFONDEUR = "MIME trop imbriqué"
# Des domaines différents d'un même opérateur.
MEMES_DOMAINES = {"gmail.com": "google.com", "googlemail.com": "google.com"}


class Erreur(Exception):
    pass


# --- Affichage -------------------------------------------------------------------------------


def nettoyer(texte: str, multiligne: bool = False) -> str:
    """Retire les caractères de contrôle et de formatage (échappements de terminal, bidi)."""
    gardes = "\n\t" if multiligne else ""
    if not multiligne:
        texte = " ".join(texte.split())
    return "".join(c for c in texte if c in gardes or not unicodedata.category(c).startswith("C"))


def defanger(texte: str) -> str:
    def remplacer(m: re.Match) -> str:
        return f"{m[1].replace('t', 'x').replace('T', 'X')}{m[2] or ''}://{m[3].replace('.', '[.]')}"

    return re.sub(r"(?i)(http)(s)?://([^/?#\s\"'<>]*)", remplacer, texte)


# --- Profil Thunderbird ----------------------------------------------------------------------


def trouver_profil(maison: Path | None = None) -> Path:
    maison = maison or Path.home()
    for racine in (maison / ".config/thunderbird", maison / ".thunderbird"):
        if not (racine / "profiles.ini").is_file():
            continue
        installs, profils = configparser.ConfigParser(), configparser.ConfigParser()
        installs.read(racine / "installs.ini", encoding="utf-8")
        profils.read(racine / "profiles.ini", encoding="utf-8")
        candidats = [installs[s].get("Default") for s in installs.sections()]
        candidats += [profils[s].get("Default") for s in profils.sections() if s.startswith("Install")]
        sections = [profils[s] for s in profils.sections() if s.startswith("Profile")]
        candidats += [s.get("Path") for s in sections if s.get("Default") == "1"]
        candidats += [s.get("Path") for s in sections]
        for chemin in candidats:
            if chemin and (racine / chemin).is_dir():
                return racine / chemin
    raise Erreur("profil Thunderbird introuvable (voir --profil)")


def adresse_principale(profil: Path) -> str:
    try:
        texte = (profil / "prefs.js").read_text(encoding="utf-8", errors="replace")
    except OSError:
        raise Erreur(f"prefs.js illisible dans {profil}") from None
    prefs = dict(re.findall(r'^user_pref\("([^"]+)", "([^"]*)"\);', texte, re.M))
    compte = prefs.get("mail.accountmanager.defaultaccount")
    identite = prefs.get(f"mail.account.{compte}.identities", "").split(",")[0]
    adresse = prefs.get(f"mail.identity.{identite}.useremail")
    if not adresse:
        raise Erreur("adresse de l'identité par défaut introuvable dans prefs.js")
    return adresse.lower()


def fichiers_dossier(profil: Path, nom: str) -> list[tuple[str, Path]]:
    """Les fichiers mbox d'un dossier (`Archive`, `Archive/2024`) et de ses sous-dossiers."""
    parties = nom.strip("/").split("/")
    if ".." in parties:
        raise Erreur(f"dossier invalide : {nom}")
    trouves = []
    for compte in sorted((profil / "ImapMail").glob("*/")):
        chemin = compte.joinpath(*[f"{p}.sbd" for p in parties[:-1]], parties[-1])
        if chemin.is_file():
            trouves.append((nom, chemin))
        sbd = chemin.parent / f"{parties[-1]}.sbd"
        if sbd.is_dir():
            for sous in sorted(sbd.iterdir()):
                if sous.is_file() and sous.suffix not in (".msf", ".dat"):
                    trouves.append((f"{nom}/{sous.name}", sous))
    return trouves


def lire_mbox(chemin: Path):
    """Les messages (octets) d'un mbox Thunderbird, lus au fil de l'eau, sans les expurgés."""

    def valide(lignes: list[bytes]) -> bytes | None:
        for ligne in lignes:
            if not ligne.strip():
                break
            if ligne.startswith(b"X-Mozilla-Status:"):
                try:
                    if int(ligne.split(b":", 1)[1], 16) & EXPURGE:
                        return None
                except ValueError:
                    pass
                break
        if lignes and not lignes[-1].strip():
            lignes = lignes[:-1]
        return b"".join(lignes) or None

    with chemin.open("rb") as fichier:
        lignes: list[bytes] = []
        for ligne in fichier:
            if ligne.startswith(b"From - "):
                if brut := valide(lignes):
                    yield brut
                lignes = []
            else:
                lignes.append(ligne)
        if brut := valide(lignes):
            yield brut


# --- Contenu d'un mail -----------------------------------------------------------------------


def analyser_octets(brut: bytes):
    return email.message_from_bytes(brut, policy=policy.compat32)


def partie_entetes(brut: bytes) -> bytes:
    fin = re.search(rb"\r?\n\r?\n", brut)
    return brut[: fin.end()] if fin else brut


def decoder(valeur: str) -> str:
    valeur = re.sub(r"\r?\n(?=[ \t])", "", valeur)
    valeur = valeur.encode("utf-8", "surrogateescape").decode("utf-8", "replace")
    try:
        return str(make_header(decode_header(valeur)))
    except Exception:
        return valeur


def entetes(msg, nom: str) -> list[str]:
    return [decoder(v) for k, v in msg.raw_items() if k.lower() == nom.lower()]


def entete(msg, nom: str) -> str:
    return next(iter(entetes(msg, nom)), "")


def personnes(msg, *noms: str) -> list[tuple[str, str]]:
    """Les couples (nom affiché, adresse) des en-têtes, non décodés."""
    voulus = {n.lower() for n in noms}
    # Décoder avant de découper ferait passer pour des séparateurs les virgules d'un nom encodé.
    brutes = [str(v) for k, v in msg.raw_items() if k.lower() in voulus]
    return [(n, a) for n, a in getaddresses(brutes) if "@" in a]


def adresses(msg, *noms: str) -> list[str]:
    return [a for _, a in personnes(msg, *noms)]


def date_analysee(valeur: str) -> datetime | None:
    try:
        date = parsedate_to_datetime(valeur.strip())
        return (date if date.tzinfo else date.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def date_reception(msg) -> datetime | None:
    """La date du premier Received, posée par le serveur de réception, sinon celle annoncée."""
    for recu in entetes(msg, "Received")[:1]:
        if date := date_analysee(recu.rpartition(";")[2]):
            return date
    return date_analysee(entete(msg, "Date"))


def format_date(date: datetime | None) -> str:
    return f"{date:%Y-%m-%d %H:%M:%S} UTC" if date else "date inconnue"


def texte_partie(partie) -> str:
    contenu = partie.get_payload(decode=True) or b""
    try:
        return contenu.decode(partie.get_content_charset() or "utf-8", "replace")
    except (LookupError, ValueError):
        return contenu.decode("utf-8", "replace")


def parties_texte(msg) -> list[tuple[str, str]]:
    return [
        (p.get_content_type(), texte_partie(p))
        for p in msg.walk()
        if not p.is_multipart() and p.get_content_maintype() == "text" and not p.get_filename()
    ]


class SansHTML(HTMLParser):
    BLOCS = {"br", "p", "div", "tr", "li", "table", "h1", "h2", "h3", "h4"}

    def __init__(self):
        super().__init__()
        self.morceaux: list[str] = []
        self.ignore = 0

    def handle_starttag(self, balise, attributs):
        if balise in ("script", "style"):
            self.ignore += 1
        elif balise in self.BLOCS:
            self.morceaux.append("\n")

    def handle_endtag(self, balise):
        if balise in ("script", "style") and self.ignore:
            self.ignore -= 1

    def handle_data(self, donnees):
        if not self.ignore:
            self.morceaux.append(donnees)


def sans_html(source: str) -> str:
    analyseur = SansHTML()
    try:
        analyseur.feed(source)
        analyseur.close()
    except Exception:
        return source
    lignes = (" ".join(ligne.split()) for ligne in "".join(analyseur.morceaux).splitlines())
    return "\n".join(ligne for ligne in lignes if ligne)


def texte_lisible(msg) -> str:
    parties = parties_texte(msg)
    simples = [t for genre, t in parties if genre != "text/html" and t.strip()]
    return "\n".join(simples or [sans_html(t) for genre, t in parties if genre == "text/html"])


def liens(msg) -> list[str]:
    vus: dict[str, None] = {}
    for genre, texte in parties_texte(msg):
        if genre == "text/html":
            texte = html.unescape(texte)
        for lien in re.findall(r"(?i)https?://[^\s\"'<>\\]+", texte):
            vus.setdefault(lien.rstrip(".,;:!?)]}"), None)
    return list(vus)


# --- Recherche -------------------------------------------------------------------------------


def parcourir(profil: Path, dossiers):
    for nom in dossiers:
        for dossier, chemin in fichiers_dossier(profil, nom):
            for brut in lire_mbox(chemin):
                yield dossier, brut


def chercher(profil: Path, motif: str, depuis: int | None, dossiers, corps: bool) -> list[tuple]:
    try:
        cherche = re.compile(motif, re.I)
    except re.error as erreur:
        raise Erreur(f"motif invalide : {erreur}") from None
    limite = datetime.now(timezone.utc) - timedelta(days=depuis) if depuis is not None else None
    resultats: dict[tuple, list[str]] = {}
    for dossier, brut in parcourir(profil, dossiers):
        msg = analyser_octets(partie_entetes(brut))
        date = date_reception(msg)
        if limite and date and date < limite:
            continue
        champs = [entete(msg, "From"), entete(msg, "Subject")]
        if corps:
            champs += [decoder(str(v)) for _, v in msg.raw_items()]
            try:
                champs += [t for _, t in parties_texte(analyser_octets(brut))]
            except RecursionError:
                identifiant = nettoyer(entete(msg, "Message-ID"))
                print(f"Corps ignoré ({PROFONDEUR}) : {dossier} {identifiant}", file=sys.stderr)
        if any(cherche.search(c) for c in champs):
            # Un mail déplacé peut rester dans le mbox de son ancien dossier : une seule ligne.
            cle = (date, entete(msg, "From"), entete(msg, "Subject"), entete(msg, "Message-ID"))
            dossiers_du_mail = resultats.setdefault(cle, [])
            if dossier not in dossiers_du_mail:
                dossiers_du_mail.append(dossier)
    jamais = datetime.min.replace(tzinfo=timezone.utc)
    tries = sorted(resultats.items(), key=lambda r: r[0][0] or jamais, reverse=True)
    return [(date, ", ".join(d), *reste) for (date, *reste), d in tries]


def resume(resultats: list[tuple]) -> list[tuple[str, int]]:
    """Le nombre de mails par domaine d'expéditeur, du plus fréquent au plus rare."""
    domaines = collections.Counter()
    for _, _, expediteur, _, _ in resultats:
        trouves = re.findall(r"@([^\s<>@\"',;()]+)", expediteur)
        domaines[trouves[-1].lower() if trouves else "(inconnu)"] += 1
    return sorted(domaines.items(), key=lambda d: (-d[1], d[0]))


def normaliser_id(identifiant: str) -> str:
    return identifiant.strip().removeprefix("<").removesuffix(">")


def resoudre(identifiants: list[str], profil: Path | None) -> list[bytes]:
    """Le contenu de chaque argument : un fichier .eml, ou le Message-ID d'un mail du profil."""
    contenus: dict[str, bytes] = {}
    recherches: dict[str, str] = {}
    for argument in identifiants:
        chemin = Path(argument)
        if len(argument) < 255 and chemin.is_file():
            brut = chemin.read_bytes()
            if brut.startswith(b"From "):
                brut = brut.partition(b"\n")[2]
            contenus[argument] = brut
        else:
            recherches[normaliser_id(argument)] = argument
    for dossiers in (DOSSIERS_DEFAUT, DOSSIERS_AUTRES):
        if not recherches:
            break
        if profil is None:
            raise Erreur("profil Thunderbird nécessaire pour chercher un Message-ID")
        trouves: dict[str, list[bytes]] = {}
        for _, brut in parcourir(profil, dossiers):
            identifiant = normaliser_id(entete(analyser_octets(partie_entetes(brut)), "Message-ID"))
            if identifiant in recherches:
                trouves.setdefault(identifiant, []).append(brut)
        for identifiant, copies in trouves.items():
            # Les copies d'un même mail ne diffèrent que par les lignes propres à Thunderbird.
            if len({sans_mozilla(c).strip() for c in copies}) > 1:
                raise Erreur(
                    f"Message-ID ambigu ({len(copies)} mails différents) : {identifiant} ; "
                    "enregistrer le bon en .eml et passer le fichier"
                )
            contenus[recherches.pop(identifiant)] = copies[0]
    if recherches:
        raise Erreur("introuvable (ni fichier, ni Message-ID) : " + ", ".join(recherches.values()))
    return [contenus[a] for a in identifiants]


def afficher_mail(brut: bytes) -> None:
    msg = analyser_octets(brut)
    for nom in ("From", "To", "Date", "Subject", "Reply-To", "Authentication-Results"):
        for valeur in entetes(msg, nom)[: 1 if nom == "Authentication-Results" else None]:
            print(f"{nom}: {defanger(nettoyer(valeur))}")
    noms = [decoder(p.get_filename()) for p in msg.walk() if p.get_filename()]
    if noms:
        print("Pièces jointes : " + ", ".join(nettoyer(n) for n in noms))
    print()
    print(defanger(nettoyer(texte_lisible(msg).replace("\r\n", "\n"), multiligne=True)))


# --- Adresses de l'utilisateur et masquage ---------------------------------------------------


def mes_adresses(msg, principale: str) -> set[str]:
    """Toutes les adresses de l'utilisateur présentes dans le mail, la principale comprise."""
    livraison = {a.lower() for a in adresses(msg, "Delivered-To", "X-Envelope-To", "X-Original-To")}
    livraison.add(principale)
    domaines = {a.rpartition("@")[2] for a in livraison}
    autres = adresses(msg, "To", "Cc")
    for recu in entetes(msg, "Received"):
        autres += re.findall(r"\bfor\s+<?([^\s<>;()]+@[^\s<>;()]+)", recu)
    return livraison | {a.lower() for a in autres if a.lower().rpartition("@")[2] in domaines}


def mes_noms(msg, miennes: set[str]) -> set[str]:
    """Les noms affichés à côté d'une adresse de l'utilisateur, tels qu'écrits dans l'en-tête."""
    return {n for n, a in personnes(msg, "To", "Cc") if a.lower() in miennes and n and "@" not in n}


def occurrences(texte: str, miennes: set[str]):
    """Les (début, séparateur) de chaque adresse, y compris sous sa forme VERP (utilisateur=domaine).

    Le motif ne porte que sur les domaines : une branche par adresse serait quadratique.
    """
    par_domaine: dict[str, set[str]] = {}
    for adresse in miennes:
        local, _, domaine = adresse.lower().rpartition("@")
        par_domaine.setdefault(domaine, set()).add(local)
    domaines = "|".join(map(re.escape, sorted(par_domaine, key=len, reverse=True)))
    longueurs = {d: sorted(set(map(len, locaux)), reverse=True) for d, locaux in par_domaine.items()}
    plus_long = max(max(n) for n in longueurs.values())
    for m in re.finditer(rf"[@=]({domaines})(?![A-Za-z0-9-]|\.[A-Za-z0-9])", texte, re.I):
        domaine = m[1].lower()
        avant = texte[max(0, m.start() - plus_long) : m.start()].lower()
        for n in longueurs.get(domaine, ()):
            if n <= len(avant) and avant[-n:] in par_domaine[domaine]:
                yield m.start() - n, m.start()
                break


def masquer(texte: str, miennes: set[str]) -> str:
    morceaux, fin = [], 0
    for debut, separateur in occurrences(texte, miennes):
        morceaux += [texte[fin:debut], MASQUE]
        fin = separateur
    return "".join(morceaux) + texte[fin:]


def masquer_noms(texte: str, noms: set[str]) -> str:
    """Masque les noms dans les seuls en-têtes To et Cc."""
    fin = re.search(r"\r?\n\r?\n", texte)
    coupe = fin.start() if fin else len(texte)
    tete = texte[:coupe]

    def remplacer(m: re.Match) -> str:
        valeur = m[2]
        # Des centaines de noms : tout l'en-tête plutôt qu'une recherche par nom.
        if len(noms) > 100:
            return f"{m[1]} {MASQUE}"
        for nom in sorted(noms, key=len, reverse=True):
            # Un nom peut être plié sur plusieurs lignes.
            motif = r"\s+".join(map(re.escape, nom.split()))
            valeur = re.sub(motif, MASQUE, valeur)
        return m[1] + valeur

    tete = re.sub(r"(?im)^((?:To|Cc):)(.*(?:\n[ \t].*)*)", remplacer, tete)
    return tete + texte[coupe:]


def sans_mozilla(brut: bytes) -> bytes:
    lignes = brut.splitlines(keepends=True)
    gardees, dans_entetes, retire = [], True, False
    for ligne in lignes:
        if dans_entetes:
            if not ligne.strip():
                dans_entetes = False
            elif ligne[:1] not in (b" ", b"\t"):
                retire = ligne.lower().startswith(b"x-mozilla-")
            if dans_entetes and retire:
                continue
        gardees.append(ligne)
    return b"".join(gardees)


def variantes(texte: str) -> list[str]:
    """Le texte tel quel, puis déplié et décodé, puis sans balises HTML."""
    decode = INVISIBLES.sub("", re.sub(r"\r?\n[ \t]+", "", texte))
    for _ in range(5):
        suivant = INVISIBLES.sub("", urllib.parse.unquote(html.unescape(decode)))
        if suivant == decode:
            break
        decode = suivant
    sans_balises = re.sub(r"<!--.*?(?:-->|\Z)|<[^<>]{0,1000}>", "", decode, flags=re.S)
    return list(dict.fromkeys((texte, decode, sans_balises)))


def blocs_decodes(texte: str):
    """Le contenu des longues suites base64, base64url et hexadécimales, à chaque alignement."""
    for classe, table in (("A-Za-z0-9+/", None), ("A-Za-z0-9_-", "-_"), ("0-9A-Fa-f", "hex")):
        for m in re.finditer(rf"[{classe}]{{12,}}(?:\r?\n[ \t]*[{classe}]+)*", texte):
            suite = "".join(m[0].split())
            if table == "-_":
                if "-" not in suite and "_" not in suite:
                    continue
                suite = suite.translate(str.maketrans("-_", "+/"))
            for decalage in range(2 if table == "hex" else 4):
                partie = suite[decalage:]
                if table == "hex":
                    yield bytes.fromhex(partie[: len(partie) // 2 * 2])
                    continue
                if len(partie) % 4 == 1:
                    partie = partie[:-1]
                try:
                    yield binascii.a2b_base64(partie + "=" * (-len(partie) % 4))
                except binascii.Error:
                    pass


def est_du_texte(contenu: bytes) -> bool:
    commandes = bytes(set(range(32)) - {9, 10, 13} | {127})
    return len(contenu) - len(contenu.translate(None, commandes)) <= len(contenu) // 50


def restes(masque: bytes, miennes: set[str], principale: str, noms: set[str]) -> list[str]:
    """Ce qui identifie encore l'utilisateur, dans le texte brut ou décodé."""
    brut = masque.decode("utf-8", "replace")
    # (texte, lisible) : dans un décodage binaire, un nom très court apparaît par hasard.
    morceaux = [(brut, True), (quopri.decodestring(masque).decode("utf-8", "replace"), True)]
    for partie in analyser_octets(masque).walk():
        morceaux += [(decoder(str(v)), True) for _, v in partie.raw_items()]
        if not partie.is_multipart():
            morceaux.append((texte_partie(partie), est_du_texte(partie.get_payload(decode=True) or b"")))

    # Deux niveaux : un message joint en base64 peut lui-même contenir du base64.
    # Le quoted-printable, les entités et les % coupent un jeton dans le texte brut.
    a_decoder = list(dict.fromkeys([brut, *(v for t, lisible in morceaux if lisible for v in variantes(t))]))
    for _ in range(2):
        decodes = []
        for contenu in (c for texte in a_decoder for c in blocs_decodes(texte)):
            lisible = est_du_texte(contenu)
            morceaux.append((contenu.decode("utf-8", "replace"), lisible))
            if lisible and len(contenu) > 40:
                decodes.append(morceaux[-1][0])
        a_decoder = decodes

    locaux = {a.rpartition("@")[0].casefold() for a in miennes}
    courts = {l for l in locaux if len(l) <= 4}
    longs = locaux - courts
    noms_lisibles = {" ".join(decoder(n).split()).casefold() for n in list(noms)[:100]}
    adresse = local = nom = False
    for texte, lisible in morceaux:
        for variante in variantes(texte) if lisible else (texte,):
            variante = variante.replace(MASQUE, " ")
            adresse = adresse or next(occurrences(variante, miennes), None) is not None
            bas = variante.casefold()
            if not local:
                # Au-delà, une recherche par partie locale serait quadratique.
                if len(locaux) > 100:
                    local = not locaux.isdisjoint(re.findall(r"[\w.+-]+", bas))
                else:
                    local = any(l in bas for l in longs) or lisible and any(
                        re.search(rf"(?<![^\W_]){re.escape(l)}(?![^\W_])", bas) for l in courts
                    )
            if noms_lisibles and not nom:
                plat = " ".join(bas.split())
                nom = any(n in plat for n in noms_lisibles)
    constats = ("une adresse", adresse), ("la partie locale d'une adresse", local), ("le nom affiché", nom)
    return [libelle for libelle, trouve in constats if trouve]


def preparer_piece_jointe(brut: bytes, principale: str) -> tuple[str, bytes, list[str]]:
    """L'horodatage du nom de fichier, le contenu masqué et ce qui reste lisible."""
    msg = analyser_octets(brut)
    date = date_analysee(entete(msg, "Date")) or date_reception(msg)
    horodatage = f"{date:%Y%m%d-%H%M}" if date else "00000000-0000"
    miennes = mes_adresses(msg, principale)
    noms = mes_noms(msg, miennes)
    # latin-1 : aller-retour exact, les octets non masqués restent ceux d'origine.
    texte = sans_mozilla(brut).decode("latin-1")
    # `personnes` rend les octets non ASCII en substituts, qu'on ramène à la même vue latin-1.
    noms_bruts = {n.encode("utf-8", "surrogateescape").decode("latin-1") for n in noms}
    masque = masquer(masquer_noms(texte, noms_bruts), miennes).encode("latin-1")
    return horodatage, masque, restes(masque, miennes, principale, noms)


def ecrire_pieces_jointes(mails: list[bytes], sortie: Path, principale: str) -> list[tuple | None]:
    """Un (chemin, restes) par mail, None pour un mail qu'on ne peut pas analyser."""
    sortie.mkdir(parents=True, exist_ok=True)
    prevus = []
    for n, brut in enumerate(mails, 1):
        try:
            horodatage, masque, reste = preparer_piece_jointe(brut, principale)
        except RecursionError:
            prevus.append(None)
            continue
        chemin = sortie / f"mail-{n}-{horodatage}utc.txt"
        if chemin.exists():
            raise Erreur(f"fichier déjà présent, rien n'est écrit : {chemin}")
        prevus.append((chemin, masque, reste))
    for chemin, masque, _ in filter(None, prevus):
        with chemin.open("xb") as fichier:
            fichier.write(masque)
    return [p and (p[0], p[2]) for p in prevus]


# --- Analyse ---------------------------------------------------------------------------------


def ips_publiques(texte: str) -> list[str]:
    trouvees: dict[str, None] = {}
    for jeton in re.findall(r"[0-9A-Fa-f:.]{3,}", texte.replace("IPv6:", " ")):
        try:
            ip = ipaddress.ip_address(jeton.strip("."))
        except ValueError:
            continue
        if ip.is_global:
            trouvees.setdefault(str(ip), None)
    return list(trouvees)


def hors_parentheses(valeur: str) -> tuple[str, list[str]]:
    """La valeur, contenu des parenthèses effacé à longueur égale, et ces contenus."""
    effacee, groupes, profondeur, debut = list(valeur), [], 0, 0
    for i, c in enumerate(valeur):
        if c == ")" and profondeur:
            profondeur -= 1
            if not profondeur:
                groupes.append(valeur[debut:i])
        if profondeur:
            effacee[i] = " "
        if c == "(":
            if not profondeur:
                debut = i + 1
            profondeur += 1
    return "".join(effacee), groupes


def adresse_ip(texte: str) -> str | None:
    try:
        return str(ipaddress.ip_address(texte.strip().removeprefix("IPv6:")))
    except ValueError:
        return None


def ip_de_la_clause(clause: str) -> list[str]:
    """L'IP publique constatée par le serveur, pas celle que son nom annoncé ou son rDNS imite."""
    effacee, groupes = hors_parentheses(clause)
    crochets = r"\[(?:IPv6:)?([0-9A-Fa-f:.]+)\]"
    trouvee = None
    for groupe in reversed(groupes):
        candidats = re.findall(crochets, groupe) or [groupe]
        if trouvee := adresse_ip(candidats[-1]):
            break
    # Le nom annoncé n'est cru que si les parenthèses ne disent rien d'une IP.
    if not trouvee and not any(ips_publiques(g) for g in groupes):
        litteraux = re.findall(crochets, effacee)
        trouvee = adresse_ip(litteraux[-1]) if litteraux else None
    return [trouvee] if trouvee and ipaddress.ip_address(trouvee).is_global else []


def analyser_received(valeur: str) -> dict:
    valeur = " ".join(valeur.split())
    effacee = hors_parentheses(valeur)[0]
    tete = effacee[: effacee.rfind(";")] if ";" in effacee else effacee
    # Le dernier « by » : le nom annoncé, en tête, pourrait en glisser un autre.
    par = next(reversed(list(re.finditer(r"(?<!\S)by\s+(\S+)", tete))), None)
    protocole = re.search(r"(?<!\S)with\s+(\S+)", tete[par.end() :]) if par else None
    etape = {"nom": None, "ips": [], "par": par[1] if par else "?", "protocole": protocole[1] if protocole else ""}
    if tete.startswith("from "):
        clause = valeur[5 : par.start() if par else len(tete)].strip()
        etape["nom"] = clause.split(" ", 1)[0]
        etape["ips"] = ip_de_la_clause(clause)
    return etape


def chez_fournisseur(hote: str) -> bool:
    hote = hote.lower().rstrip(".;")
    return hote == FOURNISSEUR or hote.endswith("." + FOURNISSEUR)


def chaine_received(msg) -> tuple[dict | None, list[dict]]:
    """L'étape d'entrée chez le fournisseur, puis les en-têtes antérieurs.

    Les noms annoncés sont choisis par l'émetteur : seul compte le serveur qui a écrit l'en-tête.
    """
    etapes = [analyser_received(r) for r in entetes(msg, "Received")]
    i = 0
    while i < len(etapes) and chez_fournisseur(etapes[i]["par"]) and etapes[i]["protocole"].startswith("LMTP"):
        i += 1
    if i == len(etapes) or not chez_fournisseur(etapes[i]["par"]):
        return None, []
    return etapes[i], etapes[i + 1 :]


def domaine_operateur(hote: str) -> str:
    labels = hote.lower().rstrip(".;").split(".")
    compose = len(labels) > 2 and len(labels[-1]) == 2 and labels[-2] in ("ac", "co", "com", "gov", "net", "org")
    domaine = ".".join(labels[-3 if compose else -2 :])
    return MEMES_DOMAINES.get(domaine, domaine)


def domaine_verifie(ip: str) -> str | None:
    """Le domaine du PTR de l'IP, si ce nom renvoie bien à elle."""
    genre = "AAAA" if ":" in ip else "A"
    try:
        for ptr in dig("-x", ip)[:3]:
            if (nom := hote_valide(ptr)) and any(ip in ips_publiques(l) for l in dig(genre, nom)):
                return domaine_operateur(nom)
    except Erreur:
        pass
    return None


def etapes_anterieures(anterieures: list[dict], entree: dict) -> tuple[list[str], dict[str, str]]:
    """Seul l'en-tête écrit par le relais vérifié qui a remis le mail est retenu."""
    lignes, ips = [], {}
    relais = None
    if entree["ips"] and any(e["ips"] for e in anterieures):
        relais = domaine_verifie(entree["ips"][0])
    forge, continu = False, relais is not None
    for etape in anterieures:
        vues = f"{', '.join(etape['ips']) or 'pas d’IP publique'} (HELO {etape['nom']})"
        forge = forge or chez_fournisseur(etape["par"])
        if forge:
            lignes.append(f"Étape forgée (se dit reçue par {etape['par']}) : {vues}")
            continue
        fiable = continu and domaine_operateur(etape["par"]) == relais
        if not etape["nom"]:
            continu = fiable
            continue
        # Le relais n'a reçu le mail qu'une fois : tout ce qui est plus bas vient de l'expéditeur.
        continu = False
        if etape["ips"] and fiable:
            ips[etape["ips"][0]] = f"déclarée par {etape['par']}"
            lignes.append(f"Étape antérieure, déclarée par {etape['par']} : {vues}")
        else:
            lignes.append(f"Étape antérieure non vérifiée (écrite par {etape['par']}) : {vues}")
    return lignes, ips


def authentification(msg) -> tuple[str, dict[str, str]]:
    """Uniquement le premier Authentication-Results : ceux du dessous peuvent être forgés."""
    valeur = " ".join(entete(msg, "Authentication-Results").split())
    resultats = {}
    for methode in ("spf", "dkim", "dmarc"):
        trouves = re.findall(rf";\s*{methode}=(\w+)", valeur, re.I)
        resultats[methode] = ", ".join(trouves) or "absent"
    return valeur.partition(";")[0], resultats


def compte_sendgrid(return_path: str, urls: list[str]) -> list[str]:
    comptes = re.findall(r"bounces\+(\d+)-", return_path, re.I)
    comptes += re.findall(r"\bu(\d+)\.(?:ct|wl\d*)\.sendgrid\.net", " ".join(urls), re.I)
    return sorted(set(comptes))


def hote_valide(hote: str) -> str | None:
    """Le nom ASCII s'il peut être passé à dig et à RDAP sans être pris pour autre chose."""
    try:
        hote = hote.strip().rstrip(".").lower().encode("idna").decode("ascii")
    except UnicodeError:
        return None
    if re.fullmatch(r"[a-z0-9_][a-z0-9_-]*(\.[a-z0-9_][a-z0-9_-]*)+", hote):
        return hote
    return None


def analyser_mail(brut: bytes, principale: str) -> tuple[list[str], dict[str, str], set[str], set[str]]:
    """Les lignes de faits d'un mail, puis les IP, hôtes de liens et domaines à rechercher."""
    msg = analyser_octets(brut)
    miennes = mes_adresses(msg, principale)
    enveloppe = adresses(msg, "X-Envelope-To") or adresses(msg, "Delivered-To") or adresses(msg, "To")
    destinataire = enveloppe[0].lower() if enveloppe else "inconnu"
    alias = destinataire in miennes and destinataire != principale
    return_path = entete(msg, "Return-Path")
    lignes = [
        f"From : {entete(msg, 'From')}",
        f"Return-Path : {return_path}",
        f"Reply-To : {entete(msg, 'Reply-To') or 'absent'}",
        f"Subject : {entete(msg, 'Subject')}",
        f"Date : {format_date(date_analysee(entete(msg, 'Date')))}",
        f"Message-ID : {entete(msg, 'Message-ID')}",
        f"Destinataire : {destinataire}" + (" (alias)" if alias else ""),
    ]
    serveur, auth = authentification(msg)
    lignes.append(
        f"Authentification (selon {serveur or '?'}) : "
        + ", ".join(f"{k.upper()}={v}" for k, v in auth.items())
    )

    ips: dict[str, str] = {}
    entree, anterieures = chaine_received(msg)
    if entree and entree["ips"]:
        ips[entree["ips"][0]] = "certaine"
        lignes.append(
            f"Remis au fournisseur par : {entree['ips'][0]} "
            f"(HELO {entree['nom']}, reçu par {entree['par']}) — certaine"
        )
    else:
        lignes.append("Remis au fournisseur par : introuvable")
    if entree:
        suite, declarees = etapes_anterieures(anterieures, entree)
        lignes += suite
        ips = declarees | ips
    relais = entete(msg, "X-Relaying-Domain")
    if relais:
        lignes.append(f"X-Relaying-Domain : {relais}")

    urls = liens(msg)
    for compte in compte_sendgrid(return_path, urls):
        lignes.append(f"Compte SendGrid : {compte}")
    lignes.append(f"Liens ({len(urls)}) :")
    lignes = [nettoyer(ligne) for ligne in lignes]
    # Les liens sont recopiés dans les signalements : aucune adresse ne doit y rester.
    lignes += [f"  {defanger(nettoyer(masquer(u, miennes)))}" for u in urls]

    hotes: set[str] = set()
    for url in urls:
        try:
            hote = urllib.parse.urlsplit(url).hostname or ""
        except ValueError:
            continue
        if ips_publiques(hote) == [hote]:
            ips.setdefault(hote, "hôte d'un lien")
        elif valide := hote_valide(hote):
            hotes.add(valide)

    domaines = set(hotes)
    emetteurs = adresses(msg, "From", "Return-Path", "Reply-To")
    for valeur in [a.rpartition("@")[2] for a in emetteurs] + [relais]:
        if valide := hote_valide(valeur):
            domaines.add(valide)
    domaines -= {a.rpartition("@")[2] for a in miennes}
    return lignes, ips, hotes, domaines


# --- Annuaires -------------------------------------------------------------------------------


def obtenir_json(url: str) -> dict | None:
    """Le JSON d'une URL, None si elle répond 404."""
    requete = urllib.request.Request(
        url, headers={"User-Agent": AGENT, "Accept": "application/rdap+json, application/json"}
    )
    try:
        with urllib.request.urlopen(requete, timeout=DELAI) as reponse:
            donnees = json.load(reponse)
    except urllib.error.HTTPError as erreur:
        if erreur.code == 404:
            return None
        raise Erreur(f"HTTP {erreur.code}") from None
    except (OSError, ValueError, http.client.HTTPException) as erreur:
        raise Erreur(str(getattr(erreur, "reason", erreur))) from None
    if not isinstance(donnees, dict):
        raise Erreur("réponse inattendue")
    return donnees


def dig(*arguments: str) -> list[str]:
    try:
        sortie = subprocess.run(
            ["dig", "+short", "+time=3", "+tries=1", *arguments],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=DELAI,
        )
    except (OSError, subprocess.TimeoutExpired) as erreur:
        raise Erreur(f"dig : {erreur}") from None
    if sortie.returncode:
        raise Erreur("dig : pas de réponse")
    return [ligne.strip() for ligne in sortie.stdout.splitlines() if ligne.strip()]


def entites(objet: dict, role: str):
    for entite in objet.get("entities") or []:
        if role in (entite.get("roles") or []):
            yield entite
        yield from entites(entite, role)


def vcard(entite: dict, champ: str) -> list[str]:
    carte = entite.get("vcardArray") or [None, []]
    return [str(e[3]) for e in carte[1] if e[0] == champ and e[3]]


def courriels_abus(objet: dict) -> list[str]:
    return list(dict.fromkeys(c for e in entites(objet, "abuse") for c in vcard(e, "email")))


def infos_ip(ip: str) -> list[str]:
    lignes = []
    try:
        lignes.append(f"PTR : {', '.join(dig('-x', ip)) or 'aucun'}")
    except Erreur as erreur:
        lignes.append(f"PTR : échec ({erreur})")
    contacts: list[str] = []
    try:
        reseau = obtenir_json(f"https://rdap.org/ip/{ip}") or {}
        lignes.append(f"Réseau : {reseau.get('name', 'inconnu')}")
        contacts = courriels_abus(reseau)
    except Erreur as erreur:
        lignes.append(f"RDAP : échec ({erreur})")
    source = "RDAP"
    if not contacts:
        source = "RIPEstat"
        try:
            requete = urllib.parse.urlencode({"resource": ip})
            reponse = obtenir_json(f"https://stat.ripe.net/data/abuse-contact-finder/data.json?{requete}")
            contacts = ((reponse or {}).get("data") or {}).get("abuse_contacts") or []
        except Erreur as erreur:
            lignes.append(f"RIPEstat : échec ({erreur})")
    lignes.append(f"Abus : {', '.join(contacts)} ({source})" if contacts else "Abus : aucun contact trouvé")
    return lignes


def infos_domaine(nom: str) -> tuple[str, list[str]]:
    """Essaie le nom complet puis retire les labels de gauche jusqu'à une réponse RDAP."""
    labels = nom.split(".")
    for i in range(len(labels) - 1):
        domaine = ".".join(labels[i:])
        base = "https://rdap.nominet.uk/uk" if domaine.endswith(".uk") else "https://rdap.org"
        try:
            reponse = obtenir_json(f"{base}/domain/{domaine}")
        except Erreur as erreur:
            return domaine, [f"RDAP : échec ({erreur})"]
        if reponse is None:
            continue
        creation = next(
            (e.get("eventDate") for e in reponse.get("events") or [] if e.get("eventAction") == "registration"),
            "inconnue",
        )
        noms = [n for r in entites(reponse, "registrar") for n in vcard(r, "fn")]
        contacts = courriels_abus(reponse)
        return domaine, [
            f"Registraire : {', '.join(noms) or 'inconnu'}",
            f"Créé le : {creation}",
            f"Abus registraire : {', '.join(contacts) or 'aucun contact trouvé'}",
        ]
    return nom, ["RDAP : aucune réponse pour ce domaine"]


def analyser(mails: list[bytes], sortie: Path, principale: str) -> None:
    fichiers = ecrire_pieces_jointes(mails, sortie, principale)
    ips: dict[str, str] = {}
    hotes: set[str] = set()
    domaines: set[str] = set()
    for n, (brut, fichier) in enumerate(zip(mails, fichiers), 1):
        print(f"=== Mail {n} ===")
        try:
            faits = fichier and analyser_mail(brut, principale)
        except RecursionError:
            faits = None
        if not faits:
            print(f"Mail ignoré : {PROFONDEUR}.\n")
            continue
        lignes, ips_mail, hotes_mail, domaines_mail = faits
        for ip, origine in ips_mail.items():
            if ips.get(ip) != "certaine":
                ips[ip] = origine
        hotes |= hotes_mail
        domaines |= domaines_mail
        chemin, reste = fichier
        print(*lignes, f"Pièce jointe : {chemin}", sep="\n")
        if reste:
            print(f"ATTENTION : {', '.join(reste)} reste lisible dans {chemin} ; à vérifier avant envoi.")
        print()

    for hote in sorted(hotes):
        try:
            adresses_a = [ip for ligne in dig("A", hote) for ip in ips_publiques(ligne)]
        except Erreur as erreur:
            print(f"DNS {hote} : échec ({erreur})")
            continue
        print(f"DNS {hote} : {', '.join(adresses_a) or 'aucune adresse A'}")
        for ip in adresses_a:
            ips.setdefault(ip, f"hôte du lien {hote}")

    for ip in sorted(ips):
        print(f"\n--- IP {ip} : {nettoyer(ips[ip])} ---")
        for ligne in infos_ip(ip):
            print(nettoyer(ligne))

    vus: set[str] = set()
    for nom in sorted(domaines, key=lambda d: (d.count("."), d)):
        if any(nom == v or nom.endswith("." + v) for v in vus):
            continue
        domaine, lignes = infos_domaine(nom)
        vus.add(domaine)
        print(f"\n--- Domaine {domaine} ---")
        for ligne in lignes:
            print(nettoyer(ligne))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--profil", type=Path, help="profil Thunderbird (sinon celui par défaut)")
    commandes = parser.add_subparsers(dest="commande", required=True)
    c = commandes.add_parser("chercher", help="lister les mails qui contiennent un motif")
    c.add_argument("motif", help="expression régulière, sans tenir compte de la casse")
    c.add_argument("--depuis", type=int, metavar="JOURS")
    c.add_argument("--dossier", action="append", metavar="NOM", help="défaut : INBOX et Junk")
    c.add_argument("--corps", action="store_true", help="chercher aussi dans le texte et les en-têtes")
    c.add_argument("--resume", action="store_true", help="compter les mails par domaine d'expéditeur")
    li = commandes.add_parser("lire", help="afficher un mail")
    li.add_argument("mail", metavar="ID|FICHIER")
    a = commandes.add_parser("analyser", help="faits, contacts d'abus et pièces jointes")
    a.add_argument("--sortie", type=Path, required=True, metavar="DIR")
    a.add_argument("mails", nargs="+", metavar="ID|FICHIER")
    args = parser.parse_args(argv)

    try:
        try:
            profil = args.profil or trouver_profil()
        except Erreur:
            if args.commande != "lire":
                raise
            profil = None
        if args.commande == "chercher":
            dossiers = args.dossier or DOSSIERS_DEFAUT
            for nom in dossiers:
                if not fichiers_dossier(profil, nom):
                    raise Erreur(f"dossier introuvable : {nom}")
            resultats = chercher(profil, args.motif, args.depuis, dossiers, args.corps)
            if args.resume:
                for domaine, nombre in resume(resultats):
                    print(f"{nombre}  {nettoyer(domaine)}")
            for date, dossier, expediteur, sujet, identifiant in [] if args.resume else resultats:
                print(f"{dossier} | {format_date(date)} | {nettoyer(expediteur)}")
                print(f"  {defanger(nettoyer(sujet))}")
                print(f"  {nettoyer(identifiant) or '(sans Message-ID)'}")
            print(f"{len(resultats)} mail(s)")
        elif args.commande == "lire":
            afficher_mail(resoudre([args.mail], profil)[0])
        else:
            principale = adresse_principale(profil)
            analyser(resoudre(args.mails, profil), args.sortie, principale)
    except RecursionError:
        print(f"Erreur : {PROFONDEUR}", file=sys.stderr)
        return 1
    except (Erreur, OSError) as erreur:
        print(f"Erreur : {nettoyer(str(erreur))}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
