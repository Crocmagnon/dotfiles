import base64
import quopri
import time

import analyse
import pytest

PRINCIPALE = "camille@exemple.fr"
ALIAS = "boutique-x7@exemple.fr"


def mail(
    identifiant="<1@spam.test>",
    destinataire=ALIAS,
    corps="Cliquez : https://piege.spam.test/a?b=1",
    cte="7bit",
    sujet="Promo",
    statut=None,
    to=None,
):
    mozilla = f"X-Mozilla-Status: {statut}\nX-Mozilla-Keys:    \n" if statut else ""
    return (
        mozilla
        + f"""Return-Path: <bounces+4242-ab12-{destinataire.replace("@", "=")}@em.spam.test>
Delivered-To: {PRINCIPALE}
Received: from proxy.migadu.com ([135.125.171.180]) by ms.migadu.com with LMTPS
 for <{PRINCIPALE}>; Wed, 30 Dec 2026 10:09:56 +0100
X-Envelope-To: {destinataire}
Received: from relais.test (2a00:1450:4864:20::366)
 by mizu.migadu.com with ESMTPS; Wed, 30 Dec 2026 09:09:56 +0000
Authentication-Results: mx.migadu.com; dkim=pass header.d=spam.test;
 spf=fail smtp.mailfrom=x@spam.test; dmarc=pass
Authentication-Results: faux; spf=pass
Received: from PC-PIRATE ([185.206.151.154]) by smtp-relay.gmail.com with ESMTPS
 for <{destinataire}>; Wed, 30 Dec 2026 01:09:55 -0800
X-Relaying-Domain: spam.test
Date: Wed, 30 Dec 2026 10:09:55 +0100
From: "Faux \x1b[31mImpôts" <info@spam.test>
To: {to or destinataire.upper()}
Message-ID: {identifiant}
Subject: {sujet}
Content-Type: text/plain; charset=utf-8
Content-Transfer-Encoding: {cte}

{corps}
"""
    ).encode()


@pytest.fixture
def profil(tmp_path):
    racine = tmp_path / "profil"
    compte = racine / "ImapMail/imap.exemple"
    (compte / "Archive.sbd").mkdir(parents=True)
    (racine / "prefs.js").write_text(
        'user_pref("mail.accountmanager.defaultaccount", "account1");\n'
        'user_pref("mail.account.account1.identities", "id1,id2");\n'
        f'user_pref("mail.identity.id1.useremail", "{PRINCIPALE}");\n'
    )

    def ecrire(dossier, *mails):
        (compte / dossier).write_bytes(
            b"".join(b"From - Wed Dec 30 10:00:00 2026\r\n" + m + b"\n" for m in mails)
        )

    ecrire("INBOX", mail(statut="0001"), mail("<efface@spam.test>", statut="0009"))
    ecrire("Junk", mail("<2@spam.test>", sujet="Autre", corps="rien d'intéressant"))
    ecrire("Archive.sbd/2025", mail("<vieux@spam.test>"))
    return racine, ecrire


@pytest.fixture(autouse=True)
def hors_ligne(monkeypatch):
    monkeypatch.setattr(analyse, "dig", lambda *a: [])


def pieces(tmp_path, **champs):
    [(chemin, reste)] = analyse.ecrire_pieces_jointes([mail(**champs)], tmp_path, PRINCIPALE)
    return chemin, reste


def test_profil_par_defaut(tmp_path):
    racine = tmp_path / ".config/thunderbird"
    (racine / "bon").mkdir(parents=True)
    (racine / "autre").mkdir()
    (racine / "installs.ini").write_text("[ABC]\nDefault=bon\n")
    (racine / "profiles.ini").write_text("[Profile0]\nPath=autre\nDefault=1\n")
    assert analyse.trouver_profil(tmp_path) == racine / "bon"


