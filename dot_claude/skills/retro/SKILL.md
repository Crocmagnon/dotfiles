---
name: retro
description: "Use when Gabriel asks for the weekly retro (rétro hebdomadaire) of his Claude Code setup: measure the week from atuin, read the sources (Claude Code changelog, Readeck articles tagged `ia`, personal and team rules and skills), and propose at most three changes."
---

# Rétro hebdomadaire

Tu fais la rétro de la semaine de Gabriel avec Claude Code : des chiffres, des incidents qui peuvent revenir, trois propositions au plus. Tu réponds en français, « tu » à Gabriel. Rien n'est modifié avant sa décision.

## Déroulé

Les 7 étapes, dans l'ordre.

1. **Dire d'où tu tournes** et ce que tu ne pourras pas voir. `chezmoi execute-template '{{ get . "work" }}'` donne `true` au bureau. atuin synchronise les quatre machines : les chiffres couvrent bureau et maison (colonnes `% bureau` et `% maison` du condensé). Seule la lecture des skills d'équipe (sia-skills, sur Stash) dépend du lieu : elle n'est possible qu'au bureau (étape 3).
2. **Mesurer** : `~/.claude/skills/retro/mesure.py --sortie "${TMPDIR:-/tmp}/retro.md"`, puis lis le fichier. Option `--semaines N` (7 par défaut : la semaine et les 6 précédentes, pour la tendance). Sans `--sortie`, le condensé va sur la sortie standard. Le script est en lecture seule ; il lit `atuin threads` et s'arrête avec le code 2 et un message si `atuin` manque ou si le format d'un fil a changé : dis-le tel quel, ne devine pas de chiffres. Il donne les chiffres par semaine (tokens en équivalent entrée, outillage, chef et travail, bureau et maison, sessions qui ont atteint 200 000 de contexte, relais, refus du mode auto, appels de skills superpowers), puis le condensé de la semaine (corrections de Gabriel, refus, sessions les plus coûteuses).
3. **Lire les sources**, sur la semaine écoulée seulement (pas l'arriéré, qui reviendrait chaque semaine) :
   - **Changelog de Claude Code** : `gh api repos/anthropics/claude-code/contents/CHANGELOG.md -H 'Accept: application/vnd.github.raw'` (ou la page brute du dépôt `anthropics/claude-code`). Les titres de versions du changelog n'ont pas de date : date les versions par `gh api 'repos/anthropics/claude-code/releases?per_page=30' --jq '.[]|[.tag_name,.published_at]|@tsv'`, puis ne garde que les sections du changelog des versions publiées dans la fenêtre.
   - **Readeck**, articles étiquetés `ia` ajoutés dans la semaine, lus ou non (section suivante).
   - **Règles et skills perso** : `~/.claude/rules`, `~/.claude/skills`.
   - **Au bureau seulement**, skills d'équipe du clone `~/Projects/ovh/isupport/sia-skills` : `git -C ~/Projects/ovh/isupport/sia-skills fetch`, puis `git show origin/<branche par défaut>:<chemin>` (branche par défaut : `git -C … symbolic-ref --short refs/remotes/origin/HEAD`). Jamais de `pull` ni de changement de branche : le clone est partagé. C'est sur ce dépôt (Stash) que va la PR d'un changement qui touche ces skills.
4. **Ne retenir qu'une classe d'incidents qui peut revenir** : plusieurs occurrences, ou un risque qui se répétera. Jamais un cas isolé.
5. **Présenter à Gabriel** en artifact (règle « Documents to read in artifacts » de ses règles : skill `md2page`, titre `<repo>: <chemin>` si c'est un fichier ; sinon page à part) : les chiffres et leur tendance, les incidents retenus, puis **trois propositions au plus**. Chacune dit ce qu'elle **ajoute**, ce qu'elle **retire**, sa **source** (incident, article ou nouveauté) et le **dépôt** touché. Relis d'abord les PR fusionnées par les rétros passées (`gh pr list --state merged`, elles portent l'historique des décisions) : une rétro n'ajoute pas plus qu'elle ne retire, semaine après semaine.
6. **Gabriel tranche** dans la conversation. N'écris rien avant.
7. **Seulement ensuite**, une **PR par dépôt touché** (dotfiles sur GitHub, règles ou skills d'équipe sur Stash), chacune avec la relecture indépendante habituelle.

## Sujets déjà connus pour la première rétro

- Les règles perso et d'équipe qui se recouvrent au bureau (premier sujet).
- Le seuil du relais (200 000 au départ).
- Le coût du plugin superpowers et ses doublons avec le natif.

## Approche par sous-agents

Si le condensé dépasse ce qu'on lit bien, ou si tu t'aperçois avoir survolé une source, propose à Gabriel de lancer un sous-agent par source (changelog, Readeck, règles et skills) plutôt que de tout lire dans cette session.

## Readeck

L'instance et le jeton sont dans `~/.config/readeck/config`, deux lignes shell `READECK_URL=…` et `READECK_TOKEN=…`. **Lis ce fichier dans le même appel shell que `curl`, jamais seul** : ne fais ni `cat` du fichier ni `echo` de la variable, ni `curl -v`. Ni le jeton ni l'URL n'apparaissent dans la conversation. Si le fichier manque, dis-le et passe la source.

Authentification : en-tête `Authorization: Bearer $READECK_TOKEN`. La page `/docs/api` de l'instance n'est pas lisible avec ce jeton (403) : les chemins ci-dessous ont été vérifiés par appel réel le 13/12/2026.

```bash
bash -c 'set -a; . ~/.config/readeck/config
  curl -s -H "Authorization: Bearer $READECK_TOKEN" \
    "$READECK_URL/api/bookmarks?labels=ia&range_start=$(date -d "7 days ago" +%F)&sort=-created&limit=50"'
```

- `GET /api/bookmarks` : liste JSON. Filtres : `labels=ia` (étiquette), `range_start=AAAA-MM-JJ` (date d'ajout, avec `range_end` pour borner), `sort=-created` (récents d'abord), `limit` et `offset`. Pagination dans les en-têtes `Link` (`rel="next"`), `Total-Count` et `Total-Pages` : si `Total-Count` dépasse `limit`, pagine avec `offset`. Ne lis des en-têtes que la ligne `Total-Count` (`curl -D "$h"` avec `h=$(mktemp)` : le corps reste sur la sortie standard, puis `grep -i '^total-count' "$h"`) : l'en-tête `Link` contient l'URL de l'instance, ne l'affiche jamais. Un signet a notamment `id`, `title`, `url`, `site_name`, `created`, `labels`, `description`, `reading_time`, `read_progress` (le lu ou non), `has_article`.
- `GET /api/bookmarks/{id}/article` : contenu de l'article, en HTML.
- `GET /api/bookmarks/{id}/article.md` : le même en Markdown (`text/markdown`) : préfère-le. Lis d'abord `title` et `description` de la liste, et n'ouvre que les articles qui touchent à Claude Code, aux règles ou aux skills.
