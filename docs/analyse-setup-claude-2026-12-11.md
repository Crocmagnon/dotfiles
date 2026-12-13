# Analyse du setup Claude : garder, retirer, changer

Étude du 11/12/2026, sans aucune modification. Objectif : amélioration continue et lean. On garde ce qui
fait gagner du temps ou des tokens, on retire ce qui ralentit.

## Sources et méthode

| Source | Volume | Ce qu'on en tire |
|---|---|---|
| `atuin threads` (4 machines, synchronisées) | 3 403 conversations du 28/09 au 11/12/2026, dont 1 193 sessions principales et 2 210 sous-agents | tokens, modèles, dépôts, messages de Gabriel, appels d'outils, refus du mode auto |
| `chef-board list frictions` (maison) | 111 frictions, 02/12 → 11/12 | irritants vécus |
| Base chef-board du **bureau** (copie de sdev du 11/12) | 61 frictions (02/12 → 10/12) et 24 règles | idem, côté bureau |
| `chef-board list rules` (maison) | 32 règles | consignes permanentes |
| `chef-board tokens` (maison, depuis le 08/12 16 h 40) | 6 699 requêtes, 360 $ pondérés | coût par rôle et par modèle |
| Dépôt dotfiles, `dot_claude/` | `chef.md`, `worker.md`, `reviewer.md`, règles, `settings.json.tmpl`, hooks, skills | ce qui est chargé à chaque session |

Machines : **bureau** = serveur de travail sdev (1 628 conversations, où tourne le chef du bureau) et laptop de travail (61) ; **maison** =
desktop (1 625) et laptop Framework (89).

> [!NOTE]
> **Unité de coût.** Faute de prix par modèle dans atuin, les comparaisons utilisent des *tokens pondérés* :
> entrée ×1, écriture de cache ×1,25, lecture de cache ×0,1, sortie ×5. C'est un indicateur relatif, pas une
> facture ; il ne distingue pas Opus de Sonnet. Les montants en dollars viennent de `chef-board tokens`
> (prix publics, maison seulement).

**Limites.** Les compactions ne sont pas visibles dans les captures atuin (0 détectée) ; le contexte est mesuré
par le pic par session. Les messages comptés sont ceux des sessions principales ; un brief de lancement
(« Tu es … ») n'est pas compté comme message de Gabriel. Les frictions et règles du bureau ont été lues
dans une copie de sa base, faite le 11/12.

Le dépôt est public : les identifiants du bureau cités en preuve (dépôts, PR, chantiers, frictions) sont
dans `encrypted_analyse-setup-claude-2026-12-11-bureau.md`, chiffré par git-crypt, à côté de ce fichier.

## Chiffres clés

| | Maison | Bureau |
|---|---|---|
| Sessions principales | 641 | 552 |
| Messages de Gabriel par jour, avant le chef (28/09 → 01/12) | ≈ 48 | ≈ 55 |
| Messages de Gabriel par jour, depuis le chef (02/12 → 11/12) | ≈ 181 | ≈ 87 |
| Refus du mode auto (total / depuis le 02/12) | 191 / 162 | 183 / 125 |
| Sessions au pic de contexte > 250 k / > 500 k | 147 / 15 | 109 / 15 |
| Pic de contexte médian / 90e centile | 124 k / 299 k | 127 k / 324 k |
| Sessions « chef » depuis le 02/12 | 78 (≈ 210 tours chacune) | 41 (≈ 190 tours) |

### Où partent les tokens depuis le 02/12

| Poste | Maison | Bureau |
|---|---|---|
| Développement de l'outillage du chef (claude-chef-ui, chef-board, leurs relectures) | **52 %** | — |
| Coordination (sessions « chef » et leurs sous-agents) | **27 %** | 18 % |
| Sessions de relecture hors outillage | 1 % | 7 % |
| Travail (tout le reste) | **20 %** | **76 %** |

Avant le 02/12, 99 % des tokens allaient au travail, sur les deux sites.

`chef-board tokens` (maison, trois derniers jours) : workers 51 % (184 $), chef 26 % (93 $), relecteurs
20 % (73 $), sous-agents 2 %. Par requête : Opus ≈ 0,060 $, Sonnet ≈ 0,028 $. Le chef relit en moyenne
≈ 181 k tokens de contexte à chaque requête (306 M lus en cache sur 1 687 requêtes), les workers ≈ 164 k, les
relecteurs ≈ 122 k.

