---
name: retro
description: "Use when Gabriel asks for the weekly retro (rétro hebdomadaire) of his Claude Code setup: measure the week from atuin, read the sources (Claude Code changelog, Readeck articles tagged `ia`, personal and team rules and skills), and propose at most three changes."
---

# Rétro hebdomadaire

Tu fais la rétro de la semaine de Gabriel avec Claude Code : des chiffres, des incidents qui peuvent revenir, trois propositions au plus. Tu réponds en français, « tu » à Gabriel. Rien n'est modifié avant sa décision.

## Déroulé

Les 7 étapes, dans l'ordre.

1. **Dire d'où tu tournes** et ce que tu ne pourras pas voir. `chezmoi execute-template '{{ get . "work" }}'` donne `true` au bureau. atuin synchronise les quatre machines : les chiffres couvrent bureau et maison (colonnes `% bureau` et `% maison` du condensé). Seule la lecture des skills d'équipe (sia-skills, sur Stash) dépend du lieu : elle n'est possible qu'au bureau (étape 3).
2. **Mesurer** : `~/.claude/skills/retro/mesure.py --sortie "${TMPDIR:-/tmp}/retro.md"`, puis lis le fichier. Option `--semaines N` (7 par défaut : la semaine et les 6 précédentes, pour la tendance). Sans `--sortie`, le condensé va sur la sortie standard. Le script est en lecture seule ; il lit `atuin threads` et s'arrête avec le code 2 et un message si `atuin` manque ou si le format d'un fil a changé : dis-le tel quel, ne devine pas de chiffres. Il donne les chiffres par semaine (tokens en équivalent entrée, outillage, chef et travail, bureau et maison, sessions qui ont atteint 200 000 de contexte, relais, refus du mode auto en nombre et pour 100 M de tokens, appels de skills superpowers), puis le condensé de la semaine (corrections de Gabriel, refus, sessions les plus coûteuses). Pour les refus, juge la tendance sur le ratio, jamais sur le nombre : il suit surtout le volume de travail. Vaut aussi pour dire si une décision passée a servi : à ratio dans la fourchette des semaines d'avant, ne conclus pas.
3. **Lire les sources**, sur la semaine écoulée seulement (pas l'arriéré, qui reviendrait chaque semaine) :
   - **Changelog de Claude Code** : `gh api repos/anthropics/claude-code/contents/CHANGELOG.md -H 'Accept: application/vnd.github.raw'` (ou la page brute du dépôt `anthropics/claude-code`). Les titres de versions du changelog n'ont pas de date : date les versions par `gh api 'repos/anthropics/claude-code/releases?per_page=30' --jq '.[]|[.tag_name,.published_at]|@tsv'`, puis ne garde que les sections du changelog des versions publiées dans la fenêtre. Si le modèle par défaut a changé, propose un audit des consignes (`/doctor prompt-audit`).
   - **Readeck**, articles étiquetés `ia` ajoutés dans la semaine, lus ou non (section suivante).
   - **Règles et skills perso** : `~/.claude/rules`, `~/.claude/skills`.
   - **Au bureau seulement**, skills d'équipe du clone `sia-skills` (`~/Projects/*/isupport/sia-skills`) : `git -C <clone> fetch`, puis `git show origin/<branche par défaut>:<chemin>` (branche par défaut : `git -C … symbolic-ref --short refs/remotes/origin/HEAD`). Jamais de `pull` ni de changement de branche : le clone est partagé. C'est sur ce dépôt (Stash) que va la PR d'un changement qui touche ces skills.
4. **Ne retenir qu'une classe d'incidents qui peut revenir** : plusieurs occurrences, ou un risque qui se répétera. Jamais un cas isolé.
5. **Présenter à Gabriel** en artifact (règle « Documents to read in artifacts » de ses règles : skill `md2page`, titre `<repo>: <chemin>` si c'est un fichier ; sinon page à part) : les chiffres et leur tendance, les incidents retenus, puis **trois propositions au plus**. Chacune dit ce qu'elle **ajoute**, ce qu'elle **retire**, sa **source** (incident, article ou nouveauté) et le **dépôt** touché. **Un mécanisme avant une phrase** : pour ce qui est revenu deux fois, cherche d'abord un réglage qui rend l'erreur impossible, sinon un contrôle (test, linter, CI obligatoire), et n'ajoute une phrase aux règles que faute de mieux ; la prose remplacée disparaît en même temps. Relis d'abord les PR fusionnées par les rétros passées (`gh pr list --state merged`, elles portent l'historique des décisions) : une rétro n'ajoute pas plus qu'elle ne retire, semaine après semaine.
6. **Gabriel tranche** dans la conversation. N'écris rien avant.
7. **Seulement ensuite**, une **PR par dépôt touché** (dotfiles sur GitHub, règles ou skills d'équipe sur Stash), chacune avec la relecture indépendante habituelle.

## Approche par sous-agents

Readeck passe déjà par un sous-agent. Si le condensé dépasse ce qu'on lit bien, ou si tu t'aperçois avoir survolé une autre source, propose à Gabriel de lancer un sous-agent par source (changelog, règles et skills) plutôt que de tout lire dans cette session.

## Readeck

Lance `~/.claude/skills/retro/readeck.py --sortie "${TMPDIR:-/tmp}/readeck.md"` (option `--jours N`, 7 par défaut). Le script lit lui-même `~/.config/readeck/config` : ne lis ni n'affiche jamais ce fichier, il contient le jeton et l'URL de l'instance. **Vérifie son code de sortie avant tout** : 2 (config absente, Readeck en erreur ; message sans URL ni jeton) : dis-le, passe la source et ne touche pas au fichier, qui peut dater d'une rétro précédente.

Si le code est 0, **ne lis pas le fichier toi-même** : il est volumineux (environ 110 Ko, 28 000 tokens). Confie-le à un sous-agent Sonnet (outil Agent, `model: "sonnet"`) avec son chemin et cette consigne : pour chaque article, rendre son titre, son URL d'origine et au plus trois puces sur ce qui pourrait s'appliquer à l'outillage Claude Code de Gabriel (skills, règles, hooks, mods, workflow), ou « rien d'applicable ». Tu ne lis que ce résumé, et n'ouvres un article en entier que si une proposition s'appuie dessus.

La sortie est en Markdown : un titre par article étiqueté `ia` ajouté dans la fenêtre, lu ou non, du plus récent au plus ancien, avec sa date d'ajout et l'URL de l'article d'origine, suivi de son texte. Sans article, une ligne le dit.