def test_chercher(profil):
    racine, _ = profil
    trouves = analyse.chercher(racine, r"SPAM\.test|absent", None, ("INBOX", "Junk"), False)
    assert sorted(r[4] for r in trouves) == ["<1@spam.test>", "<2@spam.test>"]
    assert analyse.chercher(racine, "intéressant", None, ("INBOX", "Junk"), False) == []
    assert len(analyse.chercher(racine, "intéressant", None, ("Junk",), True)) == 1
    assert [r[1] for r in analyse.chercher(racine, "promo", None, ("Archive",), False)] == ["Archive/2025"]


def test_chercher_fusionne_les_copies(profil):
    racine, ecrire = profil
    ecrire("Junk", mail())
    [resultat] = analyse.chercher(racine, "spam.test", None, ("INBOX", "Junk"), False)
    assert resultat[1] == "INBOX, Junk"


def test_resoudre(profil, tmp_path):
    racine, ecrire = profil
    fichier = tmp_path / "a.eml"
    fichier.write_bytes(mail())
    contenus = analyse.resoudre(["1@spam.test", "<vieux@spam.test>", str(fichier)], racine)
    assert len(contenus) == 3
    with pytest.raises(analyse.Erreur, match="introuvable"):
        analyse.resoudre(["<efface@spam.test>"], racine)
    ecrire("Junk", mail(sujet="Différent"))
    with pytest.raises(analyse.Erreur, match="ambigu"):
        analyse.resoudre(["<1@spam.test>"], racine)


def test_lire_nettoie_et_defange(capsys):
    analyse.afficher_mail(mail(corps="Voir https://piege.spam.test/x\x1b]0;titre\x07"))
    sortie = capsys.readouterr().out
    assert "\x1b" not in sortie and "\x07" not in sortie
    assert "hxxps://piege[.]spam[.]test/x" in sortie
    assert "faux" not in sortie


def test_faits(monkeypatch):
    entree = "2a00:1450:4864:20::366"

    def dig(*arguments):
        return ["mail-x.google.com."] if arguments[0] == "-x" else [entree]

    monkeypatch.setattr(analyse, "dig", dig)
    lignes, ips, hotes, domaines = analyse.analyser_mail(mail(), PRINCIPALE)
    texte = "\n".join(lignes)
    assert f"Destinataire : {ALIAS} (alias)" in texte
    assert "SPF=fail, DKIM=pass, DMARC=pass" in texte
    assert "Remis au fournisseur par : 2a00:1450:4864:20::366 (HELO relais.test" in texte
    assert "déclarée par smtp-relay.gmail.com" in texte and "185.206.151.154" in texte
    assert "Compte SendGrid : 4242" in texte
    assert "hxxps://piege[.]spam[.]test/a?b=1" in texte
    assert "Date : 2026-12-30 09:09:55 UTC" in texte
    assert "\x1b" not in texte
    assert set(ips) == {"2a00:1450:4864:20::366", "185.206.151.154"}
    assert hotes == {"piege.spam.test"}
    assert domaines == {"piege.spam.test", "spam.test", "em.spam.test"}


def test_adresse_principale_n_est_pas_un_alias():
    lignes = analyse.analyser_mail(mail(destinataire=PRINCIPALE), PRINCIPALE)[0]
    assert f"Destinataire : {PRINCIPALE}" in lignes


def test_liens_base64_et_qp():
    code = base64.b64encode(b"https://cache.test/b64").decode()
    assert analyse.analyser_mail(mail(corps=code, cte="base64"), PRINCIPALE)[2] == {"cache.test"}
    qp = "https://cache.t=\nest/q?a=3D1"
    assert "  hxxps://cache[.]test/q?a=1" in analyse.analyser_mail(
        mail(corps=qp, cte="quoted-printable"), PRINCIPALE
    )[0]


