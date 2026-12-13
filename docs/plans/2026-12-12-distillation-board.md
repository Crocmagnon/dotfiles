# Distillation de la base chef-board : propositions

Étape 3 de `2026-12-12-sortie-du-chef.md`. Rien n'est écrit dans les dépôts avant l'accord de
Gabriel sur ce document : pour chaque ligne, il garde, change ou écarte la proposition.

Lu le 12/12 dans `~/.local/state/claude-chef-ui/board.db` (copie JSON archivée dans
`~/pCloudDrive/Archives/2026-12-12 - chef-board distillation JSON/`) : 33 règles, 26 notes, 113 frictions, 4 ressources, les 21 cartes ni finies
ni abandonnées. Lus aussi : les rôles `worker.md` et `reviewer.md` de dotfiles, qui partent à
l'étape 5. Pas lus un par un : les 543 entrées « fait », les 393 points, les 157 cartes finies ou
abandonnées (leur suite est dans les PR et les dépôts). La base du bureau, copiée dans
`~/Downloads/board.db` le 11/12, est lue à part : section 10.

Fil conducteur, la règle du rasoir d'Occam : n'écrire que ce qui manque à sa destination, et ne
capitaliser que sur ce qui peut revenir.

## Décisions de Gabriel (12/12) et suivi

| Section | Décision | Suivi |
|---|---|---|
| 1 | La session principale fusionne, pas un sous-agent, et sans demander dans les dépôts délégués ; stack, `chezmoi apply`, nixos restent dans dotfiles | reader-hub#115, reader-kobo#73, reader-xteink#54, dotfiles#100, nixos-config#103 fusionnées |
| 2 | ok | reader-hub#114 fusionnée |
| 3 | ok ; fork à régler aussi pour reader-xteink | reader-kobo#72, reader-xteink#53 fusionnées |
| 4 | ok ; dépendances élargies : pas d'auth écrite soi-même sauf cas spécifiques, jamais de crypto maison | dotfiles#99 |
| 4, bureau | fusions en `--ff-only`, donc PR empilées | dotfiles#99 (règles du bureau) |
| 5 | ok ; une seule skill, avec une section pour la session qui lance la relecture, générique (toute forge, tout type de projet) | dotfiles#99 fusionnée ; dotfiles#102 (vocabulaire du chef retiré) relue, à fusionner |
| 6 | entrées du chef retirées, entrée Stash réécrite ; stack, `chezmoi apply`, nixos-config : déplacer dans le projet ? | dotfiles#99 pour la première partie ; la seconde est ouverte (même limite que la section 1) |
| 7 | ok | nixos-config#102, arch-config#5 (`à tester`) |
| 8 | ok ; seule suite : un `CLAUDE.md` pour YNAB | `~/pCloudSync/ynab/CLAUDE.md` écrit (hors git) |
| 9 | worktrees xteink supprimés ; sauvegarde flash dans pCloud `Archives` ; bases maison et bureau archivées dans pCloud | 4 worktrees supprimés le 12/12 ; `Archives/2026-12-09 - X4 Pro sauvegarde flash.bin` (md5 vérifié) ; références corrigées dans reader-hub#115 et reader-xteink#54 |
| 10 | ok ; « nos dépôts » = projets Stash ; état brouillon Stash au lieu de `wip`/`ready` ; règles du bureau templatées, section serveur | dotfiles#99 ; infos du serveur à compléter au bureau |

## En bref

