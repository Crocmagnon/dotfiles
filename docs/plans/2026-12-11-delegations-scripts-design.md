# Délégations par commandes vérifiées et permissions exactes

Conception du 11/12/2026, carte `dotfiles-delegation-scripts`. Elle part de la recommandation 2 de l'étude du
setup Claude (`docs/analyse-setup-claude-2026-12-11.md`, artifact 29X5ebv3CFPC5txeFF616A). Rien n'est construit
avant l'accord de Gabriel sur ce document.

## Pourquoi

Le mode auto juge en prose (`autoMode.allow` de `dot_claude/settings.json.tmpl`) les gestes que Gabriel a délégués
une fois pour toutes : fusions par le chef, tags de version, `chezmoi apply` d'une PR fusionnée, redéploiement de
claude-chef-ui, rebase + `--force-with-lease` + passage en `ready`, `claude stop` / `rm`. Le classifieur
interprète la prose à chaque appel, et il se trompe dans les deux sens :

- 374 refus du mode auto, dont 287 depuis le 02/12 ; 43 fusions refusées à la maison, 18 au bureau, souvent
  pour la même forme de commande qui passait une minute avant (claude-chef-ui #95, #97, #138, #140, #215, #264) ;
- `chezmoi apply` refusé 19 fois malgré l'accord permanent ; push `--force-with-lease` et passage en `ready`
  refusés à chaque rebase au bureau ; tags refusés (aucune prose ne les couvrait au début) ;
- 128 messages de Gabriel du type « ok pour fusionner / pousser / appliquer / supprimer », et autant de points
  `[méca]`.

Réussite : ces gestes passent du premier coup quand leurs conditions sont remplies, et sont refusés avec une
raison lisible sinon. Les points `[méca]` et les « ok pour » disparaissent pour ce qui est délégué.

## Décisions de Gabriel

| Sujet | Décision | Quand |
|---|---|---|
| Outillage du chef | gelé (règle `chef-outillage-gel`), sauf les recommandations retenues, dont celle-ci | 11/12 |
| Qui accorde un droit | Gabriel seul, sans PR ; le chef ne peut pas s'en accorder | 11/12, dans la session |
| Où il l'accorde | depuis la page du chef seulement (derrière son 2FA) ; la CLI `chef-board` refuse | 11/12, point `setup-delegation-regles-gabriel` |
| Partage entre machines | une base pré-chargée depuis les dotfiles ; promouvoir une règle locale en PR plus tard (carte `chef-regles-partagees-pr`, à valider) | 11/12, dans la session |
| Essai sur liseuse | boutons « Réussi » / « Échec » sur les points d'essai, réservés à la page ; le script exige un essai Réussi sur le SHA | 11/12, point `setup-delegation-essais` |
| Approche | **en attente** : point `setup-delegation-approche` (reco : commandes dédiées dans les dotfiles) | |
| Suite | les recommandations 8 (faire maigrir `chef.md`) et 9 (ménage des règles) découlent de celle-ci | brief du chef |

## Buts, non-buts, anti-buts

**Buts.** Chaque geste délégué devient une commande qui vérifie elle-même toutes les conditions qu'énonce la prose
aujourd'hui, autorisée par une règle `permissions.allow` exacte. Maison (GitHub) et bureau (Stash).

**Non-buts.**

- Les accords ponctuels (« fusionne #723 ») : dits dans la session du chef, le classifieur les juge comme
  aujourd'hui ; la reco 9 en fera des notes à échéance.
- La lecture des journaux OTF (bureau) et la stack de dev de reader-hub : de la lecture seule ou un script du
  dépôt ; leur prose reste. La stack pourra passer à une permission exacte sur `dev/stack/up.sh` dans le dépôt
  reader-hub, hors de cette carte.
- `claude rm` sur les worktrees de `wt-add` : c'est la reco 11 (session setup-petits) ; `chef-session-end`
  s'appuie sur ce qu'elle livre.

**Anti-buts.** Une permission exacte court-circuite le classifieur : une commande qui oublie une condition de la
prose est pire qu'aujourd'hui. Une commande qui laisse le chef s'accorder un droit, ou modifier sa propre garde,
est un échec même si elle marche.

## Modèle de menace

Les commandes protègent contre les **erreurs** : mauvais SHA (une tête poussée après la relecture), mauvais
dépôt, CI rouge ou en cours, relecture absente, essai non fait, push sur la branche d'une autre session, apply
d'un fichier modifié à la main. Elles ne prétendent pas arrêter un agent qui voudrait tricher (il tourne sous le
même utilisateur Unix) ; elles retirent seulement les chemins par lesquels il pourrait s'accorder un droit **en
suivant ses consignes** :

- les droits viennent de la page (2FA de Gabriel), jamais de la CLI ;
- la vérification vit dans les dotfiles, que seul Gabriel fusionne ; `~/.claude/settings.json`, les commandes et
  leur bibliothèque sont exclus de tout apply délégué ;
- le chef fusionne lui-même claude-chef-ui (règle `web-view-merge`) : une PR de claude-chef-ui qui touche le code
  des règles de délégation ou des boutons d'essai lui est refusée (chemins exclus de la règle) et revient à
  Gabriel.

## Approches

| | Quoi | Pour | Contre |
|---|---|---|---|
| **A (reco)** | commandes Python dédiées dans les dotfiles (`chef-merge`, `chef-tag`, `pr-ready`, `chef-apply`, `chef-redeploy`, `chef-session-end`), une permission exacte chacune | arguments fixes, pas d'analyse de shell ; garde hors de portée du chef ; testable | les rôles changent pour les appeler (c'est la reco 8) |
| B | hook `PreToolUse` qui reconnaît `gh pr merge`, `git push --force-with-lease`, `git tag`… et les autorise si les conditions passent | les rôles changent peu | analyse de lignes de shell libres (`-R` / `--repo`, enchaînements) : fragile ; une forme non reconnue retombe sur le classifieur |
| C | sous-commandes de `chef-board` (Go) | tests et CI existants, lecture directe du board | le chef fusionne et redéploie claude-chef-ui : il pourrait réécrire sa propre garde |