def test_piece_jointe_masque_toutes_les_adresses(tmp_path):
    verp = PRINCIPALE.replace("@", "=")
    champs = dict(statut="0001", corps=f"Pour {ALIAS}, {PRINCIPALE.upper()} et b+{verp}@em.test")
    chemin, reste = pieces(tmp_path, **champs)
    contenu = chemin.read_bytes()
    assert chemin.name == "mail-1-20261230-0909utc.txt"
    assert reste == []
    assert b"X-Mozilla" not in contenu
    assert b"boutique-x7" not in contenu.lower()
    assert b"camille" not in contenu.lower()
    assert b"REDACTED=exemple.fr@em.spam.test" in contenu
    assert b"b+REDACTED=exemple.fr@em.test" in contenu
    assert b"Delivered-To: REDACTED@exemple.fr" in contenu
    assert b"for <REDACTED@exemple.fr>" in contenu
    assert b"To: REDACTED@EXEMPLE.FR" in contenu
    with pytest.raises(analyse.Erreur, match="déjà présent"):
        analyse.ecrire_pieces_jointes([mail(**champs)], tmp_path, PRINCIPALE)
    assert chemin.read_bytes() == contenu


def test_alias_suffixe_d_une_autre_adresse():
    miennes = {"camille@exemple.fr", "le@exemple.fr"}
    assert analyse.masquer("camille@exemple.fr le@exemple.fr", miennes) == (
        "REDACTED@exemple.fr REDACTED@exemple.fr"
    )


@pytest.mark.parametrize(
    "nom",
    ['"Camille Dupont-Éluard"', "Camille\n Dupont", "=?utf-8?q?Camille_Dupont?="],
)
def test_nom_affiche_masque(tmp_path, nom):
    chemin, reste = pieces(tmp_path, to=f"{nom} <{ALIAS}>, Autre <tiers@ailleurs.test>")
    contenu = chemin.read_text(encoding="utf-8")
    assert "Dupont" not in contenu
    assert "REDACTED" in contenu.split("\nTo:")[1]
    assert "Autre <tiers@ailleurs.test>" in contenu
    assert reste == []


@pytest.mark.parametrize(
    "corps,attendu",
    [
        ("Bonjour Camille,", "la partie locale d'une adresse"),
        ("Cher Jean\nMartin,", "le nom affiché"),
    ],
)
def test_nom_ou_partie_locale_restants_signales(tmp_path, corps, attendu):
    _, reste = pieces(tmp_path, to=f"Jean Martin <{ALIAS}>", corps=corps)
    assert reste == [attendu]


@pytest.mark.parametrize("adresse", [ALIAS, PRINCIPALE])
@pytest.mark.parametrize(
    "forme,cte",
    [
        ("base64", "base64"),
        ("https://spam.test/u?e={local}%40exemple.fr", "7bit"),
        ("{local}=40exemple.fr", "quoted-printable"),
    ],
)
def test_adresse_encodee_signalee(tmp_path, adresse, forme, cte):
    local = adresse.partition("@")[0]
    if forme == "base64":
        corps = base64.b64encode(f"pour {adresse}".encode()).decode()
    else:
        corps = forme.format(local=local)
    chemin, reste = pieces(tmp_path, corps=corps, cte=cte)
    assert "une adresse" in reste
    assert corps.encode() in chemin.read_bytes()


def test_annuaires(monkeypatch):
    urls = []

    def faux(url):
        urls.append(url)
        if url.endswith("/domain/a.exemple.co.uk"):
            return None
        if "/domain/" in url:
            abus = {"roles": ["abuse"], "vcardArray": ["vcard", [["email", {}, "text", "abus@reg.test"]]]}
            registraire = {
                "roles": ["registrar"],
                "vcardArray": ["vcard", [["fn", {}, "text", "Reg"]]],
                "entities": [abus],
            }
            return {
                "entities": [registraire],
                "events": [{"eventAction": "registration", "eventDate": "2026-01-01"}],
            }
        if "rdap.org/ip" in url:
            return {"name": "RESEAU"}
        return {"data": {"abuse_contacts": ["abus@hebergeur.test"]}}

    monkeypatch.setattr(analyse, "obtenir_json", faux)
    monkeypatch.setattr(analyse, "dig", lambda *a: [])
    domaine, lignes = analyse.infos_domaine("a.exemple.co.uk")
    assert domaine == "exemple.co.uk"
    assert urls[-1] == "https://rdap.nominet.uk/uk/domain/exemple.co.uk"
    assert lignes == ["Registraire : Reg", "Créé le : 2026-01-01", "Abus registraire : abus@reg.test"]
    assert "Abus : abus@hebergeur.test (RIPEstat)" in analyse.infos_ip("185.206.151.154")


