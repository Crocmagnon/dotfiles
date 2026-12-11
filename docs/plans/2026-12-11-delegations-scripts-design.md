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
| Où il l'accorde | depuis la page du chef seulement ; la CLI `chef-board` refuse | 11/12, point `setup-delegation-regles-gabriel` |
| Partage entre machines | une base pré-chargée depuis les dotfiles ; promouvoir une règle locale en PR plus tard (carte `chef-regles-partagees-pr`, à valider) | 11/12, dans la session |
| Essai sur liseuse | boutons « Réussi » / « Échec » sur les points d'essai, réservés à la page ; la commande exige un essai Réussi sur le SHA | 11/12, point `setup-delegation-essais` |
| Approche | **C** : sous-commandes de `chef-board`. Le projet ne doit pas dépendre des dotfiles de Gabriel pour être partagé | 11/12, point `setup-delegation-approche` |
| Suite | les recommandations 8 (faire maigrir `chef.md`) et 9 (ménage des règles) découlent de celle-ci | brief du chef |

## Buts, non-buts, anti-buts

**Buts.** Chaque geste délégué devient une sous-commande de `chef-board` (dépôt claude-chef-ui) qui vérifie
elle-même toutes les conditions qu'énonce la prose aujourd'hui, autorisée par une règle `permissions.allow`
exacte. Maison (GitHub) et bureau (Stash). Tout le mécanisme vit dans claude-chef-ui et marche sans les dotfiles
de Gabriel ; ses dotfiles n'apportent que ses données (fichier de règles de base, permissions de son
`settings.json`).

**Non-buts.**

- Les accords ponctuels (« fusionne #723 ») : dits dans la session du chef, le classifieur les juge comme
  aujourd'hui ; la reco 9 en fera des notes à échéance.
- La lecture des journaux OTF (bureau) et la stack de dev de reader-hub : de la lecture seule ou un script du
  dépôt ; leur prose reste. La stack pourra passer à une permission exacte sur `dev/stack/up.sh` dans le dépôt
  reader-hub, hors de cette carte.
- `claude rm` sur les worktrees de `wt-add` : c'est la reco 11 (session setup-petits) ;
  `chef-board session end` s'appuie sur ce qu'elle livre.

**Anti-buts.** Une permission exacte court-circuite le classifieur : une commande qui oublie une condition de la
prose est pire qu'aujourd'hui. Une commande qui laisse le chef s'accorder un droit, ou modifier sa propre garde,
est un échec même si elle marche.

## Modèle de menace

Les commandes protègent contre les **erreurs** : mauvais SHA (une tête poussée après la relecture), mauvais
dépôt, CI rouge ou en cours, relecture absente, essai non fait, push sur la branche d'une autre session, apply
d'un fichier modifié à la main. Elles ne prétendent pas arrêter un agent qui voudrait tricher (il tourne sous le
même utilisateur Unix) ; elles retirent seulement les chemins par lesquels il pourrait s'accorder un droit **en
suivant ses consignes** :

- les droits viennent de la page, jamais de la CLI ;
- les permissions (`~/.claude/settings.json`) restent appliquées par Gabriel lui-même ;
- la garde vit dans claude-chef-ui, que le chef fusionne et redéploie lui-même (règles `web-view-merge`,
  `web-view-live-deploy`) : c'est la faille propre à l'approche C, fermée ci-dessous.

### Fermer la faille : le chef ne change pas sa propre garde

Avec C, la commande qui vérifie une fusion est le binaire `chef-board` lui-même. Sans précaution, le chef
pourrait fusionner une PR de claude-chef-ui qui affaiblit la garde, la redéployer, puis s'en servir. Quatre
verrous, du plus fort au plus faible :

1. **Pas de push direct sur `main`** : un ruleset GitHub sur `main` de claude-chef-ui (pas de push direct, pas
   de force-push, pas de suppression, sans contournement, admin compris). Tout passe par une PR, donc par
   `chef-board pr merge` ou par Gabriel. Gabriel le pose lui-même (réglage du dépôt).
