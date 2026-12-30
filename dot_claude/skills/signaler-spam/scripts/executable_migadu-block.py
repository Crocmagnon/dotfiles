#!/usr/bin/env python3
"""Bloque des expéditeurs sur tous les domaines d'un compte Migadu.

  migadu-block.py                            affiche les listes actuelles
  migadu-block.py --dry-run "*@exemple.com"  montre ce qui changerait
  migadu-block.py "*@exemple.com"            bloque

Identifiants, au format « email:clé API », dans le trousseau :
  secret-tool store --label='Migadu API' service migadu-api
"""

import argparse
import base64
import http.client
import json
import os
import subprocess
import sys
import urllib.parse

API = os.environ.get("MIGADU_API_URL", "https://api.migadu.com/v1")


def credentials():
    try:
        result = subprocess.run(
            ["secret-tool", "lookup", "service", "migadu-api"], capture_output=True, text=True
        )
    except FileNotFoundError:
        sys.exit("secret-tool est introuvable (paquet libsecret).")
    secret = result.stdout.strip()
    if ":" not in secret:
        sys.exit(
            "Identifiants absents du trousseau ou mal formés (attendu : email:clé). Lance :\n"
            "  secret-tool store --label='Migadu API' service migadu-api"
        )
    return base64.b64encode(secret.encode()).decode()


class ApiError(Exception):
    pass


class Client:
    """Une seule connexion pour tout : Migadu semble bloquer l'IP après quelques connexions rapprochées."""

    def __init__(self, auth):
        url = urllib.parse.urlsplit(API)
        kind = http.client.HTTPConnection if url.scheme == "http" else http.client.HTTPSConnection
        self.connection = kind(url.netloc, timeout=15)
        self.prefix = url.path.rstrip("/")
        self.headers = {
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def call(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        self.connection.request(method, f"{self.prefix}/{path}", data, self.headers)
        response = self.connection.getresponse()
        content = response.read()
        if response.status != 200:
            raise ApiError(f"HTTP {response.status} {content.decode(errors='replace')[:300]}")
        # La réponse au PATCH n'est pas documentée et la liste est relue ensuite.
        return json.loads(content) if method == "GET" else None


def denylist(client, domain):
    data = client.call("GET", domain_path(domain))
    if "sender_denylist" not in data:
        raise ApiError("réponse de l'API sans sender_denylist")
    value = data["sender_denylist"] or []
    # La doc type ce champ « String/List ».
    if isinstance(value, str):
        value = [entry.strip() for entry in value.split(",") if entry.strip()]
    return value


def domain_path(domain):
    return f"domains/{urllib.parse.quote(domain, safe='')}"


def block(client, domain, senders, dry_run):
    before = denylist(client, domain)
    known = {entry.lower() for entry in before}
    missing = [sender for sender in senders if sender not in known]
    if not missing:
        print(f"{domain} : {', '.join(senders)} déjà bloqué")
        return True
    if dry_run:
        print(f"{domain} : bloquerait {', '.join(missing)} ({len(before)} entrées actuelles)")
        return True

    # La doc ne dit pas si PATCH remplace la liste : on la renvoie entière, puis on relit.
    client.call("PATCH", domain_path(domain), {"sender_denylist": before + missing})
    after = {entry.lower() for entry in denylist(client, domain)}
    lost = [entry for entry in before + missing if entry.lower() not in after]
    if lost:
        print(f"{domain} : ERREUR, absents après mise à jour : {', '.join(lost)}", file=sys.stderr)
        print(f"  liste d'avant : {json.dumps(before, ensure_ascii=False)}", file=sys.stderr)
        return False
    print(f"{domain} : bloqué {', '.join(missing)} ({len(after)} entrées)", flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("senders", nargs="*", metavar="EXPÉDITEUR")
    parser.add_argument("-n", "--dry-run", action="store_true", help="ne rien modifier")
    parser.add_argument("-d", "--domain", action="append", help="se limiter à ce domaine")
    args = parser.parse_args()

    senders = list(dict.fromkeys(sender.strip().lower() for sender in args.senders))
    for sender in senders:
        if "." not in sender or "," in sender or any(c.isspace() for c in sender):
            parser.error(f"expéditeur invalide : {sender!r}")

    client = Client(credentials())
    domains = [d["name"] for d in client.call("GET", "domains")["domains"]]
    if not domains:
        sys.exit("Aucun domaine accessible avec cette clé.")
    unknown = set(args.domain or []) - set(domains)
    if unknown:
        sys.exit(f"Domaine absent du compte : {', '.join(sorted(unknown))}")

    ok = True
    for domain in args.domain or domains:
        try:
            if senders:
                ok &= block(client, domain, senders, args.dry_run)
            else:
                print(f"{domain} :", *(denylist(client, domain) or ["(vide)"]), sep="\n  ")
        except (ApiError, ValueError) as error:
            print(f"{domain} : ERREUR {error}", file=sys.stderr)
            ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    try:
        main()
    except (ApiError, OSError, ValueError, http.client.HTTPException) as error:
        sys.exit(f"Arrêt, API Migadu inutilisable : {error}\nRelance plus tard : les domaines déjà traités seront ignorés.")