def test_hote_dangereux_ecarte():
    for hote in ("-f.test", "@8.8.8.8", "+trace", "a/b.test", "localhost"):
        assert analyse.hote_valide(hote) is None


def test_commande_analyser(profil, tmp_path, monkeypatch, capsys):
    racine, _ = profil

    def echec(*_):
        raise analyse.Erreur("hors ligne")

    monkeypatch.setattr(analyse, "obtenir_json", echec)
    monkeypatch.setattr(analyse, "dig", echec)
    code = analyse.main(
        ["--profil", str(racine), "analyser", "--sortie", str(tmp_path / "pj"), "<1@spam.test>"]
    )
    sortie = capsys.readouterr().out
    assert code == 0
    assert "échec (hors ligne)" in sortie
    assert (tmp_path / "pj/mail-1-20261230-0909utc.txt").is_file()


# --- Défauts relevés à la relecture ----------------------------------------------------------

ENTREE = "93.184.216.34"
FORGEE = "8.8.4.4"


def chaine(*received, corps="x"):
    entetes = "".join(f"Received: {r}; Wed, 30 Dec 2026 09:09:56 +0000\n" for r in received)
    return (
        f"Delivered-To: {PRINCIPALE}\n{entetes}From: a@spam.test\nTo: {PRINCIPALE}\n\n{corps}\n"
    ).encode()


LIVRAISON = "from proxy.migadu.com ([135.125.171.180]) by ms.migadu.com (using TLSv1.3 with cipher X) with LMTPS"


@pytest.fixture
def dns(monkeypatch):
    """L'IP d'entrée a pour PTR un nom de google.com, confirmé en direct."""

    def faux(*arguments):
        if arguments == ("-x", ENTREE):
            return ["mail-1.google.com."]
        if arguments[1:] == ("mail-1.google.com",):
            return [ENTREE] if arguments[0] == "A" else []
        return []

    monkeypatch.setattr(analyse, "dig", faux)


def faits(brut):
    lignes, ips, *_ = analyse.analyser_mail(brut, PRINCIPALE)
    return "\n".join(lignes), ips


def test_helo_migadu_ne_fait_pas_descendre(dns):
    texte, ips = faits(
        chaine(
            LIVRAISON,
            f"from evil.migadu.com ({ENTREE}) by mizu.migadu.com with ESMTPS",
            f"from innocent.test ([{FORGEE}]) by relais.test with ESMTP",
        )
    )
    assert f"Remis au fournisseur par : {ENTREE}" in texte
    assert FORGEE not in ips
    assert ips[ENTREE] == "certaine"


def test_entree_sans_ip_publique(dns):
    texte, ips = faits(
        chaine(
            LIVRAISON,
            "from local (10.0.0.1) by mizu.migadu.com with ESMTPS",
            f"from innocent.test ([{FORGEE}]) by relais.test with ESMTP",
        )
    )
    assert "Remis au fournisseur par : introuvable" in texte
    assert FORGEE not in ips


def test_by_migadu_sous_l_entree_est_forge(dns):
    texte, ips = faits(
        chaine(
            LIVRAISON,
            f"from mail-1.google.com ({ENTREE}) by mizu.migadu.com with ESMTPS",
            f"from a.test ([{FORGEE}]) by mizu.migadu.com with ESMTPS",
            "from b.test ([1.0.0.1]) by smtp-relay.gmail.com with ESMTPS",
        )
    )
    assert "forgé" in texte.lower()
    assert set(ips) == {ENTREE}