2. **La garde est délimitée et se protège elle-même** : le code de la garde vit dans des paquets dédiés
   (`internal/domain/delegation`, ses adaptateurs, ses gestionnaires HTTP, l'authentification de la page, les
   migrations de ses tables, le câblage de ses sous-commandes, `go.mod`/`go.sum`). Leur liste est **codée en
   dur** dans le binaire, pas dans une règle de la page. `chef-board pr merge` refuse toute PR de claude-chef-ui
   qui touche l'un de ces chemins : elle revient à Gabriel. La liste étant elle-même dans un chemin gardé, la
   changer revient aussi à Gabriel.
3. **La frontière est testée** : un test, dans la garde, échoue si un paquet de la garde importe un paquet
   interne hors de la liste, ou si du code hors de la liste écrit dans les tables de délégation ou les champs
   d'essai. Une PR qui contourne la frontière casse ce test et la CI, donc n'est pas fusionnable par le chef.
4. **Pas de redéploiement d'une garde non fusionnée** : `chef-board redeploy` refuse un code non fusionné qui
   diffère de `main` sur un chemin gardé (voir la commande).

Limite : la frontière repose sur des chemins et un test ; un changement hors de la garde qui en modifie le
comportement sans enfreindre le test reste possible. Le point `setup-delegation-garde-chef-ui` demande à
Gabriel s'il s'en contente ou s'il préfère fusionner lui-même toutes les PR de code de claude-chef-ui.

## Approches

| | Quoi | Pour | Contre |
|---|---|---|---|
| A | commandes Python dédiées dans les dotfiles | garde hors de portée du chef | le projet dépend des dotfiles de Gabriel : écarté par Gabriel |
| B | hook `PreToolUse` qui reconnaît `gh pr merge`, `git push --force-with-lease`, `git tag`… | les rôles changent peu | analyse de lignes de shell libres : fragile ; une forme non reconnue retombe sur le classifieur |
| **C (choisie)** | sous-commandes de `chef-board` (Go) | tests et CI existants, lecture directe du board ; partageable avec le projet | le chef fusionne et redéploie claude-chef-ui : faille fermée ci-dessus |

## Ce qui remplace quoi

Noms indicatifs, à fixer à la construction.

| Prose actuelle (`autoMode.allow`) | Sous-commande | Qui l'appelle |
|---|---|---|
| fusion en squash par le chef (reader-hub, reader-kobo, reader-xteink, claude-chef-ui ; docs seules ; montée claude-chef-ui dans dotfiles ; montée reader-hub dans nixos-config) | `chef-board pr merge <url> <sha>` | chef |
| fusion d'une PR nixos-config par la session du dépôt, après build à blanc de srv-1 | `chef-board pr merge` (la règle dit « session du dépôt ») | session dans nixos-config |
| tag de version | `chef-board tag <dépôt> vX.Y.Z <sha>` | chef |
| rebase + `--force-with-lease` + `ready` (bureau en prose ; maison dans `worker.md`) | `chef-board pr ready` (et `--back`) | worker ; le chef pour le seul passage en `ready` |
| `chezmoi apply <cible>` d'une PR dotfiles fusionnée | `chef-board apply <cible>` | chef ou session |
| redéploiement local de claude-chef-ui | `chef-board redeploy` | chef ou session |
| `claude stop` / `claude rm` des sessions du board | `chef-board session end <nom>` | chef |
| (nouveau) verdict du relecteur | `chef-board pr verdict <url> <sha> pass\|changes\|fail` | relecteur |

## Les pièces

Toutes dans claude-chef-ui, selon la disposition Go habituelle : le domaine `internal/domain/delegation`
déclare ses ports (board, forge, git, chezmoi, claude, systemd) et reçoit les adaptateurs.

### 1. Règles de délégation

Une nouvelle sorte de règle, structurée, distincte des règles en prose actuelles :

| Champ | Exemple |
|---|---|
| `id` | `hub-merge` |
| `repo` | `github.com/Crocmagnon/reader-hub`, ou `stash:<projet>/<dépôt>` au bureau |
| `action` | `merge`, `tag`, `apply`, `deploy`, `ready`, `session-end` |
| `by` | `chef` ou `session` (session qui travaille dans ce dépôt) |
| conditions | `review` (verdict sur le SHA), `ci`, `trial` + `trialPaths`, `docsOnly` + `docsPaths`, `onlyPaths`, `exceptPaths`, `onlyChange` (vérificateur nommé, ci-dessous), `localCheck` (commande lancée par la sous-commande), `admin` (fusion `--admin`) |
| `source` | `page` ou `base` |
| `given` | date et circonstance |