> [!IMPORTANT]
> **Constat principal.** Au bureau, le chef coûte environ un cinquième des tokens, et le travail garde les
> trois quarts : le modèle tient. À la maison, depuis dix jours, quatre cinquièmes des tokens vont à
> construire et faire tourner le chef, un cinquième au travail qu'il coordonne. Et Gabriel envoie près de
> quatre fois plus de messages par jour qu'avant. La moitié de cet écart tient à la construction de l'outil :
> c'est un investissement, mais il n'a pas encore de borne.

## Recommandations

Légende : **Garder** (ça marche, ne pas y toucher), **Retirer** (enlever), **Changer** (garder l'idée, changer
la forme). Portée : 🏠 maison, 🏢 bureau, 🏠🏢 les deux. Elles sont classées par gain attendu. Les recommandations 4, 5, 6, 10 et 12 étaient
déjà traitées en tout ou partie avant l'étude : elles sont marquées « Garder » avec la date du correctif.

### Synthèse

| # | Verdict | Recommandation | Gain attendu | Portée |
|---|---|---|---|---|
| 1 | Changer | Borner le développement de l'outillage du chef | jusqu'à la moitié des tokens maison | 🏠 |
| 2 | Changer | Délégations par scripts vérifiés et permissions exactes, plus par prose au classifieur | ≈ 290 refus en 10 jours, ≈ 130 « ok pour … » de Gabriel | 🏠🏢 |
| 3 | Changer | Relève plus tôt : seuil de contexte 250 k → 150 k | ≈ 30 % des lectures de cache du chef et des workers longs | 🏠🏢 |
| 4 | Garder | Tableau des modèles de `chef.md` (05/12), à appliquer aux builds | ≈ moitié du coût par requête sur ces builds | 🏠🏢 |
| 5 | Garder | Une seule source de réveil pour le chef (fait le 06/12) | — | 🏠🏢 |
| 6 | Garder | Fusions constatées par le board, PR brouillon par les workers (faits les 05 et 08/12) | — | 🏠🏢 |
| 7 | Changer | Relectures Opus bornées au diff et au verdict | une partie des 20 % de relecture | 🏠🏢 |
| 8 | Changer | Faire maigrir `chef.md` (48 Ko) | ≈ 5-8 % du coût du chef, et de la fiabilité | 🏠🏢 |
| 9 | Changer | Ménage des règles du board : consignes ponctuelles avec échéance | lecture plus courte à chaque relève, moins d'erreurs | 🏠🏢 |
| 10 | Garder | Lancement du chef par fish : environnement complet des sessions `--bg` (corrigé le 08/12) | — | 🏢 |
| 11 | Changer | `claude rm` sur les worktrees créés par `wt-add` | un `git worktree remove` à la main par suppression | 🏠🏢 |
| 12 | Garder | Horodatage par chef-board lui-même (fait le 04/12) | — | 🏠🏢 |
| 13 | Changer | Règle « jobs lourds sous systemd-run » conditionnelle | évite une consigne inapplicable | 🏢 |
| 14 | Retirer | Essais DeepSeek / opencode, une fois le bilan accepté | tokens et refus du mode auto | 🏢 |
| 15 | Retirer | Plugins désactivés et leurs marketplaces | lisibilité | 🏠🏢 |
| 16 | Garder | Retrait de rtk | — | 🏠🏢 |
| 17 | Garder | Superpowers, md2page, hooks session-age et memory-guard, tmp hors tmpfs | — | 🏠🏢 |
| 18 | Garder | Règle « accord relayé ne compte pas » | — | 🏠🏢 |
| 19 | Garder | Points autonomes sur le board, relectures Sonnet pour les petites PR | — | 🏠🏢 |

### 1. Borner le développement de l'outillage du chef — Changer — 🏠

- **Quoi.** Passer claude-chef-ui et chef-board en « correctifs seulement » pendant deux semaines, puis
  regarder `chef-board tokens` et le nombre de messages de Gabriel. Une nouvelle fonction n'entre que si une
  friction datée la justifie.
- **Gain.** Jusqu'à 52 % des tokens maison depuis le 02/12 (472 M pondérés sur 917 M), et une part du
  temps de Gabriel (essais, validations, fusions de la vue web).