def test_seul_le_relais_verifie_declare(dns):
    texte, ips = faits(
        chaine(
            LIVRAISON,
            f"from mail-1.google.com ({ENTREE}) by mizu.migadu.com with ESMTPS",
            "by mail-1.google.com with SMTP id abc",
            "from PC ([185.206.151.154]) by smtp-relay.gmail.com with ESMTPS",
            f"from a.test ([{FORGEE}]) by smtp-relay.gmail.com with ESMTPS",
        )
    )
    assert ips == {ENTREE: "certaine", "185.206.151.154": "déclarée par smtp-relay.gmail.com"}
    assert FORGEE in texte


@pytest.mark.parametrize(
    "vraie",
    [
        "from 1234 named unknown by gmailapi.google.com with HTTPREST",
        "from PC ([10.0.0.2]) by smtp.gmail.com with ESMTPSA",
    ],
)
def test_etape_du_relais_sans_ip_arrete_la_confiance(dns, vraie):
    _, ips = faits(
        chaine(
            LIVRAISON,
            f"from mail-1.google.com ({ENTREE}) by mizu.migadu.com with ESMTPS",
            "by mail-1.google.com with SMTP id abc",
            vraie,
            f"from innocent.test ([{FORGEE}]) by smtp-relay.gmail.com with ESMTPS",
        )
    )
    assert set(ips) == {ENTREE}


def test_relais_non_verifie(dns):
    _, ips = faits(
        chaine(
            LIVRAISON,
            f"from mail-1.google.com ({ENTREE}) by mizu.migadu.com with ESMTPS",
            f"from a.test ([{FORGEE}]) by relais.test with ESMTP",
        )
    )
    assert set(ips) == {ENTREE}


def test_ip_entre_crochets_plutot_que_le_nom(dns):
    texte, ips = faits(
        chaine(LIVRAISON, "from mail (12.34.56.78.static.isp.test [78.56.34.12]) by mizu.migadu.com")
    )
    assert set(ips) == {"78.56.34.12"}


def b64(texte):
    return base64.b64encode(texte.encode()).decode()


@pytest.mark.parametrize(
    "champs",
    [
        dict(corps="Votre compte boutique-x7 est suspendu"),
        dict(corps="bou<b></b>tique-x7@exemple<i></i>.fr"),
        dict(corps="bou\u200btique\u00ad-x7"),
        dict(corps="https://spam.test/u?e=boutique-x7%252540exemple.fr"),
        dict(corps="https://spam.test/u/" + base64.urlsafe_b64encode(f"??>{ALIAS}".encode()).decode()),
        dict(corps="https://spam.test/u?e=" + ALIAS.encode().hex()),
        dict(sujet="x\nX-Suivi: " + b64(ALIAS)),
        dict(corps=b64(f"pour {ALIAS} merci"), cte="base-64"),
        dict(
            sujet="x\nContent-Type: multipart/mixed",
            corps="--a\nContent-Transfer-Encoding: base64\n\n" + b64(f"pour {ALIAS} merci"),
        ),
        dict(
            sujet="x\nContent-Type: message/rfc822\nContent-Transfer-Encoding: base64",
            corps=base64.encodebytes(f"To: x\n\n{'bla ' * 30}{ALIAS}".encode()).decode(),
        ),
    ],
    ids=["seule", "balises", "invisibles", "pourcent", "base64url", "hexa", "entete-x", "base-64",
         "sans-boundary", "rfc822"],
)
def test_adresse_cachee_signalee(tmp_path, champs):
    _, reste = pieces(tmp_path, **champs)
    assert reste