- Création, modification, suppression : **depuis la page seulement** (requête HTTP authentifiée). La CLI les lit
  (`chef-board list delegations --json`) et n'a aucune sous-commande pour les écrire.
- Base partagée : un fichier de même schéma, chargé au démarrage, affiché sur la page en lecture seule,
  `source = base`. Son chemin est une option du serveur ; le projet marche sans. Celui de Gabriel vient de ses
  dotfiles (`~/.config/claude-chef-ui/delegations.toml`) et ne contient rien du bureau en clair (dépôts du
  bureau : seulement sur le board du bureau, ou dans un fichier `encrypted_`).
- Retrait immédiat : supprimer la règle sur la page.

### 2. Essais

- Un point `trial` porte le SHA essayé et la PR (`point open --kind trial --sha <sha> --pr <url>`).
- La page lui ajoute deux boutons, « Réussi » et « Échec », qui ferment le point avec un résultat structuré
  (`trialResult`, `trialAt`) ; seule la page peut les poser. Une réponse en texte reste possible ; la session
  qui reçoit « ça marche » dans sa session demande à Gabriel ce clic.
- Un essai groupé (plusieurs PR sur un même flash) cite chaque PR et son SHA.

### 3. Verdicts de relecture

`chef-board pr verdict <url> <sha> pass|changes|fail --as <relecteur>` : le relecteur l'appelle à la fin de son
rapport. Le verdict va dans le board (dépôt, n, SHA, verdict, nom et id de session, heure) et s'affiche sur la
carte. `pr merge` et `pr ready` ne croient que le dernier verdict sur le SHA exact.

Report après rebase : quand `pr ready` rebase une tête relue, il compare le `git patch-id --stable` du diff de la
PR avant et après ; égal, il ajoute un verdict `pass` « reporté de <ancien SHA> » ; différent (conflit résolu,
contexte modifié), rien n'est reporté et il faut une relecture du nouveau SHA (`git range-diff`).

Limite assumée : un relecteur sous-agent partage l'id de session du chef ; le verdict protège contre une fusion
sans relecture ou sur un autre SHA, pas contre un chef qui écrirait un faux verdict.

### 4. Les sous-commandes

Commun à toutes :