| Destination | Quoi |
|---|---|
| Permissions exactes | un essai, dans reader-hub seul : la fusion des PR de la session |
| `ecosystem.md` de reader-hub | 4 ajouts : décision Plato, merge commit de l'amont, 3 suites ouvertes |
| `CLAUDE.md` des dépôts | reader-kobo (fork `gh`, montage Kobo), reader-xteink (sauvegarde flash, « lead session ») |
| Règles perso | jobs lourds, noms en clair ; dépendances en option |
| Skill de relecture | la méthode de `reviewer.md`, sans le chef, pour les sous-agents Opus |
| Issues | nixos-config#102, arch-config (PowerDevil à tester) |
| `autoMode.allow` | 3 gardées, 3 retirées (chef), 2 réécrites sans le chef (fusions des liseuses ; PR Stash du bureau, réécrite d'ici) |
| Rien | outillage du chef, accords ponctuels, tags, frictions du chef |
| Bureau, global (section 10) | règles du bureau (chiffrées) : fenêtre de prod, PR prête, tests Go bridés ; `autoMode.allow` réécrit dès ici ; ménage des worktrees du hook |
| Bureau, dépôts pro (section 10) | à reprendre au bureau, rien n'est écrit d'ici |

## 1. Délégations : un essai de permission exacte

L'étude veut une délégation en règle de permission exacte, plus jamais une phrase pour le
classifieur. Les refus du mode auto relevés au board touchent surtout claude-chef-ui, et beaucoup
viennent de la forme de la commande (`-R` au lieu de `--repo`, `&&`, réécriture rtk) ; dans les
dépôts gardés, seuls reader-kobo#69 (rtk) et nixos-config#100 (accord donné sur la page). L'argument
tient, mais il est plus faible qu'il n'y paraît.

Une règle `allow` exacte passe sans le classifieur, donc sans aucune des gardes que la phrase
actuelle lui demande. Les limites relevées à la relecture :

- un `*` avale aussi les espaces : `gh pr merge * --repo … --squash *` laisse passer `--admin` ou
  `--auto` ; `git push origin refs/tags/v*` laisserait passer un second ref, `main` compris ;
- la règle vaut pour les sous-agents : un implémenteur Sonnet pourrait fusionner sa propre PR avant
  la relecture (aujourd'hui le classifieur le refuse) ;
- à l'entrée en mode auto, les règles à chemin avec joker et les commandes `run` d'un gestionnaire
  de paquets sont retirées (doc des modes de permission) : `dev/stack/up.sh*` et `mise run srv-1`
  pourraient ne pas s'appliquer.

> [!TIP]
> **Proposition** : un seul essai, dans reader-hub (pas de protection de branche, donc `--admin`
> n'y contourne rien) : `.claude/settings.json` versionné avec
> `Bash(gh pr merge --repo Crocmagnon/reader-hub --squash --match-head-commit *)`, et la forme
> exacte de la commande dans son `CLAUDE.md` (le numéro de PR en dernier). Les conditions
> (relecture passée, CI verte) restent du texte. On étend aux autres dépôts à l'usage, ou on revient
> à `autoMode.allow` si l'essai déçoit.

> [!IMPORTANT]
> **À trancher** : accepter qu'un sous-agent puisse fusionner dans reader-hub, avec seulement la
> consigne écrite pour l'en empêcher. Sinon, garder les fusions dans `autoMode.allow`, où le
> classifieur les refuse aux sous-agents.

Écartés :

- **tags de version** (version-tags) : aucun dépôt de liseuse n'a de `CHANGELOG.md` ni de tag `v*`
  ; leurs releases sont `kobo-*` et `xteink-*`, qui publient un firmware proposé aux liseuses par
  OTA, et `docs/reader-xteink/AGENTS.md` veut l'ordre explicite de Gabriel. La règle ne servait
  qu'à claude-chef-ui ;
- **`mise run srv-1`** (nixos-deploy-main) : il déploie la branche courante, voulu pour essayer une
  branche sur le serveur ; en `allow`, plus rien ne vérifierait « `main` seulement » ;
- **nixos-config, reader-kobo, reader-xteink** : attendent l'essai de reader-hub ; leurs fusions
  restent dans `autoMode.allow` (section 6) ;
- web-view-merge, web-view-live-deploy, dotfiles-bump-chef, merge-hors-regle-explique,
  phase2-autonomie, phase2-page-dabord : règles du chef ou chantiers finis.

## 2. `ecosystem.md` de reader-hub

Il tient déjà les permissions et les suites des liseuses. N'y manquent que :

- **Décisions encore valables** : suivre thataboy/plato (plato-follow-upstream) ; hard fork
  seulement quand une fusion coûte plus d'un jour ou que la réécriture de la base Plato est
  programmée (étude reader-kobo #65) ;
- **Permissions** : une fusion de thataboy/plato dans reader-kobo se fait en merge commit, jamais
  en squash, sinon la suivante reconflicte sur tous les commits (note kobo-upstream-merge-commit) ;
- **Suites ouvertes** (reader-kobo et reader-xteink ont les issues désactivées) :
  - diagnostic du crash de la Libra Colour du 2/12, à la prochaine occurrence : lire dans
    `info.log` les lignes `boot:` / `plato-supervisor:` et le dmesg du premier refus de veille
    (carte liseuses-colour-crash) ;
  - dictionnaire de Plato : la première recherche charge l'index entier (8,8 s pour le Wiktionnaire
    français, 4,8 s pour l'anglais, reader-kobo#71), accepté pour l'instant ; pistes : chargement
    en tâche de fond à l'ouverture du livre, index pré-trié, index compact (carte
    liseuses-dictionnaire-prechargement) ;
  - Wi-Fi de Plato plus lent que celui de Nickel : mesurer puis comparer (carte liseuses-wifi-plato).

Déjà présents, rien à ajouter : X4 Pro reçue et essai avant fusion, essais H₂O, synchro de veille
de la X4 Pro, un seul déploiement à la fois, sauvegarde de la base. Stack locale et liseuses USB :
la règle perso « Exclusive resource » les couvre.

## 3. `CLAUDE.md` / `AGENTS.md` des dépôts

| Dépôt | À ajouter | Source |
|---|---|---|
| reader-kobo | Fork : `gh repo set-default Crocmagnon/reader-kobo` dans chaque clone, sinon `gh pr create` vise l'amont (thataboy/plato#2 ouverte par erreur) | note reader-kobo-main, friction du 3/12 |
| reader-kobo | Libra Colour et H₂O peuvent être montées ensemble, `KOBOeReader` ou `KOBOeReader1` : lire `.kobo/version` avant d'écrire | note kobo-mount |
| reader-xteink | Sauvegarde flash de la X4 Pro de Gabriel : `~/x4pro-flash-backup-20261209.bin` (desktop maison) | ressource x4pro |
| reader-xteink | « the lead session merges » désigne le chef : à remplacer par la session qui a ouvert la PR | `AGENTS.md` sur `origin/main` |

Chaque PR part de `origin/main` et vérifie d'abord que le point n'y est pas déjà.

## 4. Règles perso (`gabriel-workflow.md.tmpl`)

| Proposition | Machines | Source |
|---|---|---|
| **Jobs lourds** : le texte des rôles `worker.md` / `reviewer.md`, repris tel quel avec sa garde (serveur du bureau sans systemd utilisateur ; ailleurs `systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0`, node `--max-old-space-size=2048`, PlatformIO `-j 4`, `/tmp` en RAM, kill `CONSTRAINT_MEMCG`) | toutes | note jobs-lourds-memoire, rôles |
| **Noms en clair** : ce que Gabriel lit nomme les choses, pas « phase 2 » ni « 2.10b » seuls ; le numéro peut suivre entre parenthèses | toutes | règle parler-sans-numeros |
| *Option* **Dépendances** : la bibliothèque standard est une préférence, pas une règle ; jamais d'OIDC ou de crypto écrite soi-même, une implémentation éprouvée (go-oidc + x/oauth2) | toutes | règle oidc-lib (un épisode, claude-chef-ui) |
| **Branche à jour** : en commençant, vérifier que la branche part de la tête à jour de sa cible (`git fetch`, `git merge-base --is-ancestor origin/<cible> HEAD`), sinon rebaser | toutes | `worker.md` |

Déjà couvert, à écarter : doc-pages, diagnostic-opus, relectures-modele, carte-a-tester,
docs-merge, heures UTC (« Times given to the user »). Le ménage couvre déjà le squash (« PR merged
with the worktree's HEAD as the PR head ») ; `--delete-branch` (un cas, cause non établie) : rien.

## 5. Skill de relecture

Les relectures se font maintenant en sous-agent Opus de la session. La méthode de `reviewer.md`
est le meilleur acquis du board et part à l'étape 5 avec les rôles.

> [!TIP]
> **Proposition** : une skill perso `relecture` dans dotfiles, que la session donne à lire au
> sous-agent dans son brief. Elle reprend de `reviewer.md` les sections Entrée, Ce que tu cherches,
> Ce que tu exécutes, Ce que tu ne fais pas et Rapport, sans ce qui suppose le chef (`SendMessage`
> à `chef`, points, frictions, pause, worktree du chef). Le verdict devient la réponse finale du
> sous-agent.

## 6. `autoMode.allow` de dotfiles (`settings.json.tmpl`)

| Entrée | Proposition |
|---|---|
| Stack reader-hub (`up.sh`, `down.sh`) | garder (une règle exacte risque d'être retirée en mode auto) |
| `chezmoi apply` d'une PR dotfiles fusionnée | garder |
| nixos-config : fusion `--admin` par la session du dépôt | garder |
| Redéployer claude-chef-ui | retirer (étape 5) |
| Chef : `claude stop` / `claude rm` | retirer |
| Chef : fusion en squash (reader-hub, reader-kobo, reader-xteink, claude-chef-ui) | réécrire pour « la session qui a ouvert la PR », sans claude-chef-ui ; reader-hub en sort si l'essai de la section 1 réussit |
| Chef : tags de version | retirer |
| Bureau : PR Stash (rebase, `ready`), cite chef-board et le chef | réécrire sans le chef, d'ici (section 10) ; l'effet ne se vérifie qu'au bureau |

## 7. Cartes ouvertes

| Carte | Proposition |
|---|---|
| liseuses-colour-crash, liseuses-dictionnaire-prechargement, liseuses-wifi-plato | `ecosystem.md` (section 2) |
| liseuses-x4pro-veille | rien : déjà dans les suites d'`ecosystem.md` |
| srv-1-paperless | issue nixos-config#102 |
| poste-maison-powerdevil-684 | issue arch-config `à tester` : observer l'écran après une longue inactivité (6.8.4-1 installée, debug retiré) ; ou fermer si rien vu |
| poste-zram-8g | rien ; à rouvrir si les lags reviennent |
| dotfiles-relais-phase0 | rien : `claude plugin list` montre `relais@inline` (toast non vérifié) |
| dotfiles-analyse-claued, dotfiles-explorer-workflows | rien : études lues et tranchées |
| dotfiles-delegation-scripts | rien : dotfiles#87 déjà fermée ; la session setup-delegation part à l'étape 5 |
| dotfiles-regles-menage, dotfiles-chef-md-maigrir, chef-* (8) | rien : sans objet sans le chef ; chef-reevaluation et chef-flux-mesure remplacées par la rétro |

## 8. Sans destination

- **Notes du chef et du bureau** : apply-settings-gabriel, bureau-chef-ui-port, bureau-migration,
  bureau-vm, chef-79-suite, chef-decisions-0512, chef-fish, chef-fusion-forme,
  chef-md-handover-launching, chef-ui-procedures, phase2-suite, projet-unique,
  schema-v8-deploiement, sf-permissions-essai, software-factory-decisions, tout-en-cartes,
  web-view-ordre-phases.
- **Notes déjà en place ou caduques** : reader-hub-main, paperless-dossier (vérifié : `CLAUDE.md`,
  `.claude/rules/classement.md` et la skill `traiter-inbox` y sont), memo-pas-clone, x4pro.
- **Règles du chef** : chef-outillage-gel, chef-pas-bloquant, handoffs, worker-handoff,
  quota-5h-pause, oidc-2fa, redact-best-effort, review-fuzz, readers-arbitrage, hub-stack,
  xteink-sync-keep (section 9).
- **Frictions** : une centaine concerne le chef, chef-board, les passations ou les refus sous règle
  du board. Celles qui touchent aussi les sessions natives, une ligne chacune, rien à écrire sauf
  avis contraire :
  - `claude --bg … --add-dir <dir> "<brief>"` : `--add-dir` est variadique et avale le brief ;
    mettre le brief avant, ou `--` (la règle de coaching conseille `--add-dir`) ;
  - la garde d'isolation d'un worktree refuse un autre dépôt, les commandes composées, celles qui
    contiennent « github » ou `nix eval` ; un script de contournement y a effacé trois tests sans
    rien signaler (7 frictions) ;
  - `git commit --amend` + `--force-with-lease` refusé sur sa propre branche ;
  - une session de fond finie ne répond plus à `SendMessage` ; `--resume` en lance une copie sous un
    nouvel id ;
  - `claude --bg --help` lance une vraie session ;
  - downloader-go : le golangci-lint du devshell nix (go1.26) refuse le `go.mod` en 1.27 → issue
    downloader-go si toujours vrai ;
  - YNAB : les exports LCL recalculent le solde d'ouverture depuis le solde courant, un écart
    passager se propage sur tout l'historique → `~/pCloudSync/ynab` n'a pas de `CLAUDE.md` : en
    créer un ?

## 9. Ménage hors base (étape 5)

- artifacts du terminal et de la vue unique (5 pages, note chef-menage-restant) : suppression à
  proposer une par une ;
- sessions et worktrees gardés : xteink-sync 1 à 4 (journal SDD hors git), x4pro, setup-delegation ;
- worktrees de dotfiles (`.claude/worktrees/nvme-ecritures`, `passation-chef-*`…), clones
  `dotfiles-wt-*` dans `~/Projects`, ~140 vieilles branches `chezmoi-wt` ;
- la base elle-même : `~/.local/state/claude-chef-ui/board.db`, à archiver ou supprimer une fois
  ce document appliqué.

## 10. Base du bureau

Lue le 12/12 dans `~/Downloads/board.db` (copie du 11/12 ; JSON dans `bureau/` de l'archive pCloud
ci-dessus) : 24 règles, 17 notes, 61 frictions, 7 projets, les 5 cartes ni finies ni abandonnées.

Le dépôt est public : le détail (propositions globales, écartés, frictions, ce qui est à reprendre
au bureau) est dans `encrypted_2026-12-12-distillation-board-bureau.md`, chiffré par git-crypt, à
côté de ce fichier.
