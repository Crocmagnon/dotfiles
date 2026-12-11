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
| Où il l'accorde | depuis la page du chef seulement ; la CLI `chef-board` n'a pas de quoi les écrire | 11/12, point `setup-delegation-regles-gabriel` |
| Partage entre machines | une base pré-chargée depuis les dotfiles ; promouvoir une règle locale en PR plus tard (carte `chef-regles-partagees-pr`, à valider) | 11/12, dans la session |
| Essai sur liseuse | boutons « Réussi » / « Échec » sur les points d'essai, réservés à la page ; la commande exige un essai Réussi sur le SHA | 11/12, point `setup-delegation-essais` |
| Approche | **C** : sous-commandes de `chef-board`. Le projet ne doit pas dépendre des dotfiles de Gabriel pour être partagé | 11/12, point `setup-delegation-approche` |
| Suite | les recommandations 8 (faire maigrir `chef.md`) et 9 (ménage des règles) découlent de celle-ci | brief du chef |

## Buts, non-buts, anti-buts

**Buts.** Chaque geste délégué devient une sous-commande de `chef-board` (dépôt claude-chef-ui) qui vérifie
elle-même toutes les conditions qu'énonce la prose aujourd'hui, autorisée par une règle `permissions.allow`
exacte. Maison (GitHub) et, pour le passage en `ready`, bureau (Stash). Tout le mécanisme vit dans
claude-chef-ui et marche sans les dotfiles de Gabriel ; ses dotfiles n'apportent que ses données (fichier de
règles de base, permissions de son `settings.json`).

**Non-buts.**