- **Codes de sortie** : 0 fait ; 1 refusé (condition non remplie, raison sur une ligne) ; 2 usage ; 3 « pas
  encore » (CI en cours, à relancer plus tard ; la commande n'attend jamais, le chef ne bloque pas son fil).
- **Sortie** : chaque condition vérifiée, une ligne `ok` / `refusé` avec la valeur vue (SHA, état de CI, id du
  point d'essai, règle).
- **Journal** : chaque décision dans le board (sous-commande, arguments, appelant, conditions, résultat),
  visible sur la page, pour comprendre un refus sans relancer.
- **Appelant** : `CLAUDE_CODE_SESSION_ID` ; « chef » = l'id `chefSessionId` du board ; « session du dépôt » = une
  ligne du board dont le worktree est dans ce dépôt.
- **Base** : les sous-commandes de délégation lisent la base du serveur et refusent `-db` / `CHEF_BOARD_DB`
  quand ils pointent ailleurs (une base de test ne doit pas porter de règles) ; les tests passent par le domaine.

#### `chef-board pr merge <url> <sha> [--trial <point>]`

1. Une règle `merge` existe pour ce dépôt et cet appelant (`by`).
2. Pour claude-chef-ui : la PR ne touche aucun chemin de la garde (liste codée en dur) ; sinon refus, la PR
   revient à Gabriel.
3. La PR est ouverte, vise la branche par défaut, et sa tête est `<sha>`.
4. Un verdict `pass` du relecteur sur `<sha>` (ou reporté par un rebase).
5. Selon la règle et les fichiers touchés par la PR :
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
     .#nixosConfigurations.srv-1.config.system.build.toplevel --dry-run`), lancée dans un worktree détaché sur
     `<sha>`, puis supprimé.
6. Fusion : GitHub `gh pr merge <n> --repo <dépôt> --squash --match-head-commit <sha> [--admin]` (jamais
   `--auto`) ; Stash : `POST …/pull-requests/<n>/merge?version=<v>` après avoir relu `fromRef.latestCommit`.

#### `chef-board tag <dépôt> vX.Y.Z <sha>`

Règle `tag` ; `<sha>` sur `origin/main` ; le `CHANGELOG.md` à `<sha>` a une entrée `X.Y.Z` ; le tag n'existe ni
en local ni sur `origin` ; `git tag -a vX.Y.Z -m vX.Y.Z <sha>` puis `git push origin refs/tags/vX.Y.Z`, rien
d'autre.

#### `chef-board pr ready [--back]`

Dans le worktree de la session, sur la branche de sa PR :

1. la branche n'est pas la branche par défaut ; elle est la tête d'une PR ouverte ; cette PR est sur la ligne du
   board de l'appelant ;
2. un verdict `pass` sur la tête actuelle ;
3. `git fetch`, rebase sur `origin/<base de la PR>` (la branche parente pour une PR empilée) ; conflit →
   `git rebase --abort` et refus ;
4. report du verdict (ci-dessus) ;
5. `git push --force-with-lease=<branche>:<ancienne tête> origin <branche>`, cette branche seulement ;
6. GitHub : `gh pr ready` ; Stash : titre `wip` → `ready` et `draft=false`.

`--back` : l'inverse du point 6, sans condition de verdict. Le chef appelle `chef-board pr ready --pr <url>`
pour le seul point 6 sur la PR d'une session du board, jamais de push.

#### `chef-board apply <cible>`

Règle `apply` pour le dépôt source de chezmoi ; ce dépôt est sur sa branche par défaut, propre, égal à son
`origin` après `git fetch` ; la cible est gérée par chezmoi et n'est ni `~/.claude/settings.json`, ni le fichier
de règles de base, ni un script `run_*`, ni un dossier ; `chezmoi status <cible>` ne montre aucune modification
locale depuis le dernier apply (première colonne vide) : sinon refus, c'est peut-être une retouche à la main de
Gabriel. Affiche `chezmoi diff <cible>`, puis `chezmoi apply <cible>`. Ne dépend que de chezmoi, pas des
dotfiles de Gabriel.

#### `chef-board redeploy`

Règle `deploy` pour claude-chef-ui ; dans un clone de claude-chef-ui, après `git fetch`, l'arbre est propre et :

- soit `HEAD` est un ancêtre de `origin/main` (code fusionné) ;
- soit la règle permet le code non fusionné (`web-view-live-deploy`) et `git diff origin/main...HEAD` ne touche
  aucun chemin de la garde.

Puis `go install ./cmd/claude-chef-ui ./cmd/chef-board` dans le dossier du binaire qui tourne, `chef-board list
chef` (migration), le redémarrage du serveur (commande donnée par la règle : `systemctl --user restart
claude-chef-ui` chez Gabriel), les dernières lignes de son journal et la version qui tourne.

#### `chef-board session end <nom>`

Appelant : le chef. La session est sur le board (ou c'est le chef lui-même, à sa relève) ; `claude stop <id>`,
puis `claude rm <id>` sans `--discard-unpushed` ni `--force-remove-worktree`. Le cas d'une PR fusionnée en
squash (commits vus comme non poussés) suit la reco 11.

### 5. Permissions

Dans le `settings.json` de chaque utilisateur, `permissions.allow` reçoit une règle par sous-commande
(`Bash(chef-board pr merge *)`, …), jamais `Bash(chef-board *)` ; le README de claude-chef-ui les donne. Chez
Gabriel : `dot_claude/settings.json.tmpl`, où `autoMode.allow` perd les paragraphes remplacés ; Gabriel applique
lui-même `~/.claude/settings.json`. À vérifier au début de la construction : qu'en mode auto ces règles ne sont
pas retirées comme trop larges, et qu'une commande enchaînée (`chef-board pr merge … && autre`) n'est pas
couverte en entier.

### 6. Tests

Dans claude-chef-ui, `go test` : chaque condition a un test qui la fait échouer, avec de faux `gh`, `git`,
`claude`, `chezmoi` et un faux serveur Stash ; le test de frontière de la garde. Puis un essai réel par
sous-commande (maison : une PR jetable d'un dépôt de test ; bureau : une PR Stash de test).

## Phases

Chacune donne une PR relisible seule. Les PR de claude-chef-ui qui créent la garde la touchent toutes : Gabriel
les fusionne, dès la première.

1. **claude-chef-ui** : règles de délégation (page, lecture CLI, fichier de base), boutons d'essai et SHA sur les
   points d'essai, verdicts, liste des chemins gardés et test de frontière. Version, puis montée dans les
   dotfiles.
2. **claude-chef-ui** : `pr merge` et `pr ready` pour GitHub, tests.
3. **claude-chef-ui** : `tag`, `apply`, `redeploy`, `session end`.
4. **claude-chef-ui, bureau** : Stash (`pr ready`, `pr merge`), essayé au bureau.
5. **dotfiles** : permissions exactes, retrait de la prose, fichier de base de Gabriel ; Gabriel applique
   `settings.json` et pose le ruleset de `main` de claude-chef-ui. Gabriel recrée ses règles de fusion sur la
   page (le chef lui en prépare la liste).
6. **Rôles** : `chef.md`, `worker.md`, `reviewer.md` appellent les sous-commandes ; c'est l'entrée des recos 8
   et 9.

Le plan d'implémentation ira dans `claude-chef-ui/docs/plans/`, où ce document le rejoindra.

## Ce qui en découle pour les recos 8 et 9

- **Reco 8** : `chef.md` perd les formes exactes de commande (`--repo`, `--match-head-commit`, une commande par
  appel), les explications sur les refus du mode auto et les conditions de fusion recopiées : une ligne par
  sous-commande suffit, elle dit pourquoi elle refuse.
- **Reco 9** : les règles de fusion en prose (`hub-merge`, `kobo-merge`, `xteink-merge`, `web-view-merge`,
  `docs-merge`, `dotfiles-bump-chef`, `nixos-merge`, `nixos-reader-hub-bump`, `version-tags`, `handoffs`)
  deviennent des règles de délégation sur la page et disparaissent de la liste en prose. Incohérence à trancher
  à ce moment-là : `xteink-merge` (essai par Gabriel sur la X4 Pro) contre la prose (essais simulateur vérifiés
  par le chef).

## Laissé au constructeur

Noms exacts des sous-commandes et des champs, format du fichier de base, détail du faux Stash, découpage des
paquets de la garde. Choix faits sans Gabriel, à relire : verdicts et journal dans le board ; docs seules =
`docs/**` et `*.md` par défaut, réglable par règle.

## Questions ouvertes

- Garde de claude-chef-ui (point `setup-delegation-garde-chef-ui`).
- Bureau : quels dépôts Stash auront des règles de fusion permanentes ; à créer sur la page du bureau, rien à
  décider ici.

## Handoff

Session setup-delegation (id 3f4ac397, reprise de 04557745), 11/12 au soir.

- Branche `delegations-design`, worktree `~/.local/share/chezmoi/.claude/worktrees/setup-delegation`, PR
  brouillon Crocmagnon/dotfiles#87. `docs/` est ignoré par git : `git add -f` pour ce fichier.
- Page : https://claude.ai/artifact/JvuxZGYWN5krRnvXqZtTpg (titre `dotfiles: docs/plans/2026-12-11-delegations-scripts-design.md`).
- Carte `dotfiles-delegation-scripts` (en `design`, y reste). Idée annexe : carte `chef-regles-partagees-pr`.
- Points fermés : `setup-delegation-autorite`, `setup-delegation-regles-gabriel` (A), `setup-delegation-essais`
  (A), `setup-delegation-approche` (C). Ouvert : `setup-delegation-garde-chef-ui`.
- Reste à faire : relecture de cette version ; retouches en commits séparés ; accord de Gabriel ; puis
  `superpowers:writing-plans` (plan dans claude-chef-ui).
- Ne pas refaire : la lecture de l'étude, des règles et frictions du board (résumées ci-dessus) ; les questions
  déjà tranchées.
- Recouvrement : `chef-board session end` attend la reco 11 de setup-petits.