@pytest.mark.parametrize("jeton", [b64(ALIAS), ALIAS.encode().hex()], ids=["base64", "hexa"])
def test_jeton_coupe_par_quoted_printable(tmp_path, jeton):
    for position in range(80):
        html = f'<p>{"x" * position}<a href="https://spam.test/u?e={jeton}">ici</a></p>'
        corps = quopri.encodestring(html.encode()).decode()
        _, reste = pieces(tmp_path / str(position), corps=corps, cte="quoted-printable")
        assert reste, position


def test_jeton_avec_entite_html(tmp_path):
    jeton = b64(ALIAS)
    corps = f'<a href="https://spam.test/u?e={jeton[:7]}&#{ord(jeton[7])};{jeton[8:]}">ici</a>'
    assert pieces(tmp_path, corps=corps)[1]


def test_commentaires_non_fermes_rapides(tmp_path):
    debut = time.monotonic()
    pieces(tmp_path, corps="<!--" * 50000)
    assert time.monotonic() - debut < 5


def test_partie_locale_courte_sans_fausse_alerte(tmp_path):
    corps = "Un signal normal, total et banal. " + b64("canal fatal")
    _, reste = pieces(tmp_path, destinataire="al@exemple.fr", corps=corps)
    assert reste == []


def test_gros_mail_rapide(tmp_path):
    corps = ("<p>Une ligne de spam avec https://spam.test/abc123 et %20</p>\n" * 80000)[:5_000_000]
    debut = time.monotonic()
    pieces(tmp_path, corps=corps)
    assert time.monotonic() - debut < 5


def test_to_geant_rapide(tmp_path):
    to = ",\n ".join(f"u{i}@exemple.fr" for i in range(20000))
    debut = time.monotonic()
    chemin, _ = pieces(tmp_path, to=to)
    assert time.monotonic() - debut < 10
    assert b"u19999@" not in chemin.read_bytes()


def imbrique(profondeur=3000):
    corps = "".join(f"Content-Type: multipart/mixed; boundary=b{i}\n\n--b{i}\n" for i in range(profondeur))
    return f"From: a@profond.test\nMessage-ID: <p@spam.test>\nSubject: Promo\n{corps}fin\n".encode()


def test_mime_trop_imbrique_ignore(profil, tmp_path, monkeypatch, capsys):
    racine, ecrire = profil
    ecrire("INBOX", imbrique(), mail())
    monkeypatch.setattr(analyse, "obtenir_json", lambda url: None)
    monkeypatch.setattr(analyse, "dig", lambda *a: [])
    assert analyse.main(["--profil", str(racine), "chercher", "promo", "--corps"]) == 0
    recherche = capsys.readouterr()
    # Ses en-têtes restent lisibles : il est listé, seul son corps est ignoré.
    assert "2 mail(s)" in recherche.out and "Corps ignoré" in recherche.err
    sortie = str(tmp_path / "pj")
    code = analyse.main(
        ["--profil", str(racine), "analyser", "--sortie", sortie, "<p@spam.test>", "<1@spam.test>"]
    )
    texte = capsys.readouterr().out
    assert code == 0
    assert "ignoré" in texte and "=== Mail 2 ===" in texte


def test_from_seul_ne_coupe_pas(profil):
    racine, ecrire = profil
    ecrire("INBOX", mail(corps="début\nFrom\nfin du message"))
    [brut] = analyse.lire_mbox(racine / "ImapMail/imap.exemple/INBOX")
    assert b"fin du message" in brut


def test_resume_par_domaine(profil, capsys):
    racine, ecrire = profil
    ecrire("INBOX", mail(), mail("<3@spam.test>", sujet="Bis"), mail("<4@x.test>").replace(
        b"<info@spam.test>", b"<info@autre.test>"))
    assert analyse.main(["--profil", str(racine), "chercher", "test", "--resume"]) == 0
    assert capsys.readouterr().out.splitlines() == ["3  spam.test", "1  autre.test", "4 mail(s)"]