La suite du document suppose A ; elle sera reprise si Gabriel choisit autrement.

## Ce qui remplace quoi

| Prose actuelle (`autoMode.allow`) | Commande | Qui l'appelle |
|---|---|---|
| fusion en squash par le chef (reader-hub, reader-kobo, reader-xteink, claude-chef-ui ; docs seules ; montée claude-chef-ui dans dotfiles ; montée reader-hub dans nixos-config) | `chef-merge <dépôt> <n> <sha>` | chef |
| fusion d'une PR nixos-config par la session du dépôt, après build à blanc de srv-1 | `chef-merge` (la règle dit « session du dépôt ») | session dans nixos-config |
| tag de version | `chef-tag <dépôt> vX.Y.Z <sha>` | chef |
| rebase + `--force-with-lease` + `ready` (bureau en prose ; maison dans `worker.md`) | `pr-ready` (et `pr-ready --back`) | worker ; le chef pour le seul passage en `ready` |
| `chezmoi apply <cible>` d'une PR dotfiles fusionnée | `chef-apply <cible>` | chef ou session |
| redéploiement local de claude-chef-ui depuis `main` | `chef-redeploy <clone>` | chef ou session |
| `claude stop` / `claude rm` des sessions du board | `chef-session-end <nom>` | chef |

## Les pièces

### 1. Règles de délégation (claude-chef-ui)

Une nouvelle sorte de règle, structurée, distincte des règles en prose actuelles :

| Champ | Exemple |
|---|---|
| `id` | `hub-merge` |
| `repo` | `github.com/Crocmagnon/reader-hub`, ou `stash:<projet>/<dépôt>` au bureau |
| `action` | `merge`, `tag`, `apply`, `deploy`, `ready`, `session-end` |
| `by` | `chef` ou `session` (session qui travaille dans ce dépôt) |
| conditions | `review` (verdict sur le SHA), `ci`, `trial` + `trialPaths`, `docsOnly` + `docsPaths`, `onlyPaths`, `exceptPaths`, `onlyChange` (vérificateur nommé, ci-dessous), `localCheck` (commande lancée par le script), `admin` (fusion `--admin`) |
| `source` | `page` ou `dotfiles` |
| `given` | date et circonstance |

- Création, modification, suppression : **depuis la page seulement** (requête HTTP authentifiée). La CLI
  `chef-board` les lit (`list delegations --json`) et refuse de les écrire.
