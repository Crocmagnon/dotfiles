# Skill `retro` : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** une skill `retro` dans dotfiles, avec un script `mesure.py` qui compte et condense une
semaine de sessions `atuin threads`, et l'accès Readeck qu'elle lit.

**Architecture :** `mesure.py` (Python, `uv run --script`, bibliothèque standard seule) est fait de
fonctions pures (classement, pondération, relevés) plus un chargeur qui appelle `atuin` ; il écrit un
condensé Markdown. `SKILL.md` décrit le déroulé, les sources et l'API Readeck. Le jeton Readeck est un
secret git-crypt rendu dans `~/.config/readeck/config`.

**Tech Stack :** Python ≥ 3.12 (stdlib), uv, pytest (tests seulement, par `uv run --with pytest`),
atuin 18.24.4, chezmoi, git-crypt.

**Spec :** `docs/plans/2026-12-12-retro-design.md` (approuvée par Gabriel le 12/12/2026). Lire les deux.

## État

- 13/12 : skill construite et fusionnée (dotfiles#105). Première rétro à faire par Gabriel, au bureau.

## Global Constraints

- Branche `retro` depuis `origin/main` à jour, dans un worktree créé par `git wt-add` (dépôt
  git-crypt : jamais `git worktree add`). Une PR GitHub, `Crocmagnon/dotfiles`, base `main`.
- Commentaires des fichiers en français ; messages de commit en anglais, une ligne.
- `mesure.py` : lecture seule, aucune dépendance hors bibliothèque standard, n'affiche aucun secret.
- Poids figés : entrée 1, sortie 5, cache écrit 1,25, cache lu 0,1, raisonnement 0.
- Seuil de contexte figé dans le script : 200 000.
- Totaux de tokens : `tokens` de l'en-tête du fil (`list`), jamais la somme des messages. Les fils
  sous-agents ont leurs propres tokens, distincts de ceux du parent (vérifié le 12/12 : les enfants
  dépassent parfois le parent) : on somme tous les fils.
- `harness == "claude-code"` seulement.
- Préfixes de `cwd`, toujours comparés avec le `/` final (un `cwd` égal au préfixe sans `/` compte
  aussi) :
  - outillage : `/home/gaugendre/.local/share/chezmoi/`, `/home/gaugendr/.local/share/chezmoi/`,
    `/home/gaugendr/Projects/codeberg/Crocmagnon/dotfiles/`,
    `/home/gaugendre/Projects/codeberg.org/Crocmagnon/arch-config/`,
    `/home/gaugendre/Projects/github.com/Crocmagnon/arch-config/` ;
  - chef : `/home/gaugendre/Projects/github.com/Crocmagnon/chef-board/`,
    `/home/gaugendre/Projects/github.com/Crocmagnon/claude-chef-ui/`,
    `/home/gaugendr/Projects/local/gaugendr/chef/` ;
  - travail : tout le reste.
  - monde : `/home/gaugendr/` → bureau, `/home/gaugendre/` → maison, sinon autre.
- Refus du mode auto : résultat d'outil `is_error: true` (booléen JSON) dont le texte commence par
  `Permission for this action was denied by the Claude Code auto mode classifier.` (relevé le 12/12).
  La raison est le contenu des premiers crochets après `Reason: ` ; sans crochets (refus du
  classifieur côté serveur, 1 cas sur 12), la raison vaut `serveur`.
- Relais : fil principal dont `preview` vaut `/clear` et dont un message utilisateur suivant est
  « let's resume » ou « on reprend » (casse ignorée, espaces rognés).
- Messages lus pour **toute la fenêtre** (7 semaines), pour que seuil, relais, refus et appels
  superpowers aient leur tendance (spec, « Chiffres par semaine ») : environ 50 ms par fil, 2 à 3 min
  par rétro au volume du 12/12, accepté.
- Fichiers chezmoi : `dot_claude/skills/retro/` déployé partout (`!.claude/skills/retro` hors de
  tout bloc conditionnel de `.chezmoiignore`) ; tests et fixtures sous `.tests/retro/` (dot-dir,
  ignoré par chezmoi, comme `.patches/`).

## Review Focus

- Un fil dont l'en-tête n'a pas `tokens`, `cwd` ou `started_at` (format d'atuin changé) : le script
  s'arrête avec un message qui nomme le champ et le fil, code de sortie 2, au lieu de compter 0.
  Test dans la tâche 2.
- `atuin` absent du `PATH` : message clair, code 2. Test dans la tâche 2.
- Une semaine sans aucun fil (atuin vide ou fenêtre hors historique) : chiffres à 0, pas de division
  par zéro dans les parts. Test dans la tâche 1.
- Un `cwd` `/home/gaugendre` exactement (sans `/` final) ou sous `/tmp` : maison pour le premier,
  autre pour le second. Test dans la tâche 1.
- Un message utilisateur dont `content` est une liste vide ou ne contient que des `tool_result` :
  ignoré par l'extraction des corrections. Test dans la tâche 1.
- Un fil sans `title` ni `preview` (3 fils principaux au 12/12) : le condensé l'affiche par son
  `atuin_id`, sans `KeyError`. Test dans la tâche 2.

---

### Task 1 : fonctions de mesure pures

**Files :**
- Create : `dot_claude/skills/retro/executable_mesure.py`
- Test : `.tests/retro/test_mesure.py`, `.tests/retro/conftest.py` (importe le script par son chemin
  avec `importlib.util.spec_from_file_location("mesure", …/executable_mesure.py)`)

**Interfaces :**
- Produces (tous dans `mesure.py`) :
  - `POIDS: dict[str, float]`, `SEUIL_CONTEXTE = 200_000`, `PREFIXES_OUTILLAGE`, `PREFIXES_CHEF:
    tuple[str, ...]`
  - `equivalent(tokens: dict[str, int]) -> float`
  - `colonne(cwd: str) -> str` → `"outillage" | "chef" | "travail"`
  - `monde(cwd: str) -> str` → `"bureau" | "maison" | "autre"`
  - `semaine(started_at: datetime, maintenant: datetime) -> int` → 0 pour les 7 derniers jours, 1
    pour les 7 d'avant, etc.
  - `est_principal(fil: dict) -> bool` (`parent_kind` absent ou `"fork"`)
  - `pic_contexte(messages: list[dict]) -> int` (max de `input + cache_read + cache_write` sur les
    messages `assistant` qui ont `tokens`)
  - `est_relais(fil: dict, messages: list[dict]) -> bool`
  - `refus(messages: list[dict]) -> list[tuple[str, str, str]]` → (raison, nom de l'outil refusé,
    son `input` tronqué à 200 caractères) ; nom et `input` viennent du `tool_call` dont l'`id` vaut le
    `tool_use_id` du résultat
  - `appels_superpowers(messages: list[dict]) -> Counter[str]` (outil `Skill`, `input` est une chaîne
    JSON dont la clé `skill` commence par `superpowers:`)
  - `corrections(messages: list[dict]) -> list[str]` : messages `user` dont le contenu a un bloc
    `text`, précédés n'importe où plus haut dans le fil d'au moins un message `assistant` (entre deux
    tours, atuin intercale des rôles `system`, `attachment`, `tool`, `ai-title`…), texte de 1 à 400
    caractères, ne commençant ni par `<` ni par `/`, et autre que « on reprend » / « let's resume ».
    Appelée pour les fils principaux seulement (dans un sous-agent, un message `user` vient de la
    session, pas de Gabriel).

- [ ] **Step 1 : écrire les tests qui échouent**, avec des dicts écrits à la main au format de
  `atuin threads show --style ndjson` (voir la spec, « Pièges du format ») :
  - `test_equivalent` : `{"input":10,"output":2,"cache_read":1000,"cache_write":4,"reasoning":7}` →
    `10 + 10 + 100 + 5 == 125.0`
  - `test_colonne` : `/home/gaugendre/.local/share/chezmoi/.claude/worktrees/x` → outillage ;
    `/home/gaugendre/.local/share/chezmoi` → outillage ; `/home/gaugendr/Projects/local/gaugendr/chef`
    → chef ; `/home/gaugendre/Projects/github.com/Crocmagnon/nixos-config` → travail ;
    `/home/gaugendre/Projects/github.com/Crocmagnon/arch-configX` → travail
  - `test_monde` : `/home/gaugendr/Projects/ovh/x` → bureau ; `/home/gaugendre/x` → maison ;
    `/home/gaugendre` → maison ; `/tmp/claude-1000/s` → autre
  - `test_semaine` : maintenant − 1 h → 0 ; − 7 j − 1 min → 1 ; − 13 j → 1 ; − 14 j − 1 min → 2
  - `test_pic_contexte` : deux messages assistant (1+100+10, 5+300+0) et un `user` → 305 ; liste
    vide → 0
  - `test_est_relais` : `preview` `/clear` puis message user « Let's resume » → vrai ; « on reprend »
    → vrai ; `preview` `/clear` puis « autre chose » → faux ; `preview` « on reprend » → faux
  - `test_refus` : un `tool_call` `Bash` d'id `t1` et d'`input` `{"command":"git push -f"}`, un
    résultat `is_error: True` de `tool_use_id` `t1` au texte de refus avec `Reason: [Git Destructive]`
    → `[("Git Destructive", "Bash", '{"command":"git push -f"}')]` ; le même texte avec
    `Reason: The server-side auto mode classifier judged…` → raison `serveur` ; `is_error: False` au
    même texte → ignoré ; un résultat d'erreur ordinaire → ignoré
  - `test_appels_superpowers` : `Skill` avec `{"skill":"superpowers:brainstorming"}` deux fois et
    `{"skill":"md2page"}` une fois → `Counter({"superpowers:brainstorming": 2})`
  - `test_corrections` : un message user texte court précédé d'un `assistant` puis d'un `system` et
    d'un `attachment` → gardé ; le premier message user du fil (aucun `assistant` avant) → exclu ; un
    texte de plus de 400 caractères → exclu ; un texte qui commence par `<` ou par `/` → exclu ;
    « On reprend » → exclu ; `content` vide ou fait de `tool_result` → exclu

- [ ] **Step 2 : lancer, vérifier l'échec**
  Run : `uv run --with pytest pytest .tests/retro -q`
  Expected : FAIL, fonctions absentes.

- [ ] **Step 3 : implémenter les fonctions dans `executable_mesure.py`**, en-tête `uv run --script`
  comme `dot_claude/skills/md2page/executable_md2page.py` (`requires-python = ">=3.12"`,
  `dependencies = []`), docstring en français.

- [ ] **Step 4 : relancer, vérifier le succès**
  Run : `uv run --with pytest pytest .tests/retro -q` → tous PASS.

- [ ] **Step 5 : commit** `feat(claude): retro skill measurement functions`

### Task 2 : chargement, chiffres, condensé et ligne de commande

**Files :**
- Modify : `dot_claude/skills/retro/executable_mesure.py`
- Test : `.tests/retro/test_mesure.py`, `.tests/retro/fixtures/` (un faux `atuin`, script shell qui
  sert `list.ndjson` et `show-<id>.ndjson`)

**Interfaces :**
- Consumes : tâche 1.
- Produces :
  - `charger(maintenant: datetime, semaines: int) -> list[tuple[dict, list[dict]]]` : lit
    `atuin threads list --style ndjson`, garde `harness == "claude-code"` et
    `semaine(started_at) < semaines`, puis appelle `atuin threads show <atuin_id> --style ndjson`
    (première ligne : en-tête de `show`, à ignorer : il n'a ni `title`, ni `preview`, ni
    `parent_kind` ; on garde celui de `list`) pour **tous** les fils retenus.
  - `FormatInattendu(Exception)` : levée si un en-tête manque `tokens`, `cwd`, `started_at` ou
    `atuin_id`, message `fil <atuin_id> : champ <nom> absent`.
  - `chiffres(fils: list[tuple[dict, list[dict]]], maintenant: datetime, semaines: int) -> dict` :
    par semaine, l'équivalent total et par colonne (et la part en %, 0 si total nul), par monde, le
    nombre de fils principaux et sous-agents, sessions principales au seuil, relais, refus par
    raison, appels superpowers.
  - `condense(fils, maintenant) -> dict` (semaine 0) : au plus 40 corrections (les plus récentes),
    30 refus (avec l'appel refusé tronqué), 10 fils les plus coûteux en équivalent ; chacun avec
    `title`, sinon `preview`, sinon `atuin_id`, colonne,
    dépôt (`cwd` sans le préfixe `/home/<user>/`), date en Europe/Paris.
  - `rendre(chiffres: dict, condense: dict) -> str` : Markdown, un tableau des semaines (S0 à S-6 :
    total, % outillage, % chef, % travail, bureau, maison, au seuil, relais, refus, appels
    superpowers), puis le détail des refus par raison et des appels par skill pour S0, puis le
    condensé.
  - `main(argv: list[str] | None = None) -> int` : options `--semaines N` (7 par défaut), `--sortie
    FICHIER` (défaut : sortie standard) ; codes 0 succès, 2 atuin absent ou `FormatInattendu`
    (message sur la sortie d'erreur).

- [ ] **Step 1 : tests qui échouent**, sur le faux `atuin` placé en tête du `PATH`
  (`monkeypatch.setenv`) :
  - `test_charger_filtre` : un fil `codex` et un fil de S-8 sont écartés ; un fil de S-2 a ses
    messages (`show` appelé pour lui)
  - `test_chiffres_parts` : deux fils S0, outillage 100 et travail 300 en équivalent → 25 % et 75 %
  - `test_semaine_vide` : `chiffres([], …)` → totaux 0, parts 0, aucune exception
  - `test_format_inattendu` : un en-tête sans `tokens` → `main()` renvoie 2, la sortie d'erreur cite
    `tokens` et l'`atuin_id`
  - `test_atuin_absent` : `PATH` vide → `main()` renvoie 2 avec un message qui nomme `atuin`
  - `test_rendre` : la sortie contient l'en-tête du tableau des semaines et une ligne par semaine
  - `test_condense_bornes` : 50 corrections en entrée → 40 en sortie, les plus récentes
  - `test_condense_sans_titre` : un fil sans `title` ni `preview` → affiché par son `atuin_id`
- [ ] **Step 2 :** `uv run --with pytest pytest .tests/retro -q` → FAIL.
- [ ] **Step 3 : implémenter** dans `executable_mesure.py`.
- [ ] **Step 4 :** `uv run --with pytest pytest .tests/retro -q` → PASS.
- [ ] **Step 5 : essai réel**, sur les vraies données d'atuin de la machine :
  `dot_claude/skills/retro/executable_mesure.py --sortie $CLAUDE_JOB_DIR/tmp/retro-essai.md`, en
  quelques minutes (2 à 3 attendues ; au-delà de 5, le dire dans la PR). Vérifier : semaines S0 et
  S-1 avec une colonne chef autour de 45 % et un outillage de 2 à 5 % (relevé du 12/12 : S0 46 % et
  4 %, S-1 44 % et 2,5 %) ; au moins un refus et au moins un relais en S0 ; condensé de moins de
  30 Ko. Ne rien coller du condensé dans la PR (contenus de sessions).
- [ ] **Step 6 : commit** `feat(claude): retro skill digest and CLI`

### Task 3 : accès Readeck

**Files :**
- Create : `dot_config/private_readeck/private_config.tmpl`
- Gabriel pose (la session lui donne la commande, ne voit jamais les valeurs) :
  `.secrets/encrypted_readeck_url`, `.secrets/encrypted_readeck_token`

**Interfaces :**
- Produces : `~/.config/readeck/config`, 0600, deux lignes `READECK_URL=<url sans / final>` et
  `READECK_TOKEN=<jeton>`.

- [ ] **Step 1 (session principale, pas un sous-agent) : donner à Gabriel la commande** (fish), avec
  le vrai chemin du worktree à la place de `<worktree>`, puis attendre qu'il l'ait lancée :
  ```fish
  cd ~/.local/share/chezmoi/<worktree>; read -s -P 'URL Readeck : ' u; printf %s $u > .secrets/encrypted_readeck_url; read -s -P 'Jeton Readeck : ' t; printf %s $t > .secrets/encrypted_readeck_token; set -e u t
  ```
  Le jeton se crée dans Readeck (Profil → Jetons d'API) ; ses droits (lecture seule si l'instance le
  propose) sont son choix.
- [ ] **Step 2 : écrire le modèle** :
  `READECK_URL={{ include ".secrets/encrypted_readeck_url" | trim | trimSuffix "/" }}` et
  `READECK_TOKEN={{ include ".secrets/encrypted_readeck_token" | trim }}`.
- [ ] **Step 3 : vérifier sans afficher** : `git add .secrets/encrypted_readeck_*` puis
  `git-crypt status .secrets/encrypted_readeck_*` → `encrypted` ; `chezmoi --source <worktree> cat ~/.config/readeck/config | cut -d= -f1` →
  `READECK_URL` puis `READECK_TOKEN` ; un appel réel, dans un seul appel shell :
  `set -a; . ~/.config/readeck/config; curl -sf -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $READECK_TOKEN" "$READECK_URL/api/profile"` (après `chezmoi apply` de ce seul fichier, à la
  fin, tâche 4) → `200`.
- [ ] **Step 4 : commit** `feat(claude): readeck config for retro skill`

### Task 4 : `SKILL.md`, déploiement

**Files :**
- Create : `dot_claude/skills/retro/SKILL.md`
- Modify : `.chezmoiignore` (ligne `!.claude/skills/retro` après `!.claude/skills/relecture`),
  `CLAUDE.md` (dans la puce `dot_claude/`, citer `retro` parmi nos skills, une phrase sur ce qu'elle
  fait)

**Interfaces :**
- Consumes : `mesure.py` (`--sortie`), `~/.config/readeck/config`.

- [ ] **Step 1 : écrire `SKILL.md`**, en français, sur le modèle de `relecture` et `md2page`
  (frontmatter `name: retro`, `description: Use when Gabriel asks for the weekly retro …`). Contenu,
  repris de la spec, section « Le déroulé de la skill » : les 7 étapes, dans l'ordre ; les sources ;
  la règle « classe d'incidents qui peut revenir » ; savoir si elle tourne au bureau par
  `chezmoi execute-template '{{ get . "work" }}'` (`true` au bureau) ; trois propositions au plus, chacune avec ce
  qu'elle ajoute et retire, sa source et son dépôt ; une PR par dépôt touché, après la décision de
  Gabriel ; l'approche 3 en une phrase (proposer des sous-agents par source si le condensé dépasse ce
  qu'on lit bien ou si une source a été survolée) ; les sujets déjà connus.
  - Sources : changelog de Claude Code
    (`gh api repos/anthropics/claude-code/contents/CHANGELOG.md` ou sa page brute), entrées des
    versions sorties dans la fenêtre ; sia-skills par `git -C ~/Projects/ovh/isupport/sia-skills
    fetch` puis `git show origin/<branche par défaut>:<chemin>`, jamais de `pull`.
  - Readeck : les endpoints relevés dans la doc de l'instance (`$READECK_URL/docs/api`) : liste des
    signets filtrée par étiquette `ia` et date d'ajout, lecture d'un article ; l'en-tête
    `Authorization: Bearer` ; la consigne de lire le fichier de config dans le même appel shell que
    `curl`, jamais d'afficher le jeton. Lire cette doc pendant la tâche pour écrire les chemins exacts.
- [ ] **Step 2 : rendu et diff, sans afficher de secret** : `chezmoi --source <worktree> diff
  ~/.claude/skills/retro` montre seulement les nouveaux fichiers de la skill (jamais `diff` ni `cat`
  sur `~/.config/readeck`, qui afficheraient le jeton) ; `chezmoi --source <worktree> status
  ~/.config/readeck` le montre à créer ; `chezmoi --source <worktree> --override-data
  '{"work":true,"headless":true}' managed | grep -E 'skills/retro|readeck'` les liste (serveur du
  bureau).
- [ ] **Step 3 : commit** `feat(claude): retro skill`, push, PR (description : but, lien vers la
  spec, ce qui a été vérifié, attribution).
- [ ] **Step 4 : relecture indépendante** (sous-agent Opus, brief selon la skill `relecture`).
  Corrections en commits séparés.
- [ ] **Step 5 : fusion** par Gabriel ; puis, depuis le clone principal **sur `main` à jour** (le
  clone est partagé : s'il est sur une autre branche, ne pas la changer, demander à Gabriel ou
  appliquer avec `chezmoi --source <worktree mis sur origin/main>`), `chezmoi apply
  ~/.claude/skills/retro ~/.config/readeck`, puis l'appel réel de la tâche 3, step 3.

### Après le plan (hors PR)

- Première rétro, lancée par Gabriel sur le serveur headless du bureau (`chezmoi update` d'abord, et
  la commande de la tâche 3 n'y est pas à refaire : les secrets suivent le dépôt).
- Puis l'étape 5 de `2026-12-12-sortie-du-chef.md`.