- **Preuve.** 443 sessions dans claude-chef-ui et 424 dans chef-board, de 1 625 sur le desktop ; v0.17.3 le
  11/12 ; `chef.md` modifié 77 fois en neuf jours ; 49 commits `dot_claude` le seul 04/12. Messages de
  Gabriel à la maison : ≈ 48 par jour avant, ≈ 181 depuis.
- **Pourquoi c'est lean.** L'outil a désormais l'essentiel (board, points, cartes, relèves). Chaque version
  coûte une montée dans les dotfiles, un redéploiement, un essai par Gabriel, et réécrit les consignes que
  les sessions doivent réapprendre.

### 2. Délégations : scripts vérifiés et permissions exactes — Changer — 🏠🏢

- **Quoi.** Remplacer les paragraphes en prose de `autoMode.allow` (fusion par le chef, tags, apply chezmoi,
  redéploiement, rebase et passage en `ready`) par de petits scripts qui **vérifient eux-mêmes** leurs
  conditions, autorisés par des règles `permissions.allow` exactes. Par exemple `chef-merge <dépôt> <n> <sha>`
  qui vérifie que la règle du dépôt existe sur le board, que le verdict du relecteur porte sur ce `<sha>` et
  que la CI est verte, puis fusionne ; `pr-ready <n>` qui rebase, pousse en `--force-with-lease` la seule
  branche de la session et passe la PR en `ready`. Le classifieur n'a plus à interpréter une consigne : la
  condition est dans le code, relisible et testée.
- **Gain.** La plus grosse source de friction sur les deux sites : chaque refus coûte un tour, souvent un
  point `[méca]` et un passage de Gabriel dans une session.
- **Preuve.**
  - Bureau, 03/12 : `claude rm` de sessions finies refusé pour quatre sur six, `claude stop` de l'ancien
    chef refusé à la passation ; 08/12 : lancement d'un sous-agent implémenteur refusé.
  - 374 refus du mode auto en 1 193 sessions, dont 287 (77 %) depuis le 02/12 ; motif « Destructive or
    Unwanted Actions » 149 fois, « Undermining Oversight » 34.
  - Fusions refusées : 43 à la maison, 18 au bureau. Refus « apparemment aléatoires » pour la même forme de
    commande : claude-chef-ui #37, #40 (04/12), #95, #97, #138, #140 (05/12), #215 (07/12), #264 (08/12) ;
    une partie venait de `-R` au lieu de `--repo` (friction chef-merge-forme-R) : une forme exacte que seul
    un script garantit.
  - `chezmoi apply` refusé 19 fois à la maison malgré la règle web-view-live-deploy (05/12, 06/12, 11/12).
  - Bureau : push `--force-with-lease` sur sa propre branche refusé à chaque rebase (trois PR Stash le
    07/12, une le 10/12) ; passage en `ready` refusé (08/12, 09/12) ; fusion Stash refusée jusqu'à une
    permission locale (09/12).
  - Gabriel a écrit 128 messages du type « ok pour fusionner / pousser / appliquer / supprimer ».
- **À garder en tête.** Une permission exacte contourne le classifieur : le script doit porter toutes les
  conditions qu'énonce aujourd'hui la prose, et rester dans le dépôt pour relecture.

### 3. Relève plus tôt : seuil 250 k → 150 k — Changer — 🏠🏢

- **Quoi.** Baisser `$sessionMaxContext` de `settings.json.tmpl` de 250 000 à 150 000 pour les sessions
  longues (workers de refactor ou de suite de PR), et le seuil de relève du chef, réglable dans
  claude-chef-ui (8 h et 250 k par défaut, `chef-board chef handover due`), à la même valeur.
- **Gain.** Une requête relit tout le contexte : le coût d'un tour croît avec sa taille. Passer d'une
  moyenne de ≈ 180 k à ≈ 110 k par requête réduit d'environ 30 % les lectures de cache du chef et des
  workers longs, moins le coût d'une relève (≈ 40-60 k de relecture).