- Base partagée : un fichier des dotfiles (`~/.config/claude-delegation/base.toml`, même schéma), chargé au
  démarrage, affiché sur la page en lecture seule, `source = dotfiles`. Il ne contient rien du bureau en clair
  (dépôts du bureau : seulement sur le board du bureau, ou dans un fichier `encrypted_`).
- Retrait immédiat : supprimer la règle sur la page.

### 2. Essais (claude-chef-ui)

- Un point `trial` porte le SHA essayé et la PR (`point open --kind trial --sha <sha> --pr <url>`).
- La page lui ajoute deux boutons, « Réussi » et « Échec », qui ferment le point avec un résultat structuré
  (`trialResult`, `trialAt`) ; seule la page peut les poser. Une réponse en texte reste possible ; la session
  qui reçoit « ça marche » dans sa session demande à Gabriel ce clic.
- Un essai groupé (plusieurs PR sur un même flash) cite chaque PR et son SHA.

### 3. Verdicts de relecture (dotfiles)

`review-verdict <url de PR> <sha> pass|changes|fail` : le relecteur l'appelle à la fin de son rapport.
Ligne ajoutée à `~/.local/state/claude-delegation/verdicts.jsonl` (dépôt, n, SHA, verdict, nom et id de
session, heure). `chef-merge` et `pr-ready` ne croient que le dernier verdict sur le SHA exact.

Report après rebase : quand `pr-ready` rebase une tête relue, il compare le `git patch-id --stable` du diff de la
PR avant et après ; égal, il ajoute un verdict `pass` « reporté de <ancien SHA> » ; différent (conflit résolu,
contexte modifié), rien n'est reporté et il faut une relecture du nouveau SHA (`git range-diff`).

Limite assumée : un relecteur sous-agent partage l'id de session du chef ; le verdict protège contre une fusion
sans relecture ou sur un autre SHA, pas contre un chef qui écrirait un faux verdict.

### 4. Les commandes (dotfiles)

Python, bibliothèque standard seulement (les scripts qui enchaînent des appels d'API sont en Python, règle de
Gabriel). Une bibliothèque commune (`~/.local/lib/claude-delegation/` : board, git, GitHub par `gh`, Stash par
REST, verdicts, journal) et un point d'entrée par commande dans `~/.local/bin/`.

Commun à toutes :

