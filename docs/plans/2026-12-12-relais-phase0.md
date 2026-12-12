# Relais automatique (phase 0) : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** reprendre le mod « relay » de Thomas Pierrain, avec un seuil à 200 k et des parades à
Échap, aux erreurs et à un `/clear` en échec, et l'essayer en interactif puis en `--bg`, sur une session ordinaire à seuil baissé (le relais naturel à 200 k attend le premier vrai sujet long).

**Architecture :** le code de l'article « My agents run /clear on their own » (Pierrain,
09/11/2026), copié tel quel depuis la copie Readeck de Gabriel (lue le 12/12 ; ses commentaires de
code y sont perdus et des lignes ont des espaces en fin : on recopie ce texte, sans les espaces) dans dotfiles, déployé par
chezmoi dans `~/.claude/mods/relais/`, chargé pour l'essai par `--plugin-dir`. À la fin de chaque
tour, au-delà du seuil, il fait écrire `state.md`, lance `/clear` puis « let's resume » ; la session
neuve relit `state.md` grâce à une ligne des règles perso de Gabriel.

**Tech Stack :** API des mods de Claude Code 2.1.346, `claude plugin validate`, `claude plugin test`
(`claude-code/testing`), chezmoi.

**Spec :** `docs/plans/2026-12-12-facons-de-travailler-etude.md` (page :
https://claude.ai/artifact/AZM1NzpvLoDht4yYM5MP3T), sections « Passation automatique (le relais) »,
« Phases » (0) et « À vérifier », avec les décisions de Gabriel du 12/12 ci-dessous.

## État

- Prochain pas : relecture de la PR d'activation globale (tâche 6, étape 3), puis `chezmoi apply` par
  Gabriel. Décision de Gabriel du 12/12 (point `relais-activation`) : le relais est activé pour toutes
  les sessions. Tâches 1 à 5 faites (#92 à #95) ; bilan des essais ci-dessous.
- Activation : `CLAUDE_CODE_PLUGIN_DIRS` dans le bloc `env` de `settings.json` (vérifié : `claude --settings`
  avec cette clé charge `relais@inline`, `plugin list` le montre), `autoCompactWindow: 300000` en filet
  (mesuré par la relecture : fenêtre effective 280 000 au lieu de 980 000, donc toutes les sessions
  compactent vers 280 k, y compris celles où le relais ne joue pas ; à valider par Gabriel, point `relais-perimetre`), seuil par défaut
  200 000. Toasts d'observabilité ajoutés au mod (base, écriture demandée, reprise, retour en armé,
  taille du contexte inconnue) ; pas de toast à chaque tour (il s'écraserait).
- **Au bureau** : `CLAUDE_CODE_PLUGIN_DIRS` y arrive aussi (même fichier, aucune garde `work`). Les mods y
  sont non vérifiés : si l'organisation les interdit, le mod ne se charge pas (le dire ne coûte rien, le
  reste des réglages tient) et `autoCompactWindow` s'applique quand même ; à vérifier au premier
  `chezmoi apply` là-bas par `claude plugin list` (`relais@inline` chargé ?) et un toast « relay: base … ».
- Tâche 1 faite (12/12, machine perso, Claude Code 2.1.346) : mods autorisés. Sonde validée (code 0,
  avertissements d'annuaire seulement), `claude -p --plugin-dir` rend `sonde: sonde ok`, module
  chargé, aucun refus dans le journal (pas de `managed-settings.json` ici). `~/.claude/mods/` ne
  se charge pas seul (`/sonde` inconnue sans `--plugin-dir`) : la cible reste `~/.claude/mods/relais/`.
  Reste à refaire au bureau (réglages gérés possibles).
- Décidé avec Gabriel : approche 1 ; relais = mod dans dotfiles, seuil 200 k ; essai
  interactif puis `--bg`, sur la machine perso, sur une session ordinaire à seuil baissé (Gabriel n'a pas
  de sujet long, 12/12) ;
  **le code de Pierrain repris tel quel, sauf le seuil, le trou Échap (élargi aux fins de tour en
  erreur ou refus) et un `/clear` qui échoue** ; un message tapé pendant `/clear` peut se perdre
  (accepté) ; code recopié avec l'attribution de l'article (titre, auteur, URL) ; **l'état dans
  `state.md`** (pas dans le plan du sujet : marche dans n'importe quelle session et n'importe quel
  dossier, avec ou sans plan, en spec, plan, implémentation ou conception 3D).
- Blocages : aucun.

## Décisions de Gabriel du 12/12 qui remplacent l'étude

- L'étude mettait l'état dans une section en tête du plan du sujet, avec deux consignes dans le
  `CLAUDE.md` du dépôt essayé. Remplacé par `state.md` dans le répertoire de travail de la session,
  ignoré par git partout, et une ligne de relecture dans les règles perso, dans une section rendue
  sur toutes les machines (bureau compris). L'étape « au bureau » qui ajoutait la section d'état au
  plan de l'équipe disparaît.
- Le mod n'est pas écrit de zéro : c'est celui de l'article, avec quatre changements seulement (le quatrième, décidé après la relecture de #93, remplace la clé `$.store`).

## Choix faits dans ce plan (à valider par Gabriel)

- **Pas de consigne « écrire l'état à chaque rendu de main » en v1** : `state.md` est écrit au
  relais, comme chez Pierrain. La consigne coûterait une écriture à chaque tour ; à remettre si
  l'essai montre des reprises qui manquent de contexte.
- **Le seuil est un réglage du mod** (`userConfig` `seuil`, défaut `200000`), pour pouvoir le
  baisser le temps d'un essai (`/config`) sans toucher au code. Distinct de `sessionMaxContext`
  (`.chezmoidata/claude.yaml`, 200 000 depuis dotfiles#89, pour `session-age.py` et le chef).
- **Les textes de l'article restent en anglais** (`HANDOVER`, « let's resume ») : copie fidèle ; la
  ligne des règles perso reconnaît « let's resume » et « on reprend ».
- **Filet** : `--autocompact 300000` sur la ligne de commande de l'essai, pas en réglage global.
- **Chargé par `--plugin-dir` seulement pendant la phase 0** : l'activation pour toutes les sessions
  est une décision de Gabriel après l'essai (tâche 6).

## Où se fait quoi

| Étape | Où | Qui |
|---|---|---|
| Sonde « mods autorisés » (tâche 1) | machine perso | la session d'implémentation |
| Le mod, `state.md` ignoré, la ligne de relecture (tâches 2 et 3) | machine perso, dotfiles | la session d'implémentation |
| Essais interactif puis `--bg` (tâches 4 et 5) | machine perso | Gabriel lance et suit la session ; la session d'implémentation prépare les commandes et note les résultats |
| Refaire la sonde (tâche 1, étapes 1 à 3) avant le premier usage du mod | **bureau** : des réglages gérés peuvent être propres à la machine | la première session que Gabriel y lance avec le mod |

Le mod, l'ignore git et la règle arrivent au bureau par chezmoi comme le reste : la règle va dans
une section hors du bloc `{{ if not (get . "work") }}` de `gabriel-workflow.md.tmpl` (comme
« Herdr »), puisque « Working style » n'est rendu que sur les machines perso.

## Global Constraints

- Claude Code 2.1.346 ; aucune dépendance npm.
- Mod nommé `relais`, `version` `0.1.0`, source `dot_claude/mods/relais/` (le dossier
  `.claude-plugin` s'écrit `dot_claude-plugin` dans la source), cible `~/.claude/mods/relais/`.
- Code de l'article recopié à l'identique (constantes, textes), sauf les quatre changements de la tâche 2 ; l'en-tête du fichier cite l'article (titre,
  auteur, URL `https://medium.com/@tpierrain/my-agents-run-clear-on-their-own-5d7727180b43`).
- Seuil par défaut `200000`, marge `40_000` (celle de l'article), filet `--autocompact 300000`.
- Ne pas toucher `.chezmoidata/claude.yaml`, ni rien du setup du chef (phase 4).
- Tests lancés sur la cible : `chezmoi apply ~/.claude/mods/relais` puis
  `claude plugin test ~/.claude/mods/relais`.
- `claude plugin validate` réussi : code 0, aucun `✘` sur le manifeste ni le module, aucune erreur
  TypeScript ; avertissements de l'annuaire (README, icône) ignorés.
- Harnais (vérifié sur une maquette à la relecture du 12/12) : les tours normaux des tests portent
  `reason: 'answer'` (sinon le changement 2 les prend pour un abandon) ; `mock.clock(on)` puis `advance` ;
  hooks de remplacement pour `command.run`, `prompt.submit`, `session.usage` (`{ value: {
  startedAt, context: { tokens, window }, rateLimits: [] } }`), `session.root` et, pour lever
  `turn.complete`, un hook dessous qui rend `{ text }` ; un `$.prompt.submit` de test arrive sans
  `origin`, les tests du garde la passent (`origin: { kind: 'composer' }`).

## Review Focus

1. **Échap, erreur ou refus pendant l'écriture de `state.md`** : pas de `/clear` (changement 2) ;
   **`/clear` qui échoue** : retour en `armed`, messages rendus (changement 3). Accepté par
   Gabriel : un message tapé pendant `clearing` est perdu (fenêtre de quelques millisecondes plus
   la durée de `/clear`).
2. **Base au-dessus du seuil** après une reprise : le relais suivant attend base + 40 000, pas de
   boucle (piège 1 de l'article, gardé).
3. **Deux sessions dans le même dossier** écriraient le même `state.md` : une session par worktree
   (pratique déjà en place) l'évite ; à noter au bilan si ça arrive. Les essais 4 et 5 se lancent donc
   l'un après l'autre ou dans des dossiers distincts, jamais deux à la fois dans le même.
4. **Rechargement du module** (édition du mod, changement de `seuil` dans le menu) : l'état par session
   repart de `armed` ; si cela tombe pendant un relais, les messages retenus sont perdus et le relais
   en cours s'arrête là. Sans gravité, à noter au bilan si ça arrive.

---

### Tâche 1 : les mods sont-ils autorisés ici ?

Indices (12/12) : `~/.claude/policy-limits.json` n'interdit rien sur les plugins ni les mods ; des
mods de plugins tournent déjà dans les sessions.

- [x] **Étape 1 : sonde jetable** dans `$CLAUDE_JOB_DIR/tmp/sonde/` : `plugin.json` (`sonde`),
  `hooks.json`, `register.ts` qui enregistre `/sonde` répondant `{ text: 'sonde ok' }`.
- [x] **Étape 2 : `claude plugin validate <sonde>`** : réussi au sens des contraintes globales.
- [x] **Étape 3 : `claude -p --plugin-dir <sonde> --debug "/sonde"`** : la sortie contient
  `sonde ok`, le journal de débogage aucun refus par une politique d'organisation.
- [x] **Étape 4 : `~/.claude/mods/` se charge-t-il seul ?** Copier la sonde dans
  `~/.claude/mods/sonde/`, lancer `claude -p --debug "/sonde"` sans `--plugin-dir`, puis retirer la
  copie. Si `sonde ok` sort, Claude Code lit ce dossier de lui-même : la cible du mod devient
  `~/.local/share/claude-mods/relais/` (source `dot_local/share/claude-mods/relais/`), à remplacer
  partout dans ce plan (contraintes globales, tâches 2, 4 et 5) avant la tâche 2, pour que le mod ne
  tourne que dans les sessions d'essai.
- [x] **Étape 5 : conclure** : refusé → s'arrêter, noter la raison dans « État », ouvrir un point ;
  le repli de l'étude (`session-age.py` prévient, Gabriel tape `/clear` puis « on reprend »)
  devient le plan. Supprimer la sonde.

### Tâche 2 : le mod de l'article, avec le seuil, Échap et `/clear` en échec

**Files :**
- Create: `dot_claude/mods/relais/dot_claude-plugin/plugin.json` (`name` `relais`, `userConfig`
  `seuil` nombre, défaut `200000`)
- Create: `dot_claude/mods/relais/hooks/hooks.json` (`{ "modules": ["./register.ts"] }`)
- Create: `dot_claude/mods/relais/hooks/register.ts`
- Create: `dot_claude/mods/relais/hooks/register.test.ts`
- Modify: `CLAUDE.md` (une puce dans « Layout notes »)

**Les quatre changements au code de l'article, et rien d'autre :**
1. Déclenchement : `tokens >= Math.max(seuil, s.base + MARGIN)` au lieu de
   `tokens >= s.base + MARGIN`, `seuil` lu dans `options` de `register`.
2. Échap, erreur, refus : dans la branche `s.phase === 'writing'`, si `e.reason !== 'answer'`
   (couvre `aborted`, `error` et `refusal`), écrire
   `{ phase: 'armed', base: s.base }` (ce qui vide `held`) et renvoyer les messages gardés comme le
   fait la branche `resumed`, au lieu de passer en `clearing`.
3. `/clear` en échec : dans le rappel de `$.clock.after`, un `try/catch` autour de `command.run` et
   de l'envoi de « let's resume » ; en cas d'erreur, écrire `{ phase: 'armed', base: s.base }`,
   renvoyer les messages gardés (`asUser: true`), journaliser l'échec (`$.ui.toast` « relay: /clear
   failed: <message> ») et ne pas propager l'erreur. Limite connue : si `/clear` échoue à chaque
   fois, chaque tour au-dessus du seuil réécrit `state.md` et retente ; le toast le rend visible.
4. État par session : la clé `relay:<dossier>` de `$.store` (partagée entre sessions et persistante :
   une session tuée pendant `writing` bloquait pour toujours les messages du dossier, deux sessions
   du même dossier se mélangeaient) est remplacée par une variable `state` déclarée dans `register`.
   Une session = un processus = une variable, qui survit à `/clear` : vérifié le 12/12 sur une
   session `--bg` réelle (même module, compteur 1 puis 2 de part et d'autre du `/clear`, « let's
   resume » parti après le vidage). Plus d'appel à `$.session.root`, `$.store`.

- [x] **Étape 1 : tests qui échouent** (`register.test.ts`) :
  - `sous le seuil : rien` : premier tour à 30 000 (base), tour à 199 000 → aucun
    `prompt.submit`.
  - `au seuil : demande l'écriture` : base 30 000, tour à 200 000 → un `prompt.submit` égal à
    `HANDOVER`.
  - `écriture faite : /clear puis let's resume` : tour suivant → `command.run` `clear`, puis
    `prompt.submit` « let's resume » avec `asUser: true`, dans cet ordre, après `advance`.
  - `base au-dessus du seuil : pas de boucle` : après la reprise, premier tour à 210 000 (base),
    tour à 240 000 → rien ; tour à 250 000 → `HANDOVER`.
  - `message tapé pendant l'écriture : gardé puis renvoyé` : en écriture, un `prompt.submit`
    d'origine `composer` → réponse `{ drop }` ; après la reprise, renvoyé avec `asUser: true`.
  - `Échap pendant l'écriture : pas de /clear` : en écriture, `turn.complete` avec
    `reason: 'aborted'` (avec `isAborted: true`) → aucun `command.run`, le message gardé renvoyé ; tour suivant à 200 000 →
    `HANDOVER` de nouveau.
  - `Échap puis relais complet : message renvoyé une seule fois` : message gardé, Échap (renvoyé),
    puis un relais complet → le message n'apparaît pas une seconde fois après « let's resume ».
  - `erreur ou refus pendant l'écriture : pas de /clear` : même chose qu'Échap avec
    `reason: 'error'`, puis (autre test) `reason: 'refusal'`.
  - `/clear qui échoue : retour en armé` : le hook de remplacement de `command.run` lève ; un
    message gardé avant → renvoyé avec `asUser: true`, pas de « let's resume », un toast
    « relay: /clear failed: … » ; un message tapé ensuite passe (pas de `{ drop }`).
  - `session neuve : n'hérite pas d'un état writing resté dans le store` : le store contient un
    `writing` sous l'ancienne clé ; un message tapé passe (pas de `{ drop }`).
  - `deux sessions dans le même dossier : ne se mélangent pas` : même store ; un relais complet de la
    session sous test se passe sans rien renvoyer de l'autre session.
  - `seuil réglé à 100 000 : lu dans l'option` et `seuil sous base + marge : la marge l'emporte`.
  - `tour de sous-agent ignoré` : `agentId: 'x'` à 500 000 → rien.
- [x] **Étape 2 : copier les trois fichiers de l'article** (aucun des trois changements encore fait),
  `chezmoi apply ~/.claude/mods/relais`, `claude plugin test ~/.claude/mods/relais` : attendu,
  seuls `sous le seuil : rien`, les tests Échap, erreur ou refus, et `/clear qui échoue`
  échouent (l'article déclenche à
  30 000 + 40 000 et efface malgré Échap).
- [x] **Étape 3 : les trois changements** ; relancer les tests : tous passent.
- [x] **Étape 4 : `claude plugin validate ~/.claude/mods/relais`** : réussi ; `chezmoi
  --override-data '{"work":true,"headless":false}' managed | grep mods/relais` liste les mêmes
  fichiers.
- [x] **Étape 5 : note dans `CLAUDE.md`** : où vit le mod, d'où vient son code, qu'il se charge par
  `claude --plugin-dir ~/.claude/mods/relais` pendant la phase 0, que ses tests se lancent sur la
  cible, renvoi vers ce plan.
- [x] **Étape 6 : commits** `feat(claude): relais mod from Pierrain's article`, puis
  `feat(claude): relais threshold at 200k, no clear after Esc or error, survive failed clear`,
  pour que la PR montre ce qui diffère de l'article.

  Fait le 12/12 : les tests ont tourné sur une copie du source au nom final (`~/.claude/jobs/…/tmp`), pas sur la
  cible `~/.claude/mods/relais` : Gabriel applique chezmoi, pas la session. Étape 3 : exactement les
  échecs prévus (sous le seuil, Échap, erreur, refus, `/clear` en échec), puis 11 tests sur 11.

### Tâche 3 : `state.md` ignoré partout, relu à la reprise

**Files :**
- Modify: `dot_config/git/ignore` (ligne `state.md`)
- Modify: `dot_claude/rules/personal/gabriel-workflow.md.tmpl`

- [x] **Étape 1 : `state.md`** (sans `/` : ignoré à toutes les profondeurs, pour une session lancée
  dans un sous-dossier) dans l'ignore global de git ; vérifier dans un dépôt jetable :
  `mkdir sub; touch state.md sub/state.md; git status --short` ne montre ni l'un ni l'autre. Un dépôt qui
  suit déjà un `state.md` n'est pas couvert (git n'ignore pas un fichier suivi) : aucun des clones
  de `~/Projects` n'en suit un (vérifié à la relecture).
- [x] **Étape 2 : la ligne de relecture**, texte exact, dans une nouvelle section « ## Relay » de
  `gabriel-workflow.md.tmpl`, placée hors du bloc `if not work` (juste avant « ## Herdr ») :
  « When told "let's resume" or « on reprend » right after a `/clear`, read `state.md` in the
  working directory before anything else, then say in one line which step you resume. If it is
  about another topic than the work in progress, say so instead of acting on it. It is the freshest
  state: it wins over a plan's `## Handoff` for the next step. »
  Vérifier le rendu bureau : `chezmoi --override-data '{"work":true,"headless":false}' cat
  ~/.claude/rules/personal/gabriel-workflow.md` contient la section.
- [x] **Étape 3 : `chezmoi diff`** : seulement ces deux changements et ceux de la tâche 2 ; puis
  `chezmoi apply` des cibles concernées.
- [ ] **Étape 4 : relecture indépendante** du mod et de ces deux lignes (sous-agent qui n'a pas
  écrit le code, avec l'article, ce plan et l'étude) ; corrections en commits séparés ; PR en
  brouillon dans dotfiles.

  Fait le 12/12 : `chezmoi diff` (source de la PR) ne montre que la section « Relay » et la ligne
  `state.md` ; l'application sur `$HOME` reste à Gabriel (étape 3, `chezmoi apply`). La relecture
  indépendante (étape 4) est celle que le chef lance sur la PR.

### Tâche 4 : essai interactif

Gabriel n'a pas de sujet long en cours (12/12) : l'essai rapide (étape 2) se fait sur n'importe
quelle session de travail ordinaire, seuil baissé ; le relais naturel (étape 3) attend le premier
vrai sujet long, au bureau ou ici, et se note alors.

- [x] **Étape 1 : commande** (fish), depuis un worktree ou un dossier de
  travail ordinaire :
  `claude --plugin-dir ~/.claude/mods/relais --autocompact 300000 -n relais-essai`.
- [x] (partiel : message tapé pendant l'écriture non vu) **Étape 2 : relais rapide** : `seuil` baissé à 50 000 dans `/config` ; le relais part alors
  vers base + 40 000 (65 à 80 k selon la base), pas à 50 000 ; attendu, `state.md` écrit, `/clear` tout seul, « let's resume », la session relit `state.md` et annonce le bon pas.
  Pendant l'écriture, Gabriel tape une ligne : attendu, « relay in progress », puis la ligne
  renvoyée après la reprise. Remettre `seuil` à 200 000.
- [ ] **Étape 3 : relais naturel** vers 200 k : une fois, sans boucle, avant toute
  auto-compaction.
- [x] **Étape 4 : noter** dans « État » : vu ou non pour chaque attendu, contexte avant et après,
  et ce qui manquait à la reprise. Fait dans « Bilan des essais » : contexte avant le relais 180 497 ;
  après la reprise, **non mesuré en interactif** (aucun toast après le `/clear` sur les captures ; 54 083
  en `--bg`) ; à la reprise il manquait la taille du contexte au déclenchement, que `state.md` ne
  contient pas (la session l'a dit elle-même) et que le plan ne demande pas.

### Tâche 5 : essai en `--bg`

- [x] **Étape 1 : commande** :
  `claude --bg --plugin-dir ~/.claude/mods/relais --autocompact 300000 -n relais-essai-bg "<tâche ordinaire>"`, suivie
  dans `claude agents`.
- [x] **Étape 2 : relais rapide** comme à la tâche 4 (vers base + 40 000), réglage par `claude attach` si `/config` ne
  passe pas par `claude agents`. Attendu : même enchaînement, visible dans `claude logs` ; `/clear`
  vide bien le contexte (un bogue de juin 2026 le rendait sans effet en session de fond,
  anthropics/claude-code#68293, fermé).
- [x] (partiel : permission en attente, réponse dans `claude agents` et conversation de conception non essayées) **Étape 3 : noter** : l'origine d'une réponse tapée dans `claude agents` (gardée ou non pendant
  le relais), une permission en attente pendant l'écriture (le relais attend sans délai), et si
  `claude agents` suffit à une conversation de conception.

### Tâche 6 : bilan et suite

- [x] **Étape 1 : bilan** dans ce plan : ce qui a marché, ce qui non, réponses aux « À vérifier » de
  l'étude touchés par la phase 0 (« Réponses aux “À vérifier” » dans le bilan ci-dessous).
  Le relais naturel (tâche 4, étape 3) attend le premier vrai sujet long : le bilan se fait après les
  essais rapides et dit ce qui n'est pas encore vu ; il se complète quand le relais naturel est noté.
- [x] **Étape 2 : point de décision pour Gabriel** (fait 12/12 : activé pour toutes les sessions, point `relais-activation`) : activer le relais pour toutes les sessions
  (`CLAUDE_CODE_PLUGIN_DIRS` dans le bloc `env` de `settings.json`, filet d'auto-compaction en
  réglage global), le garder en `--plugin-dir`, ou le reprendre.
- [ ] **Étape 3 : PR prête** une fois la relecture passée et les essais rapides notés.

## Bilan des essais (12/12, machine perso, Claude Code 2.1.346)

Le mod déployé passe ses 15 tests sur la cible (`claude plugin test ~/.claude/mods/relais`).

**Tâche 5, `--bg` : relais vu de bout en bout.** Session `claude --bg --plugin-dir <copie du mod, seuil
par défaut 50 000> --autocompact 300000`, deux tours (« ok », puis lecture de 30 fichiers). Base
mesurée au premier tour : 53 069 tokens ; au dernier tour, 142 716 ≥ max(50 000, base + 40 000). Attendu et
vu : consigne d'écriture du mod, `state.md` écrit (7 lignes, juste), « state.md updated », `/clear`,
« let's resume », la session relit `state.md` et annonce le bon pas (« rien à refaire, j'attends la
consigne »). **`/clear` vide bien le contexte en session de fond** : 54 083 tokens après la reprise,
la base du départ, pas un contexte conservé (anthropics/claude-code#68293 ne se reproduit pas). Le mod
se ré-arme ensuite : au tour de reprise (`phase=resumed`, base encore 53 069) il fixe la nouvelle base aux
tokens de ce tour, 54 083.

**Tâche 4, interactif : relais vu de bout en bout** (Gabriel, 12/12 17:23, session lancée depuis le
sous-dossier `dot_config/` du worktree, mod déployé avec seuil 50 000 et toast de sonde). Base 108 101 (premier tour déjà gros) ;
toast à 117 451 sans relais (seuil réel 148 101, la marge l'emporte, pas un défaut) puis relais à
180 497 après un tour de lecture. Vu : consigne du mod, `state.md` écrit à la racine du worktree (7 lignes,
juste), `/clear`, « let's resume », reprise qui relit `state.md` et annonce le bon pas, sans rien
modifier au dépôt. Pas vu : le message tapé pendant l'écriture (aucun retour de Gabriel).

**Réponses aux « À vérifier » de l'étude touchés par la phase 0**
- Mods autorisés par l'organisation : oui sur la machine perso (tâche 1) ; **au bureau, non vérifié**.
- `$.command.run({command: 'clear'})` et `$.prompt.submit` dans la 2.1.346 : oui, les deux marchent
  (essais `--bg` et interactif).
- Le mod relais en session `--bg` sans terminal attaché : oui, relais complet vu, `/clear` effectif.
- Une réponse donnée dans `claude agents` pour une conversation de conception : **non essayé** (les
  tours de l'essai `--bg` sont partis par `SendMessage`, pas par `claude agents`).
- Les autres points de la liste (règle `allow` contre classifieur, hook `PreToolUse`, règles perso au
  bureau) ne sont pas touchés par la phase 0.

**Ce qui a appris quelque chose**
- La base est celle du *premier tour de la session* : une session dont le premier prompt est déjà énorme
  (lecture de 27 fichiers d'un coup) n'a jamais de relais, il faut un tour de plus de 40 000 tokens
  après. Normal avec « seuil = max(seuil, base + 40 000) », à garder en tête pour un essai.
- Un premier essai `--bg` (27 fichiers lus au premier tour, puis 72 au second) n'a pas déclenché le
  relais. Explication la plus économique : la base du premier tour était haute, comme ci-dessus ; mais
  72 fichiers lus font vraisemblablement bien plus de 40 000 tokens, donc elle tient mal, et **aucune
  hypothèse n'est prouvée** : faute de trace des tokens, on ne sait pas non plus si `context.tokens` était
  absent (le code lit `?? 0`) ou le tour ignoré. Non reproduit ensuite.
- Le mod n'a aucune observabilité : pour voir base et tokens il a fallu une copie du mod qui lance un
  `$.ui.toast` à chaque fin de tour. Un module de hooks n'importe pas `node:fs` : essayé le 12/12, le
  chargement échoue (`relais: hooks module did not load: cannot import "node:fs" … a hooks module imports
  its own files by relative path and "claude-code", nothing else`). Un journal par fichier est donc
  impossible ; le toast est la seule voie testée (une ligne dans `state.md` ne l'a pas été). Idée à trancher, pas faite : un toast discret « relais à N tokens ».
- **Ce qui aurait expliqué le premier essai `--bg` sans relais** (propositions, rien de fait). À chaque
  fin de tour : `phase`, `base`, `tokens` (écrit `absent` quand `usage().context.tokens` est indéfini,
  pas 0 : le code fait `?? 0`, une valeur absente en `--bg` donnerait une base 0 sans aucun signal),
  seuil effectif `max(seuil, base + 40 000)`, `reason`, présence d'un `agentId`, taille de `held` et
  **la branche prise** (tour de sous-agent ignoré, écriture terminée, reprise, ré-armement, déclenchement
  ou « sous le seuil »). Une ligne de plus à chaque transition (écriture demandée, `/clear` lancé,
  reprise, retour en armé et pourquoi). Le seul canal du module est `$.ui.toast` ; un toast se lit en
  `--bg` par `claude logs <id>` (vu le 12/12 : la dernière boîte du toast apparaît dans la capture
  d'écran de la session, mais seul le dernier reste visible, donc une ligne par tour s'écrase) ou en
  `claude attach`. À retenir en priorité : un toast court à la transition armé → écriture, à chaque
  retour en armé et au premier tour (base affichée), avec ces champs ; un historique complet demanderait
  un autre canal (`state.md` ? non essayé).
- Le seuil d'un plugin chargé par `--plugin-dir` ne se règle pas par `claude plugin configure` (plugin
  non installé) ; pour l'essai, on a baissé le `default` de `plugin.json` dans une copie du mod.

**Pas vu**
- Le message tapé pendant l'écriture (« relay in progress » puis renvoi), en interactif comme en `--bg` :
  couvert seulement par les tests.
- Une permission en attente pendant l'écriture, la réponse tapée dans `claude agents` pendant le relais
  et `claude agents` pour une conversation de conception : non essayés.
- Le relais naturel vers 200 k, le bureau (sonde des mods).

## Handoff

Réécrit le 12/12 (soir) par `relais-impl` (carte `dotfiles-relais-phase0`), pour la session suivante lancée
par le chef dans ce même worktree (`.claude/worktrees/relais-impl`), sous le même nom.

- **But** : finir l'activation globale du relais, PR #96 (branche `relais-activation`, brouillon), une fois
  Gabriel prononcé sur le point `relais-perimetre`. Puis `ready`, relecture du chef, point `pr`, et
  `chezmoi apply` par Gabriel : `cd ~/.local/share/chezmoi; git pull; chezmoi apply ~/.claude/settings.json
  ~/.claude/mods/relais`, puis `claude plugin test ~/.claude/mods/relais` (21 tests).
- **État de #96 (tête bac8529 + ce commit)** : `CLAUDE_CODE_PLUGIN_DIRS` dans l'`env` de
  `dot_claude/settings.json.tmpl` (vérifié : `plugin list` montre `relais@inline` chargé) ;
  `autoCompactWindow: 300000` ; toasts d'observabilité dans le mod ; `**/state.md` dans `.chezmoiignore` ;
  tests du mod 21/21 sur copie du source (`$CLAUDE_JOB_DIR/tmp/t.sh` les lance : copie du mod avec
  `dot_claude-plugin` renommé en `.claude-plugin`, puis `claude plugin test .` ; à refaire dans la
  nouvelle session, le script est dans un dossier temporaire du job).
- **Relectures** : c1 (fcfabea) : fusionnable après retouches (A : tour sans taille bloquait `writing` ;
  B : `state.md` déployé par chezmoi ; E : message de pair renvoyé comme tapé) ; c2 (bab113b) : fusionnable
  après deux retouches mineures, faites (`**/state.md` ; préfixe « sent by <type> »). Rapports :
  `/tmp/chef/review-dotfiles-96-c1.md` et `-c2.md`. **#96 ne passe en `ready` qu'avec C et D faits.**
- **Fait côté mod (E)** : seuls `composer` et `bridge` reviennent comme tapés ; tout autre message retenu
  revient sous le nom du mod, préfixé « (held during the relay, sent by <kind>) ». **Un pair n'a pas de nom** :
  `PromptOrigin` `peer` est `{ kind: 'peer' }` sans nom (d.ts 2.1.346), l'expéditeur ne se retrouve pas ;
  il ne reste que ce que le corps du message dit lui-même.
- **Point ouvert `relais-perimetre`** (decision, à Gabriel ; le chef lui a donné la priorité) :
  - **C, le chef** : le relais s'applique à lui au même seuil 200 k que sa relève chef-board et passe
    avant ; `wait board` et l'id de session au `/clear` non sondés. Faisable : `$.session.info().agentType`
    vaut la valeur de `--agent` (« chef »), exclusion triviale.
  - **D, workers et relecteurs** : leur brief (premier message) part au `/clear` ; `state.md` ne demande
    ni nom, ni carte, ni PR, ni SHA. Ils n'ont **pas d'`agentType`** (lancés par
    `--append-system-prompt-file`) : indétectables par le mod ; le seul levier est la consigne `HANDOVER`.
  - **Filet** `autoCompactWindow: 300000`, mis sans Gabriel : mesuré (relecture), fenêtre effective 280 000
    au lieu de 980 000 pour toutes les sessions, y compris sous-agents, `-p` et bureau, et la rampe de
    calme du chef (200 à 340 k) est tronquée.
  - **Options** : **A** exclure le chef + enrichir `state.md` + garder le filet ; **B** (ma recommandation)
    exclure le chef + enrichir `state.md` + retirer le filet ; **C** exclure le chef, rien d'autre.
- **Ce que chaque option demande de coder** : le chef exclu (A, B, C) : au début de `register`, lire
  `(await $.session.info()).agentType` (appel asynchrone : le faire au premier `turn.complete`, pas dans le
  corps de `register`) et ne rien faire si c'est `chef` ; un test d'abord (harness : `session.info` à
  mocker comme `session.usage`). Enrichir `state.md` (A, B) : ajouter à la consigne `HANDOVER` (texte
  dupliqué dans `register.test.ts`, à garder en phase) « first line: your session name, board card, PR url,
  head SHA and role » ; la consigne est un texte, pas de logique. Retirer le filet (B) : supprimer la ligne
  `"autoCompactWindow": 300000,` de `settings.json.tmpl`, et ses mentions dans `CLAUDE.md` et le plan.
  Dans tous les cas : relancer les tests, rendre `settings.json` pour work/perso/headless
  (`chezmoi --source . --override-data … cat`), mettre `CLAUDE.md` et ce plan à jour, nouveau commit
  (jamais d'amend), pousser, dire la tête au chef.
- **Décisions de Gabriel déjà prises** : le mod de l'article + 4 changements, état par session, essai rapide ;
  **activer le relais pour toutes les sessions** (12/12). Dans dotfiles, il fusionne toutes les PR.
- **Ne pas refaire** : la sonde des mods, l'étude de `$.store`, le choix de l'état par session, les essais
  `--bg` et interactif, la recherche du mécanisme de chargement.
- **Non vérifié** : le bureau (mods non vérifiés ; la ligne y arrive aussi), le relais sur la session du chef
  et d'un worker (rien d'essayé), le relais naturel à 200 k, le message tapé pendant l'écriture en vrai, le
  filet sur les sous-agents, `CLAUDE_CODE_PLUGIN_DIRS` lu depuis le `~/.claude/settings.json` réel.
- **Piège vu** : `chezmoi cat` sans `--source .` lit le dépôt principal, pas le worktree ; l'outil de
  relecture `$.ui.log(text, {to:'debug'})` existe dans l'API (alternative au toast, non utilisée).