- **Preuve.** Chef ≈ 181 k par requête, workers ≈ 164 k ; 256 sessions ont dépassé 250 k et 30 ont dépassé
  500 k (jusqu'à 967 k) ; la session refactor remplissait son contexte en deux ou trois PR, trois relèves en
  une soirée (08/12) ; les dix sessions les plus chères de `chef-board tokens` sont toutes au-delà de 200
  requêtes.
- **Aussi.** Gabriel tape `/clear` (31 fois) et `/context` (21 fois) : il surveille le contexte à la main.

### 4. Le tableau des modèles de `chef.md` — Garder, et l'appliquer — 🏠🏢

- **Déjà en place.** Depuis le 05/12 (19 h 47, commit 42f1095), `chef.md` choisit le modèle par type de
  travail : Sonnet pour construire un plan (une PR par tâche) et pour une petite tâche isolée (doc, config,
  nettoyage) ; Opus pour la conception, le plan et le diagnostic (règle diagnostic-opus). Il prévoit aussi de
  revenir à Opus si `chef-board tokens` montre qu'un build Sonnet coûte plus cher par carte, relectures
  comprises.
- **Écart.** La table n'est pas toujours suivie : les sessions refactor (neuf relèves les 08 et 09/12, la
  construction du plan docs/plans/2026-12-08-qualite-code.md) et x4pro-suite (quatre le 11/12) ont tourné en
  Opus. Ce sont les plus chères de `chef-board tokens` (8 à 12 $ chacune).
- **Gain.** ≈ moitié du coût par requête sur ces builds (0,028 $ en Sonnet contre 0,060 $ en Opus).
- **Preuve.** Depuis le 08/12 : 5 435 requêtes Opus contre 1 257 Sonnet ; les workers pèsent 51 % du coût ;
  les sous-agents sont déjà en Sonnet à 63 % (1 095 lancements Sonnet sur 1 750 avec modèle explicite), sans
  friction de qualité notée, hormis un diagnostic (règle du 08/12).

### 5. Une seule source de réveil pour le chef — Garder (fait le 06/12) — 🏠🏢

- **Déjà en place.** Depuis le 06/12 (16 h 29, commit 0f3c4f1), `chef-board wait board` remplace les
  attentes de réponses et le Monitor de pause : c'est la seule attente sans fin permise au chef, et elle rend
  aussi les blocages dus (08/12).
- **Preuve que ça tient.** Avant : trois `chef-board wait` en parallèle (06/12, chef-wait-board-doublons),
  Monitor qui réveillait toutes les 30 min (bureau, 06/12), course de réveil manquée (06/12), interblocage
  sur une PR Stash (bureau, 07/12), chef bloqué sur `gh pr checks --watch` (07/12). Après : aucun Monitor
  dans les sessions chef ouvertes depuis le 07/12, quelques `sleep` isolés (1 à 5 par session).

### 6. Les sessions constatent elles-mêmes — Garder (fait les 05 et 08/12) — 🏠🏢

- **Déjà en place.** (a) Depuis le 08/12 (12 h 42, commit ce9d4fb), `chef-board wait board` signale au chef
  une carte dont toutes les PR sont fermées ou fusionnées (`prs-closed`). (b) Depuis le 05/12, `worker.md`
  impose une branche dédiée et une PR en brouillon.