- **Codes de sortie** : 0 fait ; 1 refusé (condition non remplie, raison sur une ligne) ; 2 usage ; 3 « pas
  encore » (CI en cours, à relancer plus tard ; la commande n'attend jamais, le chef ne bloque pas son fil).
- **Sortie** : chaque condition vérifiée, une ligne `ok` / `refusé` avec la valeur vue (SHA, état de CI, id du
  point d'essai, règle).
- **Journal** : chaque décision dans `~/.local/state/claude-delegation/log.jsonl` (commande, arguments,
  appelant, conditions, résultat), pour comprendre un refus sans relancer.
- **Appelant** : `CLAUDE_CODE_SESSION_ID` ; « chef » = l'id `chefSessionId` du board ; « session du dépôt » = une
  ligne du board dont le worktree est dans ce dépôt.

#### `chef-merge <dépôt> <n> <sha> [--trial <point>]`

1. Une règle `merge` existe pour ce dépôt et cet appelant (`by`).
2. La PR est ouverte, vise la branche par défaut, et sa tête est `<sha>`.
3. Un verdict `pass` du relecteur sur `<sha>` (ou reporté par un rebase).
4. Selon la règle et les fichiers touchés par la PR :
   - `docsOnly` : tous les chemins dans `docsPaths` (par défaut `docs/**`, `*.md`) → seule la relecture compte ;
   - `ci` : tous les checks de `<sha>` réussis ; un check en cours → code 3 ;
   - `trial` : si un chemin est dans `trialPaths`, un point d'essai `Réussi` sur `<sha>` (ou son équivalent
     rebasé) pour cette PR ;
   - `onlyPaths` / `exceptPaths` : sinon refus, et le message dit quel chemin déborde (règle
     `merge-hors-regle-explique`) ;
   - `onlyChange` : vérificateur nommé, par exemple `chezmoidata-version claudeChefUi.version` (une seule ligne
     changée, et le tag visé existe) ou `flake-input reader-hub` (dans `flake.lock`, seul le nœud `reader-hub`
     change ; commentaires permis dans `hosts/srv-1/services/reader-hub.nix`) ;
   - `localCheck` : la commande de la règle (nixos-config : `nix build
     .#nixosConfigurations.srv-1.config.system.build.toplevel --dry-run`), lancée par le script dans un
     worktree détaché sur `<sha>`, puis supprimé.
5. Fusion : GitHub `gh pr merge <n> --repo <dépôt> --squash --match-head-commit <sha> [--admin]` (jamais
   `--auto`) ; Stash : `POST …/pull-requests/<n>/merge?version=<v>` après avoir relu `fromRef.latestCommit`.

#### `chef-tag <dépôt> vX.Y.Z <sha>`

Règle `tag` ; `<sha>` sur `origin/main` ; le `CHANGELOG.md` à `<sha>` a une entrée `X.Y.Z` ; le tag n'existe ni
en local ni sur `origin` ; `git tag -a vX.Y.Z -m vX.Y.Z <sha>` puis `git push origin refs/tags/vX.Y.Z`, rien
d'autre.

#### `pr-ready [--back]`

Dans le worktree de la session, sur la branche de sa PR :

1. la branche n'est pas la branche par défaut ; elle est la tête d'une PR ouverte ; cette PR est sur la ligne du
   board de l'appelant ;
2. un verdict `pass` sur la tête actuelle ;
3. `git fetch`, rebase sur `origin/<base de la PR>` (la branche parente pour une PR empilée) ; conflit →
   `git rebase --abort` et refus ;
4. report du verdict (ci-dessus) ;
5. `git push --force-with-lease=<branche>:<ancienne tête> origin <branche>`, cette branche seulement ;
6. GitHub : `gh pr ready` ; Stash : titre `wip` → `ready` et `draft=false`.

`--back` : l'inverse du point 6, sans condition de verdict. Le chef appelle `pr-ready --pr <url>` pour le seul
point 6 sur la PR d'une session du board, jamais de push.

#### `chef-apply <cible>`

Règle `apply` pour dotfiles ; le dépôt source de chezmoi est sur `main`, propre, égal à `origin/main` après
`git fetch` ; la cible est gérée par chezmoi et n'est ni `~/.claude/settings.json`, ni une commande ou la
bibliothèque de délégation, ni `~/.config/claude-delegation/`, ni un script `run_*`, ni un dossier ; `chezmoi
status <cible>` ne montre aucune modification locale depuis le dernier apply (première colonne vide) : sinon refus,
c'est peut-être une retouche à la main de Gabriel. Affiche `chezmoi diff <cible>`, puis `chezmoi apply <cible>`.

#### `chef-redeploy <clone>`

Règle `deploy` pour claude-chef-ui ; après `git fetch`, `HEAD` est un ancêtre de `origin/main`, l'arbre est
propre ; `GOBIN=$HOME/.local/bin mise exec go@1.27 -- go install ./cmd/claude-chef-ui ./cmd/chef-board`,
`chef-board list chef`, `systemctl --user restart claude-chef-ui`, puis les dernières lignes de `journalctl
--user -u claude-chef-ui` et la version qui tourne. Jamais depuis une branche non fusionnée (la règle
`web-view-live-deploy` en dit plus : à revoir dans la reco 9).

#### `chef-session-end <nom>`

Appelant : le chef. La session est sur le board (ou c'est le chef lui-même, à sa relève) ; `claude stop <id>`,
puis `claude rm <id>` sans `--discard-unpushed` ni `--force-remove-worktree`. Le cas d'une PR fusionnée en
squash (commits vus comme non poussés) suit la reco 11.

### 5. Permissions

Dans `dot_claude/settings.json.tmpl`, `permissions.allow` reçoit une règle par commande
(`Bash(chef-merge *)`, …), et `autoMode.allow` perd les paragraphes remplacés. Gabriel applique lui-même
`~/.claude/settings.json`. À vérifier au début de la construction : qu'en mode auto ces règles ne sont pas
retirées comme trop larges, et qu'une commande enchaînée (`chef-merge … && autre`) n'est pas couverte en entier.

### 6. Tests

Dans un dossier ignoré par chezmoi (`.tests/claude-delegation/`), `python3 -m unittest` : chaque condition a un
test qui la fait échouer, avec de faux `gh`, `git`, `chef-board`, `claude` et un faux serveur Stash sur le PATH.
Puis un essai réel par commande (maison : une PR jetable d'un dépôt de test ; bureau : une PR Stash de test).

## Phases

Chacune donne une PR relisible seule.

1. **claude-chef-ui** : règles de délégation (page, lecture CLI, base des dotfiles), boutons d'essai et SHA sur
   les points d'essai. Version, puis montée dans les dotfiles.
2. **dotfiles** : bibliothèque, `review-verdict`, `chef-merge` et `pr-ready` pour GitHub, tests.
3. **dotfiles** : `chef-tag`, `chef-apply`, `chef-redeploy`, `chef-session-end`.
4. **dotfiles, bureau** : Stash (`pr-ready`, `chef-merge`), essayé au bureau.
5. **dotfiles** : permissions exactes, retrait de la prose, base partagée ; Gabriel applique `settings.json`.
   Gabriel recrée ses règles de fusion sur la page (le chef lui en prépare la liste).
6. **Rôles** : `chef.md`, `worker.md`, `reviewer.md` appellent les commandes ; c'est l'entrée des recos 8 et 9.

## Ce qui en découle pour les recos 8 et 9

- **Reco 8** : `chef.md` perd les formes exactes de commande (`--repo`, `--match-head-commit`, une commande par
  appel), les explications sur les refus du mode auto et les conditions de fusion recopiées : une ligne par
  commande suffit, la commande dit pourquoi elle refuse.
- **Reco 9** : les règles de fusion en prose (`hub-merge`, `kobo-merge`, `xteink-merge`, `web-view-merge`,
  `docs-merge`, `dotfiles-bump-chef`, `nixos-merge`, `nixos-reader-hub-bump`, `version-tags`, `handoffs`)
  deviennent des règles de délégation sur la page et disparaissent de la liste en prose. Incohérences à trancher
  à ce moment-là : `xteink-merge` (essai par Gabriel sur la X4 Pro) contre la prose (essais simulateur vérifiés
  par le chef) ; `web-view-live-deploy` (redéploiement depuis une étape non fusionnée) contre la prose (depuis
  `main` seulement).

## Laissé au constructeur

Noms exacts des commandes et des champs, format du fichier de base, emplacement des tests, détail du faux
Stash. Choix faits sans Gabriel, à relire : verdicts dans un fichier local plutôt que sur le board (pas de
nouvelle fonction dans claude-chef-ui pour ça) ; une bibliothèque commune plutôt que des scripts autonomes ;
docs seules = `docs/**` et `*.md` par défaut, réglable par règle.

## Questions ouvertes

- Approche (point `setup-delegation-approche`).
- Bureau : quels dépôts Stash auront des règles de fusion permanentes ; à créer sur la page du bureau, rien à
  décider ici.

## Handoff

Session setup-delegation (id 04557745), 11/12 au soir, passée au seuil de contexte.

- Branche `delegations-design`, worktree `~/.local/share/chezmoi/.claude/worktrees/setup-delegation`, PR
  brouillon Crocmagnon/dotfiles#87. `docs/` est ignoré par git : `git add -f` pour ce fichier.
- Carte `dotfiles-delegation-scripts` (en `design`, y reste). Idée annexe : carte `chef-regles-partagees-pr`.
- Points fermés : `setup-delegation-autorite`, `setup-delegation-regles-gabriel` (A), `setup-delegation-essais`
  (A). Ouvert : `setup-delegation-approche`, à fermer à la réponse, puis reprendre le document si ce n'est pas A.
- Reste à faire : publier ce document en artifact (`md2page`, titre `dotfiles: docs/plans/2026-12-11-delegations-scripts-design.md`) ;
  rapport au chef pour la relecture ; retouches en commits séparés ; accord de Gabriel ; puis
  `superpowers:writing-plans`.
- Ne pas refaire : la lecture de l'étude, des règles et frictions du board (résumées ci-dessus) ; les questions
  déjà tranchées.
- Recouvrement : `chef-session-end` attend la reco 11 de setup-petits.