- Les accords ponctuels (« fusionne #723 ») : dits dans la session du chef, le classifieur les juge comme
  aujourd'hui ; la reco 9 en fera des notes à échéance.
- La fusion sur Stash : aucune règle de fusion permanente n'existe au bureau aujourd'hui. Elle viendra quand
  Gabriel en créera une, avec sa propre conception (dont la course entre la lecture de `latestCommit` et
  `merge?version=`).
- Le déploiement en production (`nixos-deploy-main`, `mise run srv-1`) : il reste en prose, jugé par le
  classifieur ; la reco 9 le reprendra.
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
d'un fichier modifié à la main. Elles ne prétendent pas arrêter un agent qui voudrait tricher ; elles retirent
seulement les chemins par lesquels il pourrait s'accorder un droit **en suivant ses consignes**.

> [!WARNING]
> « Depuis la page seulement » est une **convention**, pas une barrière. Les agents tournent sous le même
> utilisateur Unix que le serveur : ils peuvent lire `session-signing.key` (0600, à eux aussi) et forger un
> cookie, ou écrire dans `board.db` avec `sqlite3`. De même, `CLAUDE_CODE_SESSION_ID`, qui identifie
> l'appelant, est une variable d'environnement que l'appelant peut changer, et `chef-board chef set
> --session-id` change l'id que le board tient pour celui du chef. Enfin, le `gh` des agents est celui de
> Gabriel : il peut supprimer le ruleset de `main` (`gh api -X DELETE`). La garde rend ces chemins délibérés
> (aucune consigne ne les emprunte, et le mode auto en juge chacun), elle ne les rend pas impossibles.

Ce qui réduit les accidents, sans prétendre à plus :

- les écritures de règles et les boutons d'essai exigent une authentification OIDC fraîche ; la basic locale
  ne suffit pas pour elles (aujourd'hui `freshAuth` l'accepte pour une requête locale ; elle demande le mot
  de passe de la page, que les agents n'ont pas, mais pas le 2FA) ;
- `chef set --session-id` n'accepte que l'id de l'appelant lui-même, et seulement si `claude agents` nomme
  cette session `chef` ; chaque changement de l'id du chef va au journal des délégations, visible sur la page
  (point `setup-delegation-chef-id`) ;
- `permissions.deny` de chaque utilisateur couvre `Read` et `Edit` de `~/.local/state/claude-chef-ui/**` (clé de
  signature, base, certificats) et du fichier de règles de base. La doc de Claude Code dit que ces règles
  visent aussi `cat`, `sed`, `tee` et les redirections dans une commande Bash qu'elle analyse, mais pas un
  sous-processus qui ouvre le fichier lui-même : ce n'est pas une barrière de sécurité ;
- les permissions (`~/.claude/settings.json`) restent appliquées par Gabriel lui-même.

### Fermer la faille : le chef ne change pas sa propre garde

Avec C, la commande qui vérifie une fusion est le binaire `chef-board` lui-même, et le chef fusionne et
redéploie claude-chef-ui (règles `web-view-merge`, `web-view-live-deploy`). Sans précaution, il pourrait
fusionner une PR qui affaiblit la garde (en retirant une vérification, ou en ajoutant une sous-commande qui écrit
une règle), la redéployer, puis s'en servir. Quatre verrous :

1. **Pas de push direct sur `main`** : un ruleset GitHub sur `main` de claude-chef-ui (pas de push direct, pas
   de force-push, pas de suppression, sans contournement, admin compris). Tout passe par une PR, donc par
   `chef-board pr merge` ou par Gabriel. Gabriel le pose lui-même (réglage du dépôt), **avant** que la moindre
   permission exacte n'arrive. Ce n'est pas une barrière de même nature que les autres : le `gh` des agents
   peut le supprimer (modèle de menace). `pr merge` et `redeploy` lisent donc le ruleset de claude-chef-ui à
   chaque appel et refusent tant qu'il n'est pas actif avec ces réglages.
2. **La garde est délimitée et se protège elle-même** : son code vit dans des chemins dédiés, dont la liste est
   **codée en dur** dans le binaire, jamais dans une règle de la page. `chef-board pr merge` refuse toute PR de
   claude-chef-ui qui touche l'un de ces chemins : elle revient à Gabriel. La liste étant elle-même dans un
   chemin gardé, la changer revient aussi à Gabriel. Un renommage compte par l'ancien **et** le nouveau chemin
   (`previous_filename` de l'API REST `pulls/<n>/files` ; `gh pr view --json files` ne donne que le nouveau).
   Son étendue est la question du point `setup-delegation-garde-chef-ui` (ci-dessous).
3. **La frontière est testée** : un test, dans la garde, échoue si un paquet de la garde importe un paquet
   interne hors de la liste, si un fichier hors de la liste nomme les identifiants de la délégation (tables
   `delegation_rules`, `delegation_verdicts`, `delegation_equivalences`, `delegation_journal`, colonnes
   `trial_result`, `trial_sha`, types `Rule`, `Verdict`, `TrialResult` du domaine ; pas le mot « trial », qui
   existe déjà), ou si un paquet ou un chemin de la liste n'existe plus. Il appelle aussi le vrai analyseur de
   la CLI et vérifie que chaque sous-commande de délégation aboutit au code gardé. Une PR qui contourne la
   frontière casse ce test et la CI, que `pr merge` exige. Ce qui décide comment la CI tourne (`.github/`,
   `mise.toml`, `.golangci.yml`) est gardé : sinon un `go test -skip Boundary` désarmerait le test.
4. **Pas de redéploiement d'une garde non fusionnée** : `chef-board redeploy` refuse un code non fusionné qui
   diffère de `main` sur un chemin gardé (voir la commande).

**Étendue de la garde.** Deux tailles, à trancher par Gabriel (point `setup-delegation-garde-chef-ui`). Les
chiffres comptent les 40 dernières PR fusionnées de claude-chef-ui (11/12) avec les chemins d'aujourd'hui :

| | Chemins gardés | PR qui seraient revenues à Gabriel |
|---|---|---|
| **Réduite** (reco) | le domaine `internal/domain/delegation` et ses adaptateurs ; dans la CLI, le seul fichier des sous-commandes de délégation ; dans `cmd/`, le seul fichier qui câble leurs adaptateurs ; sur la page, ses gestionnaires (écriture des règles, boutons d'essai) et son propre fichier JS ; l'authentification de la page (`auth.go`, `freshauth.go`, `oidc.go`, `gate.go`, `session.go`) ; le schéma de la base (`sqlitestore/schema.go`) ; `go.mod`, `go.sum` ; `.github/`, `mise.toml`, `.golangci.yml` | 4 sur 40 (lint, dépendances, auth) |
| Complète | la réduite, plus tout `cmd/`, toute l'analyse de la CLI (`internal/adapters/cli/parse.go`) et toute la page (`page/`) | 18 à 19 sur 40 (18 recomptées ici, 19 au compte de la relecture) |

Avec la réduite, l'interface des délégations vit dans un fichier JS à part (`page/delegations.js`) : un défaut
de `app.js` ne peut pas inverser « Réussi » et « Échec ». Un `app.js` qui posterait lui-même un faux résultat,
la session OIDC du navigateur étant la même, reste possible : c'est de la triche, hors du modèle de menace.

Limite, quelle que soit la taille : la frontière repose sur des chemins et un test ; un changement hors de la
garde qui en modifie le comportement sans enfreindre le test reste possible (avec la réduite : un câblage de
`cmd/` qui passerait un autre adaptateur de forge). Une liste blanche (le chef ne fusionne que des PR dont tous
les chemins sont permis) ne ferait guère mieux : presque toute PR de code touche le domaine ou un adaptateur, et
reviendrait à Gabriel. Le même point lui propose aussi de fusionner lui-même toutes les PR de code de
claude-chef-ui.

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
| fusion d'une PR nixos-config par une session lancée dans ce dépôt, après build à blanc de srv-1 | `chef-board pr merge` (règle `by = session`) | session dans nixos-config |
| tag de version | `chef-board tag <dépôt> vX.Y.Z <sha>` | chef |
| rebase + `--force-with-lease` + `ready` (bureau en prose ; maison dans `worker.md`) | `chef-board pr ready` | worker |
| passage en `ready` d'une PR d'une session du board, sans push | `chef-board pr mark-ready <url>` | chef |
| retour en `wip` / brouillon | `chef-board pr unready <url>` | worker ou chef |
| `chezmoi apply <cible>` d'une PR dotfiles fusionnée (maison) | `chef-board apply <cible> --pr <url>` | chef ou session |
| redéploiement local de claude-chef-ui (maison) | `chef-board redeploy` | chef ou session |
| `claude stop` / `claude rm` des sessions du board | `chef-board session end <nom>` | chef |
| (nouveau) verdict du relecteur | `chef-board pr verdict <url> <sha> pass\|changes\|fail` | relecteur |

Au bureau, seules `pr ready`, `pr mark-ready`, `pr unready`, `pr verdict` et `session end` servent : la prose
du bureau ne délègue ni `chezmoi apply`, ni le redéploiement, ni les fusions.

## Les pièces

Toutes dans claude-chef-ui, selon la disposition Go habituelle : le domaine `internal/domain/delegation`
déclare ses ports (board, forge, git, chezmoi, claude, redémarrage du serveur) et reçoit les adaptateurs.

### 1. Règles de délégation

Une nouvelle sorte de règle, structurée, distincte des règles en prose actuelles :

| Champ | Exemple |
|---|---|
| `id` | `hub-merge` |
| `repo` | `github.com/Crocmagnon/reader-hub`, ou `stash:<projet>/<dépôt>` au bureau |
| `action` | `merge`, `tag`, `apply`, `deploy`, `ready`, `session-end` |
| `by` | `chef`, ou `session` : une session dont le dossier de travail est un clone de ce dépôt, le chef excepté (sinon il gagnerait la règle par un `cd`) |
| conditions | voir ci-dessous |
| `source` | `page` ou `base` |
| `given` | date et circonstance |

Conditions, et leur valeur quand la règle ne dit rien :

| Condition | Sens | Absente |
|---|---|---|
| `ci` | **au moins un** check sur le SHA, et tous réussis : un SHA sans aucun check est refusé, jamais une passe à vide | **exigée** ; seule une exemption explicite (`ci = false`) l'enlève, et la page n'accepte `ci = false` qu'avec un `check`, `docsOnly` ou `onlyChange` |
| `docsOnly` + `docsPaths` | la règle ne vaut que pour une PR dont tous les chemins sont dans `docsPaths` (par défaut `docs/**` seulement : ni `CLAUDE.md`, ni `AGENTS.md`, ni `README.md`, qui guident les agents) ; elle ne lève pas `ci`, elle permet seulement `ci = false` | non |
| `trial` + `trialPaths` | une PR qui touche `trialPaths` exige un essai `Réussi` sur son SHA | non |
| `onlyPaths` / `exceptPaths` | chemins permis / interdits | tous permis |
| `onlyChange` | vérificateur nommé, codé dans le binaire, ex. `chezmoidata-version claudeChefUi.version`, `flake-input reader-hub` | non |
| `authors` | auteurs de PR permis : `self` (la branche de la PR est celle du clone de l'appelant), ou un compte (`app/github-actions`, `app/renovate`) | tous |
| `check` | vérification nommée, codée dans le binaire avec ses arguments validés, lancée dans un dossier extrait de `<sha>` : `nix-dry-build <hôte>` pour commencer ; jamais une ligne de shell libre, qu'une règle forgée changerait en exécution arbitraire sans classifieur | aucune |
| `admin` | fusion `--admin` (ne pas attendre un check requis) | non ; la page ne l'accepte qu'avec `ci = false` et un `check` |
| `targets` | (`apply` seulement) cibles chezmoi permises, en motifs (`~/.claude/agents/**`, `~/.claude/rules/**`…) | **exigée** pour `apply` : une liste blanche, pas de défaut |

- Une règle ne fait que **resserrer** les conditions codées en dur (ci-dessous) ; les seules exemptions sont
  `ci = false` et `admin`, chacune liée à un contrôle de remplacement.
- `ci = false` avec `onlyChange` sert aux dépôts sans CI : les dotfiles n'en ont pas, et la règle
  `dotfiles-bump-chef` (montée de claude-chef-ui) n'est exprimable qu'ainsi (point
  `setup-delegation-dotfiles-sans-ci`).
- Une seule règle par (dépôt, action, `by`), toutes sources confondues : la page refuse d'en créer une qui
  existe déjà, y compris dans la base partagée ; au chargement, une entrée de la base dont le triplet existe sur
  la page est ignorée et montrée comme masquée. La base passe par les **mêmes validations** que la page (une
  entrée invalide est rejetée, journalisée et montrée comme telle, les autres se chargent).
- Création, modification, suppression : **depuis la page seulement**, sous authentification OIDC fraîche. La CLI
  les lit (`chef-board list delegations --json`) et n'a aucune sous-commande pour les écrire.
- Base partagée : un fichier de même schéma, chargé au démarrage, affiché sur la page en lecture seule,
  `source = base`. Son chemin est une option du serveur ; le projet marche sans. Celui de Gabriel vient de ses
  dotfiles (`~/.config/claude-chef-ui/delegations.toml`) et ne contient rien du bureau en clair (dépôts du
  bureau : seulement sur le board du bureau, ou dans un fichier `encrypted_`).
- Retrait immédiat : supprimer la règle sur la page.
- Règle exigée par sous-commande : `pr merge` (`merge`), `tag` (`tag`), `apply` (`apply`), `redeploy`
  (`deploy`), `pr ready` et `pr mark-ready` (`ready`, par dépôt), `session end` (`session-end`, dépôt `*`).
  `pr unready` et `pr verdict` n'en demandent pas : le premier ne fait que retirer un droit, le second n'en
  exerce aucun.

### 2. Essais

- Un point `trial` porte une ou plusieurs paires (PR, SHA essayé) : `point open --kind trial --pr <url> --sha
  <sha>`, la paire répétée pour un essai groupé (plusieurs PR sur un même flash). Le résultat vaut pour chaque
  paire.
- La page lui ajoute deux boutons, « Réussi » et « Échec », qui ferment le point avec un résultat structuré
  (`trialResult`, `trialAt`) ; seule la page peut les poser, sous authentification OIDC fraîche. Une réponse en
  texte reste possible ; la session qui reçoit « ça marche » dans sa session demande à Gabriel ce clic.

### 3. Verdicts et SHA équivalents

`chef-board pr verdict <url> <sha> pass|changes|fail --as <relecteur>` : le relecteur l'appelle à la fin de son
rapport. Le verdict va dans le board (dépôt, n, SHA, verdict, nom et id de session, heure) et s'affiche sur la
carte. `pr merge`, `pr ready` et `pr mark-ready` ne croient que le **plus récent** des verdicts posés sur le SHA
exact ou sur un SHA équivalent : un `changes` ou un `fail` venu après un `pass`, sur l'un ou l'autre, l'annule.

Un verdict est refusé quand l'appelant porte la PR (sa ligne du board a cette PR, ou son dossier de travail est
sur la branche de la PR) : un auteur ne relit pas sa propre PR. Un relecteur sous-agent du chef passe, la PR
n'étant pas sur la ligne du chef.

**Équivalence après rebase.** Quand `pr ready` rebase une tête, il compare la nouvelle tête au SHA qui porte le
verdict `pass` le plus récent (pas à la tête d'avant le rebase, pour ne pas enchaîner les équivalences).
« Ancienne base » est la base de ce SHA (`git merge-base <SHA du verdict> origin/<cible>`). La nouvelle tête lui
est équivalente si et seulement si :

- la nouvelle base ne change aucun des fichiers touchés par la PR (`git diff <ancienne base> <nouvelle base> --
  <fichiers de la PR>` vide) ;
- et le diff de la PR est identique octet pour octet avant et après (`git diff <ancienne base> <SHA du verdict>`
  contre `git diff <nouvelle base> <nouvelle tête>`).

`git patch-id --stable` ne suffit pas : il ignore les espaces, et un changement d'indentation (Python, YAML)
garderait le verdict. Un verdict `pass` et un essai `Réussi` valent pour tout SHA équivalent. Sans équivalence
(conflit résolu, fichier de la PR changé sur la cible), il faut une nouvelle relecture (`git range-diff` l'aide)
et, si la règle l'exige, un nouvel essai.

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
- **Appelant** : `CLAUDE_CODE_SESSION_ID` (falsifiable, voir le modèle de menace) ; « chef » = l'id
  `chefSessionId` du board ; « session » = le dossier de travail de la commande est un clone du dépôt de la règle
  (son `origin`), sans exiger une ligne au board, comme la prose de nixos-config aujourd'hui ; le chef n'est
  jamais « session ».
- **Base** : les sous-commandes de délégation lisent la base du serveur, celle qu'il ouvre par défaut
  (`$XDG_STATE_HOME/claude-chef-ui/board.db`, `~/.local/state/…` sans `XDG_STATE_HOME`), et refusent `-db` /
  `CHEF_BOARD_DB` quand ils désignent un autre fichier (une base de test ne doit pas porter de règles) ; les
  tests passent par le domaine.

#### `chef-board pr merge <url> <sha>`

Conditions codées en dur, qu'aucune règle n'enlève :

1. une règle `merge` existe pour ce dépôt et cet appelant (`by`) ;
2. pour claude-chef-ui : le ruleset de `main` est actif avec ses réglages (verrou 1), et la PR ne touche aucun
   chemin de la garde, ancien ou nouveau nom d'un fichier renommé ; sinon refus, la PR revient à Gabriel ;
3. la PR est ouverte, n'est pas un brouillon, vise la branche par défaut, et sa tête est `<sha>` ;
4. un verdict `pass` du relecteur sur `<sha>` ou un SHA équivalent.

Puis les conditions de la règle (tableau ci-dessus), sur les fichiers touchés par la PR :

- `ci` : un check en cours → code 3 ; un check en échec, ou aucun check → refus ;
- `trial` : un point d'essai `Réussi` pour cette PR, sur `<sha>` ou un SHA équivalent ;
- `onlyPaths` / `exceptPaths` : le message dit quel chemin déborde (règle `merge-hors-regle-explique`) ;
- `onlyChange` : `chezmoidata-version claudeChefUi.version` (une seule ligne changée, et le tag visé existe) ;
  `flake-input reader-hub` (dans `flake.lock`, seul le nœud `reader-hub` change ; commentaires permis dans
  `hosts/srv-1/services/reader-hub.nix`) ;
- `authors` : nixos-config garde sa restriction d'aujourd'hui (la PR de la session, la PR `flake.lock: update`
  du workflow, une PR de Renovate) ;
- `check` : la vérification nommée de la règle (nixos-config : `nix-dry-build srv-1`, qui lance `nix build
  .#nixosConfigurations.srv-1.config.system.build.toplevel --dry-run`, le nom d'hôte validé comme identifiant),
  dans un dossier temporaire extrait de `<sha>` (`git archive`), puis supprimé.

Fusion : `gh pr merge <n> --repo <dépôt> --squash --match-head-commit <sha> [--admin]`, jamais `--auto`.

#### `chef-board tag <dépôt> vX.Y.Z <sha>`

Règle `tag` ; `<sha>` est sur la branche par défaut du dépôt sur GitHub ; si `CHANGELOG.md` existe à `<sha>`, il
a une entrée `X.Y.Z` ; le tag n'existe pas sur GitHub. Le tag annoté `vX.Y.Z` (message `vX.Y.Z`) est créé par
l'API GitHub (objet tag puis `refs/tags/vX.Y.Z`), sans clone local, rien d'autre.

#### `chef-board pr ready`

Appelant : la session dont la ligne du board porte la PR. Dans son worktree, sur la branche de sa PR :

1. une règle `ready` existe pour ce dépôt ; la branche n'est pas la branche par défaut ; elle est la tête d'une
   PR ouverte ; cette PR est sur la ligne du board de l'appelant, et sur aucune autre ligne ; le dossier de
   travail de la commande est le worktree de cette ligne (`--pr` d'une ligne se change par `session set` : seul
   le worktree qui porte la branche la rebase et la pousse) ;
2. un verdict `pass` sur la tête actuelle ou un SHA équivalent ;
3. `git fetch`, rebase sur `origin/<base de la PR>` (la branche parente pour une PR empilée) ; conflit →
   `git rebase --abort` et refus ;
4. équivalence de la nouvelle tête (ci-dessus) ; sans équivalence, la branche est poussée mais la PR reste en
   brouillon, et la commande dit qu'il faut une relecture du nouveau SHA ;
5. `git push --force-with-lease=<branche>:<ancienne tête> origin <branche>`, cette branche seulement ;
6. GitHub : `gh pr ready` ; Stash : titre `wip` → `ready` et `draft=false`.

#### `chef-board pr mark-ready <url>` et `pr unready <url>`

`mark-ready` (chef, règle `ready` du dépôt) : le seul point 6, jamais de push, pour la PR d'une ligne du board, avec un verdict `pass`
sur sa tête actuelle ou un SHA équivalent. `unready` (la session de la PR ou le chef) : l'inverse du point 6,
sans condition de verdict.

#### `chef-board apply <cible> --pr <url>`

Règle `apply` pour le dépôt source de chezmoi ; la PR est fusionnée ; le fichier source de la cible fait partie
des fichiers de la PR ; la cible est dans les `targets` de la règle (liste blanche). Le dépôt source est sur sa
branche par défaut et propre ; après `git fetch`, la commande l'avance elle-même par `git merge --ff-only
origin/<branche par défaut>`, et refuse s'il a des commits locaux (pas d'avance rapide possible). Par-dessus la
liste blanche, des cibles sont exclues en dur, qu'aucune règle n'ouvre : ce qui décide des permissions
(`~/.claude/settings.json`, `~/.claude/settings.local.json`, `~/.claude/hooks/`), le fichier de règles de base,
ce qui s'exécute de lui-même (un script `run_*`, les unités `~/.config/systemd/`, dont celle de claude-chef-ui,
les fichiers de démarrage du shell, `~/.config/fish/` compris), les compétences (`~/.claude/skills/`) et tout
dossier ; la cible est gérée par chezmoi ; `chezmoi status <cible>` ne montre aucune
modification locale depuis le dernier apply (première colonne vide) : sinon refus, c'est peut-être une retouche à
la main de Gabriel. Affiche `chezmoi diff <cible>`, puis `chezmoi apply <cible>`. Ne dépend que de chezmoi, pas
des dotfiles de Gabriel.

Changement voulu par rapport à la prose : Gabriel n'a plus à écrire dans la session qu'il accepte
l'application ; la PR fusionnée (par lui, les dotfiles étant à lui, sauf la montée de version) et le lien entre
la cible et la PR en tiennent lieu. Les rôles, agents et `CLAUDE.md` restent applicables par cette commande :
leur contenu a été fusionné par Gabriel.

#### `chef-board redeploy`

Règle `deploy` pour claude-chef-ui ; le ruleset de `main` est actif (verrou 1). Dans un clone de claude-chef-ui
dont l'`origin` est le dépôt du module du binaire qui tourne (lu dans ses informations de build), après
`git fetch`, l'arbre est propre, et :

- soit `HEAD` est égal à `origin/main` (code fusionné) ;
- soit la règle permet le code non fusionné (`web-view-live-deploy`), `HEAD` est égal à sa branche poussée, et
  `git diff origin/main...HEAD` ne touche aucun chemin de la garde.

Le build part d'un dossier temporaire extrait de `HEAD` (`git archive`), avec `GOWORK=off` : ni `go.work` ni
fichiers ignorés du clone n'entrent dans le binaire. `go install ./cmd/claude-chef-ui ./cmd/chef-board` dans le
dossier du binaire qui tourne, `chef-board list chef` (migration), le redémarrage du serveur, les dernières
lignes de son journal et la version qui tourne. Le redémarrage n'est pas une commande libre : c'est
`systemctl --user restart <unité>`, l'unité étant une option du serveur (`claude-chef-ui.service` par défaut),
validée comme nom d'unité ; une règle ne peut pas la changer.

#### `chef-board session end <nom>`

Appelant : le chef ; règle `session-end`. La session est sur le board (ou c'est le chef lui-même, à sa relève) ; `claude stop <id>`,
puis `claude rm <id>` sans `--discard-unpushed` ni `--force-remove-worktree`. Le cas d'une PR fusionnée en
squash (commits vus comme non poussés) suit la reco 11.

### 5. Permissions

Dans le `settings.json` de chaque utilisateur, `permissions.allow` reçoit une règle par sous-commande
(`Bash(chef-board pr merge *)`, …), jamais `Bash(chef-board *)`, et `permissions.deny` les règles `Read` / `Edit`
du modèle de menace ; le README de claude-chef-ui les donne. Chez Gabriel : `dot_claude/settings.json.tmpl`, où
`autoMode.allow` perd les paragraphes remplacés ; Gabriel applique lui-même `~/.claude/settings.json`.

Ce que dit la doc de Claude Code (permissions, modes, configuration du mode auto ; lue le 11/12, pas encore
essayée) :

- une action qui correspond à une règle `allow` est résolue sans le classifieur ; en mode auto, seules les règles
  larges qui donnent l'exécution de code arbitraire sont retirées (`Bash(*)`, interpréteurs avec joker,
  `Bash(timeout *)`, règles qui commencent par un joker, chemins avec joker comme `Bash($HOME/bin/*)`) ;
  « les règles étroites restent ». Une règle sur `chef-board pr merge` appelé par son nom semble étroite, ce que
  la doc ne dit pas mot pour mot : d'où un essai en tout premier, à la phase 1 ;
- `autoMode.classifyAllShell: true` suspendrait toutes les règles `allow` Bash : il n'est pas posé chez Gabriel ;
- une commande composée (`&&`, `||`, `;`, `|`, retour à la ligne) n'est couverte que si **chaque** sous-commande
  l'est : `chef-board pr merge … && autre` envoie `autre` au classifieur ;
- la règle porte sur le nom de la commande, pas sur le binaire : un autre `chef-board` placé avant dans le `PATH`
  passerait. C'est de la triche, hors du modèle de menace.

### 6. Tests

Dans claude-chef-ui, `go test` : chaque condition codée en dur et chaque condition de règle a un test qui la fait
échouer, avec de faux `gh`, `git`, `claude`, `chezmoi` et un faux serveur Stash ; l'équivalence de SHA a un test
d'indentation changée ; le test de frontière de la garde. Puis un essai réel par sous-commande (maison : une PR
jetable d'un dépôt de test ; bureau : une PR Stash de test pour `pr ready`).

## Phases

Chacune (sauf 0 et 1) donne une PR relisible seule. Les PR de claude-chef-ui qui créent la garde la touchent
toutes : Gabriel les fusionne, dès la première.

0. **Gabriel, avant tout** : le ruleset de `main` de claude-chef-ui (verrou 1). `pr merge` et `redeploy`
   refusent sans lui, et aucune permission exacte n'arrive avant.
1. **Essai des permissions** (sans PR de code) : une commande factice autorisée par une règle étroite, en mode
   auto, sur les deux points de la doc (règle étroite gardée, commande composée). Le résultat va dans le plan ;
   s'il contredit la doc, la conception revient à Gabriel avant la suite.
2. **claude-chef-ui** : règles de délégation (page sous OIDC frais, lecture CLI, fichier de base, journal),
   liste des chemins gardés et test de frontière, restriction de `chef set --session-id`.
3. **claude-chef-ui** : points d'essai à paires (PR, SHA) et leurs boutons, verdicts et équivalences.
4. **claude-chef-ui** : `pr merge`, `pr ready`, `pr mark-ready`, `pr unready` pour GitHub, tests. Version, puis
   montée dans les dotfiles.
5. **claude-chef-ui** : `tag`, `apply`, `redeploy`, `session end`.
6. **claude-chef-ui, bureau** : Stash pour `pr ready`, `pr mark-ready`, `pr unready`, essayé au bureau.
7. **dotfiles, une seule PR** : les rôles (`chef.md`, `worker.md`, `reviewer.md`) appellent les sous-commandes,
   les permissions exactes et les `deny` arrivent, la prose remplacée part, le fichier de base de Gabriel
   arrive. Rôles et permissions changent ensemble : sinon, entre les deux, les rôles décriraient des gestes que
   plus rien n'autorise. Gabriel fusionne, applique `settings.json` et recrée ses règles sur la page (le chef
   lui en prépare la liste). C'est l'entrée des recos 8 et 9.

Le plan d'implémentation ira dans `claude-chef-ui/docs/plans/`, où ce document le rejoindra.

## Ce qui en découle pour les recos 8 et 9

- **Reco 8** : `chef.md` perd les formes exactes de commande (`--repo`, `--match-head-commit`, une commande par
  appel), les explications sur les refus du mode auto et les conditions de fusion recopiées : une ligne par
  sous-commande suffit, elle dit pourquoi elle refuse.
- **Reco 9** : les règles de fusion en prose (`hub-merge`, `kobo-merge`, `xteink-merge`, `web-view-merge`,
  `docs-merge`, `dotfiles-bump-chef`, `nixos-merge`, `nixos-reader-hub-bump`, `version-tags`, `handoffs`)
  deviennent des règles de délégation sur la page et disparaissent de la liste en prose ; `nixos-deploy-main`
  reste à reprendre. Incohérence à trancher à ce moment-là : `xteink-merge` (essai par Gabriel sur la X4 Pro)
  contre la prose (essais simulateur vérifiés par le chef).

## Laissé au constructeur

Noms exacts des sous-commandes et des champs, format du fichier de base, détail du faux Stash, découpage des
paquets de la garde, liste des vérifications nommées (`check`, `onlyChange`). Choix faits sans Gabriel, à
relire : verdicts, équivalences et journal dans le board ; docs seules = `docs/**` par défaut, réglable par
règle ; « session » reconnue par son dossier de travail plutôt que par une ligne du board, le chef excepté ;
`apply` sans accord écrit de Gabriel dans la session, sur une liste blanche de cibles ; une règle de la page
masque celle de la base pour le même triplet ; pas de verdict par la session qui porte la PR.

## Questions ouvertes

- Étendue de la garde de claude-chef-ui, ou fusion de toutes ses PR de code par Gabriel (point
  `setup-delegation-garde-chef-ui`).
- Qui peut changer l'id du chef (point `setup-delegation-chef-id`).
- Montée de claude-chef-ui dans les dotfiles, sans CI (point `setup-delegation-dotfiles-sans-ci`).

## Handoff

Session setup-delegation (id 7a251e93, reprise de 3f4ac397, elle-même de 04557745), 11/12 au soir, passée au
seuil de contexte. **La conception ci-dessus (approche C, sous-commandes qui exécutent) est abandonnée** ; elle
reste comme matériau.

### Le revirement de Gabriel (11/12, réponse au point `setup-delegation-garde-chef-ui`)

Ses mots : « il existe des règles ou il va très bientôt exister des règles de fusion permanentes au bureau. c'est
un but. on ne se prend pas la tête à vouloir "fermer la faille". comme tu dis un agent qui veut tricher trouvera
toujours le moyen de le faire. c'est bien que le code reste scopé mais on n'empêche pas le chef d'y toucher. ok
pour le ruleset, à m'aider. je ne suis pas certain que ce design soit le bon. on va réimplémenter soit une partie
du stash-mcp au bureau, soit des calls à une cli externe, ... en plus on a pas mal de features à couvrir, on
mélange version control et chezmoi, ... c'est pas très extensible/scalable tout ça. si demain quelqu'un veut s'en
servir avec gitea et gnu stow il ne peut pas c'est dommage. est-ce qu'on pourrait réfléchir différemment
peut-être ? et ne pas faire faire les commandes au binaire mais le laisser guider l'auto mode et l'agent en
rendant un avis ou quelque chose ? »

Ce qui en découle :

- chef-board **n'exécute plus** les gestes : il rend un avis. Extensible à d'autres forges (Gitea, Stash) et
  d'autres gestionnaires de dotfiles (GNU stow) ; ne pas réimplémenter le MCP Stash ni des CLI.
- La section « Fermer la faille » tombe : le code de la délégation reste à part (scopé), le chef peut y toucher.
- Fusions permanentes au bureau : **dans le but** (elles étaient en non-but).
- Ruleset sur `main` de claude-chef-ui : oui, Gabriel le pose, la session l'aide (lui donner les réglages).
- Restent valables : règles créées depuis la page seulement ; essais Réussi/Échec sur la page, exigés sur le
  SHA ; verdict du relecteur sur un SHA ; équivalence de SHA après rebase (octet pour octet) ; « une permission
  exacte qui oublie une condition est pire qu'aujourd'hui » (anti-but) ; les chiffres de « Pourquoi ».

### Ce que la doc de Claude Code permet pour un avis (lu par un sous-agent le 11/12, pas essayé)

- Hook `PreToolUse` posé dans un fichier de réglages : `allow` fait passer l'appel sans le classifieur
  (https://code.claude.com/docs/en/permissions.md, « Hook approvals in auto mode » : un `allow` venant d'une
  skill, d'une commande ou d'un sous-agent est ignoré en mode auto ; d'un réglage, « a call that it allows can
  skip the classifier ») ; les règles `deny`/`ask` restent évaluées ; `rm` sur un chemin critique jamais.
  `deny` + `permissionDecisionReason` : la raison est montrée à Claude. `ask` en mode auto : part au prompt de
  l'utilisateur, le classifieur ne décide pas (https://code.claude.com/docs/en/hooks.md). Ne rien renvoyer :
  le classifieur juge.
- Hook `PostToolUse` : champ `classifierContext`, que le classifieur lit comme contexte fourni par l'application
  pour les appels suivants, Claude Code 2.1.236+ (https://code.claude.com/docs/en/permission-modes.md,
  section « Hooks »). Seul canal documenté vers le classifieur.
- Le classifieur voit les messages de l'utilisateur, `CLAUDE.md` et les appels d'outils ; les sorties d'outils
  ne sont pas listées : ne pas compter dessus.
- Un mod (événement `tool.check`) peut aussi approuver un appel après les hooks.
- Un hook voit aussi les appels d'outils MCP (ex. MCP Stash), dont l'entrée arrive structurée : pas d'analyse
  de shell pour eux.

### Où en est la conversation

- Point ouvert : `setup-delegation-avis` (décision) : H, un hook `PreToolUse` qui demande l'avis à chef-board
  et répond allow / deny avec raison / rien (reco : gestes du premier coup ; reconnaisseurs par outil, une forme
  non reconnue retombe sur le classifieur) ; ou C, `chef-board avis …` lancé par l'agent, joint au classifieur
  par `classifierContext`, le classifieur gardant le dernier mot. Dans les deux, chef-board ne vérifie que ce
  qu'il sait (règle, verdict, essai).
- Points fermés : `setup-delegation-autorite`, `-regles-gabriel` (A), `-essais` (A), `-approche` (C, caduque
  maintenant), `-garde-chef-ui` (le revirement ci-dessus), `-chef-id` et `-dotfiles-sans-ci` (caducs).
- Suite : à sa réponse, fermer le point, puis continuer la conversation de conception
  (`superpowers:brainstorming`) par points autonomes ; questions probables : qui fournit les faits de forge
  (CI, tête de PR) à l'avis, comment un module d'outil se déclare (extensibilité gitea / stow), ce que devient
  `pr ready` (rebase + push). Puis réécrire ce document (nouvelle conception, l'ancienne résumée en
  « Approches »), relecture par le chef, accord de Gabriel dans la session, `superpowers:writing-plans`.

### Repères

- Branche `delegations-design`, worktree `~/.local/share/chezmoi/.claude/worktrees/setup-delegation`, PR
  brouillon Crocmagnon/dotfiles#87, en retard sur `main` (sans rapport ; rebase au passage en `ready`).
  `docs/` est ignoré par git : `git add -f` pour ce fichier.
- Page : https://claude.ai/artifact/JvuxZGYWN5krRnvXqZtTpg (titre `dotfiles: docs/plans/2026-12-11-delegations-scripts-design.md`,
  rendue depuis 5e0d60b avec `--depuis 15013f8`, aides « En bref », « Fermer la faille… », « Les pièces »,
  réécrites à chaque fois). La republier au même lien une fois le document réécrit.
- Carte `dotfiles-delegation-scripts` (en `design`, y reste). Idée annexe : carte `chef-regles-partagees-pr`.
- Relectures : deux sur l'approche A puis C (rapport de la seconde : `/tmp/chef/review-dotfiles-87-c.md`) ; la
  revérification de 6648768 a été arrêtée par le chef, la conception changeant.
- Comptage sur les 40 dernières PR fusionnées de claude-chef-ui (garde réduite 4, complète 18) : caduc avec
  le revirement.
- Ne pas refaire : la lecture de l'étude, des règles et frictions du board, du code de claude-chef-ui (auth :
  `internal/adapters/httpui/{auth,freshauth,oidc,gate,session}.go` ; base :
  `$XDG_STATE_HOME/claude-chef-ui/board.db` ; forge GitHub seule) ; la lecture de la doc des hooks ci-dessus ;
  les questions déjà tranchées.