- **Preuve que ça tient.** Annonces « merged / mergée / mergé » de Gabriel : 16 du 02 au 08/12, 3 depuis.
  Demandes « commit et pousse / ouvre la PR » à la maison : 12 du 02 au 04/12, une seule depuis le 05/12
  (« pousse », 11/12, après un push refusé par le mode auto : c'est la recommandation 2). Les 74 annonces et
  176 demandes comptées sur 2,5 mois sont surtout antérieures au chef.

### 7. Relectures Opus bornées — Changer — 🏠🏢

- **Quoi.** Garder la règle relectures-modele (Sonnet pour les petites PR, Opus si sensible) et la règle
  review-fuzz ; ajouter au rôle relecteur un budget : lire le diff et ce qu'il touche, rendre un verdict,
  s'arrêter. Un fuzz ou une exploration large se demande au chef.
- **Gain.** Les relecteurs pèsent 20 % du coût maison (73 $ en trois jours).
- **Preuve.** Petites PR relues pour 0,10 à 0,30 $ ; review-265, review-257, review-246 entre 7,8 et
  9,8 $ chacune, ≈ 150 requêtes en Opus.

### 8. Faire maigrir `chef.md` — Changer — 🏠🏢

- **Quoi.** `chef.md` fait 48 Ko (≈ 12 k tokens), dont 21 Ko pour la section Board et 8 Ko pour les
  réveils. Sortir le mode d'emploi des commandes dans `chef-board help` ou un skill chargé à la demande ;
  garder dans le rôle les principes et les interdits.
- **Gain.** ≈ 12 k tokens relus à chaque tour du chef (≈ 24 000 tours depuis le 02/12) : de l'ordre de
  5 à 8 % du coût du chef. Surtout, des règles plus faciles à appliquer : plusieurs frictions viennent d'une
  consigne présente mais noyée (fusion sans `--repo`, ligne de session périmée, point qui renvoie à la
  session).
- **Preuve.** 77 commits sur `chef.md` en neuf jours ; frictions chef-merge-forme-R (05/12),
  chef-lignes-perimees (04/12), chef-point-conception-vide (06/12), refactor-wt-add (08/12).

### 9. Ménage des règles du board — Changer — 🏠🏢

- **Quoi.** Une règle est une consigne **permanente**. Les accords ponctuels (une PR, une release, une
  phase) deviennent des notes avec échéance, retirées à l'échéance. Revoir les règles liées à un chantier
  fini.
- **Gain.** Une liste plus courte relue à chaque relève ; moins de règles qui se contredisent.
- **Preuve.** Bureau : 7 règles ponctuelles (accords de fusion ou de release pour une PR, une relance
  retirée le jour même, une décision de chantier), du 07 au 10/12.
  Maison, à vérifier : phase2-autonomie et phase2-page-dabord (phase 2 de la vue web), xteink-sync-keep,
  readers-arbitrage.

### 10. Environnement des sessions `--bg` au bureau — Garder — 🏢

- **Quoi.** Garder le lancement de claude-chef-ui par fish (`claude-chef-ui-serve`, dotfiles #67, 08/12) :
  le chef, le démon Claude, les sessions `--bg` et leurs MCP reçoivent `GOPRIVATE`, `GONOSUMDB` et le reste de
  `host.fish` et `secrets.fish`.
- **Preuve.** Avant : friction bg-sessions-sans-env-fish, MCP stash et jira absents, une session
  d'implémentation relancée (08/12). Les quatre `/mcp` de décembre au bureau tombent tous le 08/12 entre
  11 h 19 et 11 h 20, juste avant le correctif (11 h 30) ; aucun depuis. Les 27 `/mcp` d'octobre et novembre
  avaient d'autres causes, non étudiées.
- **Suite.** La règle chef-verif-env-mcp (vérifier l'environnement à chaque relève) n'est plus qu'un filet :
  candidate au ménage de la recommandation 9.

### 11. `claude rm` sur les worktrees de `wt-add` — Changer — 🏠🏢

- **Quoi.** `claude rm` refuse chaque worktree propre créé par le hook `worktree.py` (« files that weren't
  checked against a repository ») : il faut `git worktree remove` avant. Faire supprimer le worktree par le
  hook `WorktreeRemove` (il est déjà branché) ou donner à `claude rm` ce qui lui manque ; signaler le cas
  amont sinon.
- **Gain.** Une commande à la main par suppression, et des refus quand la suppression part d'un worker.
- **Preuve.** 563 `claude rm` ; frictions maison 04/12 et 06/12 (rm-squash-reveil-gestes, worktree gardé),
  bureau 03/12 (« unpushed commits » déjà dans main, fm-2026-12-03-05) et 10/12
  (chef-claude-rm-worktree-hook).

### 12. Horodatage par chef-board — Garder (fait le 04/12) — 🏠🏢

- **Déjà en place.** Depuis le passage du board à la base chef-board (04/12, 18 h 23, commit 19c9dd2),
  chef-board horodate lui-même ses écritures ; `--at` ne sert plus qu'à dater une friction ou un « fait »
  (une date, pas une heure). La consigne « `date -u` avant chaque écriture », ajoutée le même jour à 15 h 11,
  a disparu de `chef.md` avec ce passage.
- **Preuve que ça tient.** Cinq frictions d'heures de Paris suffixées Z le 04/12 (fm-2026-12-04-07, -08,
  -09, -14, -16) ; aucune depuis.

### 13. « Jobs lourds sous systemd-run » conditionnel — Changer — 🏢

- **Quoi.** Le rôle worker impose `systemd-run --user --scope -p MemoryMax=4G` ; sur le serveur de travail,
  `systemd-run --user` échoue (« Failed to connect to bus »). Rendre la consigne conditionnelle à la machine,
  et préciser pour PlatformIO qu'il faut limiter les jobs (`-j 4`).
- **Preuve.** Une friction `systemd-run` au bureau (08/12) ; xteink-upstream-pio-oom (maison,
  11/12).

### 14. Essais DeepSeek / opencode — Retirer — 🏢

- **Quoi.** Une fois le bilan accepté, clore l'essai : retirer les deux règles deepseek-* et
  essai-sans-indice, et la configuration des sessions qui passent par la passerelle.
- **Gain.** Pas de nouveau coût ; plus de sessions où le mode auto est indisponible.
- **Preuve.** Gabriel, 08/12 : « plus lent, 2x plus de code, pas moins cher au global ? » ; 27 refus « Auto
  mode is unavailable » (06/12) ; opencode sans délai d'attente, 2 h 40 perdues (07/12) ; `git restore` qui
  efface du travail non commité (06-07/12) ; un essai au bureau : 157 M pondérés en deux sessions.

### 15. Plugins désactivés — Retirer — 🏠🏢

- **Quoi.** `ponytail` et `crit` sont à `false` dans `enabledPlugins` mais leurs marketplaces restent
  déclarées. Retirer les deux, sauf essai prévu.
- **Gain.** Lisibilité de `settings.json`, une source réseau de moins au démarrage.

### 16. Retrait de rtk — Garder — 🏠🏢

- **Preuve.** Le hook rtk réécrivait les commandes après la revue du mode auto : quatre frictions du 02 au
  04/12 (fusions refusées, commandes à renvoyer). Retiré (dotfiles #11), plus aucune friction depuis.

### 17. Ce qui sert, à garder — Garder — 🏠🏢

| Élément | Usage mesuré |
|---|---|
| Superpowers | brainstorming 97, subagent-driven-development 62, writing-plans 56, systematic-debugging 25 appels de skill |
| md2page | 45 appels |
| Skills sia-* (bureau) | sia-ci-watch 45, sia-release 32, sia-graylog 26 |
| Hook session-age | seul garde-fou sur la taille des sessions (voir 3) |
| Hook memory-guard | rien ne passe en mémoire sans accord |
| `CLAUDE_CODE_TMPDIR` hors tmpfs (desktops Arch) | `/tmp` en RAM |
| Sous-agents Sonnet pour l'implémentation | 1 095 lancements Sonnet sur 1 750 avec modèle explicite (63 %) |

### 18. « Un accord relayé ne compte pas » — Garder — 🏠🏢

- **Pourquoi.** C'est la règle qui coûte le plus de passages de Gabriel dans les sessions (frictions
  fm-2026-12-02-04, fm-2026-12-03-04, -09 ; trois au bureau), mais elle protège
  justement de ce que le classifieur refuse. Le levier est la recommandation 2 : moins d'actions qui
  demandent un accord, pas un accord plus facile à relayer.

### 19. Points autonomes et relectures Sonnet — Garder — 🏠🏢

- **Points.** Depuis la règle du 06/12 (un point doit se suffire), Gabriel répond depuis la page.
- **Relectures.** Petites PR à 0,10-0,30 $ par tour : la règle relectures-modele fait son effet.

## Récapitulatif par portée

| Portée | Recommandations |
|---|---|
| 🏠 Maison seulement | 1 (borner l'outillage du chef) |
| 🏢 Bureau seulement | 10 (environnement `--bg`, à garder), 13 (systemd-run conditionnel), 14 (DeepSeek / opencode) |
| 🏠🏢 Les deux | 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 15, 16, 17, 18, 19 |

## Ordre suggéré

1. **Sans toucher au code** : décider la recommandation 1 (borne de l'outillage) et faire appliquer la 4
   (le tableau des modèles existe, une consigne au chef suffit).
2. **Petites PR dotfiles** : 3 (un nombre), 13, 15.
3. **Le gros morceau** : 2 (scripts de délégation), qui demande une conception, puis 8 et 9 qui en
   découlent.
4. **Correctif** : 11, si la borne de la recommandation 1 le laisse entrer.
