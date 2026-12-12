# Relais automatique (phase 0) : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** un mod Claude Code « relais » qui, vers 200 k tokens de contexte, fait écrire l'état du
sujet dans son plan, lance `/clear` puis « on reprend », essayé sur une vraie session longue en
interactif puis en `--bg`.

**Architecture :** un mod (plugin avec module TypeScript) dans dotfiles, déployé par chezmoi dans
`~/.claude/mods/relais/`, chargé pour l'essai par `--plugin-dir` seulement. Une petite machine à
états sur `turn.complete` : veille → écriture de l'état → effacement (`/clear`) → reprise → veille.
L'état du sujet vit dans une section « État » en tête du plan du sujet ; deux consignes du
`CLAUDE.md` du dépôt essayé disent de l'écrire à chaque rendu de main et de la relire à la reprise.

**Tech Stack :** API des mods de Claude Code 2.1.346 (`on`, `$.session.usage`, `$.prompt.submit`,
`$.command.run`, `$.command.register`, `$.clock.after`, `$.ui.status`, `$.ui.toast`),
`claude plugin validate`, `claude plugin test` (`claude-code/testing`), chezmoi.

**Spec :** `docs/plans/2026-12-12-facons-de-travailler-etude.md` (page :
https://claude.ai/artifact/AZM1NzpvLoDht4yYM5MP3T), sections « Passation automatique (le relais) »,
« Phases » (0) et « À vérifier ».

## État

- Prochain pas : relecture du plan par Gabriel (PR docs, retouches de la relecture faites), puis tâche 1.
- Décidé avec Gabriel : approche 1 ; relais = mod dans dotfiles, seuil 200 k ; état en tête du plan ;
  essai sur une vraie session longue, interactif puis `--bg` ; les trois pièges couverts dès la v1 ;
  l'essai du mod se fait sur la machine perso (même compte Claude qu'au bureau, 12/12).
- Décidé sans Gabriel (à revoir s'il le veut) : voir « Choix faits dans ce plan ».
- Blocages : aucun.

## Où se fait quoi

| Étape | Où | Qui |
|---|---|---|
| Vérifier que l'organisation autorise les mods (tâche 1) | machine perso : le compte Claude est le même qu'au bureau | la session d'implémentation |
| Le mod, ses tests, son déploiement (tâches 2 à 5) | machine perso, dans dotfiles | la session d'implémentation |
| Section d'état et consignes dans le dépôt essayé (tâche 6) | machine perso, dépôt choisi par Gabriel | la session d'implémentation, PR dans ce dépôt |
| Essai interactif puis `--bg` (tâches 7 et 8) | machine perso | Gabriel lance et suit la session ; la session d'implémentation prépare les commandes et note les résultats |
| Section d'état et les deux consignes dans le plan par phases de l'équipe | **bureau** : seule étape qui dépend du dépôt d'équipe | Gabriel, ou une session qu'il lance au bureau, la première fois qu'il y travaille sur un sujet long après la phase 0 ; texte à reprendre de la tâche 6 |
| Refaire la sonde de la tâche 1 (étapes 1 à 3) avant le premier usage du mod au bureau | **bureau** : le même compte ne prouve pas la même politique, des réglages gérés peuvent être propres à la machine | la session qu'il lance au bureau |

Le mod arrive au bureau par chezmoi comme le reste de `~/.claude` (rien de propre au bureau
dedans) ; il ne s'y charge que si Gabriel le lance avec `--plugin-dir`, comme ici.

## Choix faits dans ce plan (à valider par Gabriel)

- **Chargé par `--plugin-dir` seulement pendant la phase 0**, pas pour toutes les sessions : un mod
  qui lance `/clear` tout seul ne doit toucher que les sessions d'essai. L'activation pour toutes
  les sessions est une décision de Gabriel après l'essai (tâche 9).
- **Seuil effectif = max(seuil, base + marge)**, seuil 200 000 et marge 40 000 par défaut, réglables
  (`userConfig`). La base est le contexte à la fin du premier tour après un démarrage, un `/clear`
  ou une reprise, ou au moment d'un relais annulé : après une annulation, le relais suivant attend
  donc la marge entière. C'est la parade au premier piège (seuil sous la base). Le seuil du relais
  est un réglage du mod, distinct de `sessionMaxContext` (`.chezmoidata/claude.yaml`, 200 000 depuis
  dotfiles#89, qui sert au hook `session-age.py` et au chef) : même valeur aujourd'hui, usage
  différent.
- **La session nomme son plan** : la demande d'écriture se termine par une ligne `PLAN: <chemin>`,
  que le mod remet dans « on reprend ». Sans cette ligne, pas de `/clear` : le relais est annulé et
  le dit, plutôt que de perdre le contexte.
- **Pas de commit demandé** à l'écriture de l'état : le fichier sur disque survit au `/clear`, et au
  bureau un commit demanderait un accord.
- **Les messages tapés pendant le relais** sont ajoutés à la fin de « on reprend », dans le même
  envoi, au lieu d'être renvoyés à part : un tour de moins, même effet. Si le relais s'annule, ils
  sont renvoyés tels quels. « On reprend » et ces renvois partent comme des messages de Gabriel
  (`asUser: true`), puisqu'ils portent ses mots.
- **Une commande `/relais`** lance le relais tout de suite, sans attendre le seuil : elle rend
  l'essai faisable en quelques minutes et sert de secours.
- **Le filet** (auto-compaction au-delà du seuil) passe par `--autocompact 300000` sur la ligne de
  commande de l'essai, pas par un réglage global ; à reprendre avec l'activation globale.

## Global Constraints

- Claude Code 2.1.346 ; aucune dépendance npm : le module n'a que `$`.
- Mod nommé `relais`, `version` `0.1.0`, source `dot_claude/mods/relais/`, cible
  `~/.claude/mods/relais/` (le dossier `.claude-plugin` s'écrit `dot_claude-plugin` dans la source).
- Textes envoyés à Claude et affichés à Gabriel en français ; commentaires du code en français ;
  messages de commit en anglais, une ligne.
- Seuil par défaut `200000`, marge par défaut `40000`, filet `--autocompact 300000`.
- Ne pas toucher `.chezmoidata/claude.yaml`, ni rien du setup du chef (phase 4).
- Rendu au bureau inchangé sauf les fichiers du mod : `chezmoi diff` sur la machine perso et
  `chezmoi --override-data '{"work":true,"headless":false}' managed | grep mods` pour le profil
  bureau.
- Les tests se lancent sur la cible déployée (`chezmoi apply ~/.claude/mods/relais` puis
  `claude plugin test ~/.claude/mods/relais`), la source n'ayant pas le nom `.claude-plugin`.
- `claude plugin validate` réussi veut dire : code de sortie 0, aucun `✘` sur le manifeste ni sur
  le module, aucune erreur TypeScript (tests compris). Les avertissements de l'annuaire de plugins
  (README, icône manquants) sont ignorés : le mod n'est pas publié.
- Harnais de test (`claude-code/testing`, vérifié sur une maquette à la relecture) : `mock.clock(on)`
  puis `advance` pour faire partir les `$.clock.after` ; des hooks de remplacement qui enregistrent
  les appels à `ui.status`, `ui.toast`, `command.run` et `prompt.submit` et répondent `{ value: … }`
  (forme des appels sur `$`) ; `session.usage` répondu par
  `{ value: { startedAt, context: { tokens, window }, rateLimits: [] } }` ; côté hook,
  `turn.complete` et `prompt.submit` rendent `{ text }`. Lever `turn.complete`, `session.end` ou
  `session.compact` depuis un test demande aussi un hook de remplacement sous le mod (réponses
  `{ text }`, `{ sessionId }`, `{ skip }`), sans quoi « no implementation ». Un `$.prompt.submit` de
  test arrive sans `origin` : les tests du garde la passent explicitement
  (`{ text, origin: { kind: 'composer' } } as any`). L'étape et la base sont des variables de
  module, non observables : les tests ne regardent que ce qui sort (envois, commandes, toasts,
  statut). Le module repart neuf à chaque test.

## Review Focus

1. **Un tour de sous-agent** (`e.agentId` défini) ne déclenche, ne fait avancer ni n'annule le
   relais, à aucune étape : seuls les tours de la boucle principale comptent.
2. **Gabriel interrompt** (Échap, `e.isAborted`) pendant l'écriture de l'état : pas de `/clear`,
   retour en veille, un toast le dit.
3. **Une base déjà au-dessus du seuil** après une reprise (plan et règles lourds) : pas de relais en
   boucle, le suivant attend base + marge.
4. **Un `/clear` ou un `/compact` tapé par Gabriel** : la base repart à zéro (mesurée au tour
   suivant), le relais ne part pas sur une base périmée.
5. **Une compaction de sous-agent ou un pré-calcul de compaction** (`session.compact` avec
   `e.agentId`, ou `trigger: 'precompute'`) ne touche pas la base.
6. **Un rechargement du mod en plein relais** (`chezmoi apply` pendant l'essai) : le module repart
   en veille ; les messages gardés sont perdus. Accepté pour la v1, dit dans le bilan s'il arrive.

---

### Tâche 1 : les mods sont-ils autorisés pour ce compte ?

Indices déjà vus (12/12) : `~/.claude/policy-limits.json` n'interdit rien sur les plugins ni les
mods ; des mods de plugins (`cc-plugin-easel`, `plugin-authoring`) tournent déjà
dans les sessions. Reste à charger un mod à nous.

**Files :** aucun dans le dépôt ; une sonde jetable dans `$CLAUDE_JOB_DIR/tmp/sonde/` (ou
`mktemp -d`).

- [ ] **Étape 1 : écrire la sonde** : `.claude-plugin/plugin.json` (`name` `sonde`),
  `hooks/hooks.json` (`{ "modules": ["./register.ts"] }`), `hooks/register.ts` qui, à
  `session.start`, appelle `$.ui.toast('sonde chargée')` et enregistre une commande `/sonde`
  répondant `{ text: 'sonde ok' }`.
- [ ] **Étape 2 : `claude plugin validate <sonde>`** : attendu, réussi au sens des contraintes
  globales.
- [ ] **Étape 3 : `claude -p --plugin-dir <sonde> --debug "/sonde"`** : attendu, la sortie contient
  `sonde ok`, et le journal de débogage ne contient aucune ligne de refus par une politique
  d'organisation.
- [ ] **Étape 4 : conclure** : autorisé → tâche 2. Refusé → s'arrêter, noter la raison exacte dans
  la section « État » et ouvrir un point pour Gabriel ; le repli de l'étude (le hook `session-age.py`
  prévient, Gabriel tape `/clear` puis « on reprend ») devient le plan.
- [ ] **Étape 5 : supprimer la sonde.**

### Tâche 2 : squelette du mod, déployé et validé

**Files :**
- Create: `dot_claude/mods/relais/dot_claude-plugin/plugin.json`
- Create: `dot_claude/mods/relais/hooks/hooks.json`
- Create: `dot_claude/mods/relais/hooks/register.ts`
- Modify: `CLAUDE.md` (une puce dans « Layout notes »)

**Interfaces :**
- Produces : `plugin.json` avec `userConfig` `seuil` (nombre, défaut `200000`) et `marge` (nombre,
  défaut `40000`), lus dans `options` de `register`. `register.ts` exporte
  `export const register: Register = (on, options) => { … }`.

- [ ] **Étape 1 : écrire les trois fichiers**, `register.ts` réduit à un `session.start` qui ne fait
  que `next(e)`.
- [ ] **Étape 2 : `chezmoi diff`** : attendu, seulement les trois fichiers sous
  `~/.claude/mods/relais/` ; puis `chezmoi apply ~/.claude/mods/relais`.
- [ ] **Étape 3 : `claude plugin validate ~/.claude/mods/relais`** : attendu, réussi au sens des
  contraintes globales, et `userConfig` lu avec ses deux champs.
- [ ] **Étape 4 : profil bureau** : `chezmoi --override-data '{"work":true,"headless":false}'
  managed | grep mods/relais` liste les mêmes fichiers (le mod est commun aux machines).
- [ ] **Étape 5 : note dans `CLAUDE.md`** (Layout notes) : où vit le mod, qu'il se charge par
  `claude --plugin-dir ~/.claude/mods/relais` pendant la phase 0, que ses tests se lancent sur la
  cible, et un renvoi vers ce plan.
- [ ] **Étape 6 : commit** `feat(claude): relais mod skeleton`.

### Tâche 3 : déclenchement et seuil (piège 1)

**Files :**
- Modify: `dot_claude/mods/relais/hooks/register.ts`
- Create: `dot_claude/mods/relais/hooks/register.test.ts`

**Interfaces :**
- Produces, dans `register.ts` :
  - `type Etape = 'veille' | 'ecriture' | 'effacement' | 'reprise'`, et la base, variables de
    module (pas `$.state` : elles doivent survivre au `/clear`, qui change d'id de session sans
    recharger le module) ;
  - `contexte($): Promise<number | undefined>` = `(await $.session.usage()).context.tokens`
    (optionnel dans les types : un tour sans valeur est ignoré, ni base ni déclenchement) ;
  - `seuilEffectif(seuil: number, marge: number, base: number | undefined): number` =
    `max(seuil, (base ?? 0) + marge)` ;
  - `ECRITURE(tokens: number): string`, le texte exact ci-dessous.
- Texte exact de `ECRITURE` :
  « Relais : le contexte a atteint {tokens} tokens. Mets à jour la section « État » en tête du plan
  du sujet, dix lignes au plus : ce qui est acquis et vérifié, ce qui a échoué, les décisions prises
  en conversation, les blocages, le prochain pas exact. Sans plan pour ce sujet, crée-le dans
  `docs/plans/` du dépôt. Ne fais rien d'autre, puis termine ta réponse par une ligne
  `PLAN: <chemin absolu du plan>`. »

- [ ] **Étape 1 : tests qui échouent**, dans `register.test.ts`, avec le harnais décrit dans les
  contraintes globales (chaque `turn.complete` est suivi d'un `advance` de l'horloge) :
  - `premier tour : mesure la base sans relais` : un `turn.complete` à 150 000 → aucun
    `prompt.submit`.
  - `au-delà du seuil : demande l'écriture` : base 30 000, puis un tour à 200 000 → un
    `prompt.submit` dont le texte est `ECRITURE(200000)`, et `ui.status` appelé avec
    « relais : écriture de l'état ».
  - `base au-dessus du seuil : attend base + marge` : base 210 000 (premier tour), tour à 240 000
    → rien ; tour à 250 000 → `ECRITURE(250000)`.
  - `tour de sous-agent ignoré` : base 30 000, `agentId: 'x'` à 500 000 → rien ; puis un tour
    principal à 199 000 → rien (la base n'a pas été prise sur le sous-agent).
  - `tour sans taille de contexte ignoré` : `context.tokens` absent au premier tour → rien ; tour
    suivant à 190 000 → rien (il devient la base) ; tour à 230 000 → `ECRITURE(230000)`.
  - `/clear de Gabriel : la base repart` : base 30 000, `session.end` avec `reason: 'clear'`,
    premier tour suivant à 190 000 → rien (nouvelle base), tour à 231 000 → `ECRITURE(231000)`.
  - `/resume : la base repart aussi` : même scénario avec `session.end` `reason: 'resume'`.
  - `/compact de Gabriel : la base repart` : même scénario avec `session.compact`
    `trigger: 'manual'` à la place du `session.end`.
  - `compaction de sous-agent ou pré-calcul : base gardée` : base 30 000, `session.compact` avec
    `agentId: 'x'`, puis avec `trigger: 'precompute'` ; tour à 200 000 → `ECRITURE(200000)`.
  - `tour interrompu, en erreur ou refusé en veille : ignoré` : base 30 000, tour à 250 000 avec
    `isAborted: true` → rien ; même chose avec `reason: 'error'`, puis avec `refusal` ; tour normal
    à 250 000 → `ECRITURE(250000)`.
- [ ] **Étape 2 : `chezmoi apply ~/.claude/mods/relais && claude plugin test ~/.claude/mods/relais`**
  : attendu, les tests qui attendent un envoi échouent (aucun hook `turn.complete`).
- [ ] **Étape 3 : implémenter** le hook `turn.complete` : ignorer `e.agentId` à toutes les étapes.
  En veille, un tour `isAborted`, `reason: 'error'` ou `refusal` ne compte pas (ni base ni
  déclenchement : un Échap au-delà du seuil ne doit pas lancer l'écriture en travers du message
  suivant de Gabriel) ; `tokens = await contexte($)`, `undefined` → rien ; base absente → la prendre ; sinon si
  `tokens >= seuilEffectif(...)` → étape `ecriture`, `$.ui.status('relais : écriture de l\'état')`,
  et `$.prompt.submit({ text: ECRITURE(tokens) })` dans `$.clock.after(0, …)` (rien depuis le hook
  lui-même). Remettre la base à `undefined` sur `session.end` de toute raison sauf `unload` (un
  `/clear`, mais aussi un `/resume` qui amène une autre conversation) et sur
  `session.compact` sans `agentId` et dont le `trigger` n'est pas `'precompute'`.
- [ ] **Étape 4 : relancer les tests** : attendu, tous passent.
- [ ] **Étape 5 : commit** `feat(claude): relais triggers past threshold`.

### Tâche 4 : écriture, `/clear`, reprise (piège 2)

**Files :**
- Modify: `dot_claude/mods/relais/hooks/register.ts`
- Modify: `dot_claude/mods/relais/hooks/register.test.ts`

**Interfaces :**
- Consumes : `Etape`, `ECRITURE` (tâche 3).
- Produces : `planDe(reponse: string): string | undefined` (dernière ligne `^PLAN: (.+)$` de
  `e.answer`, espaces retirés) ; `annuler($, raison: string, tokens: number | undefined)` : étape
  `veille`, base = `tokens` (le relais suivant attend la marge entière ; `undefined` la fait
  reprendre au tour suivant), `$.ui.status(undefined)`, toast `relais annulé : {raison}`, et, si
  des messages sont gardés, `$.prompt.submit({ text: gardes.join('\n\n'), asUser: true })` dans
  `$.clock.after(0, …)`, puis `gardes` vidé ; `REPRISE(plan: string, gardes: string[]): string`, texte exact :
  « On reprend après un relais. Relis la section « État » de {plan}, puis le reste du plan si
  besoin, annonce en une ligne le pas que tu reprends, et continue. »
  suivi, si `gardes` n'est pas vide, de deux sauts de ligne, « Message de Gabriel arrivé pendant
  le relais : » et les messages séparés par une ligne vide.

- [ ] **Étape 1 : tests qui échouent** :
  - `écriture faite : /clear puis reprise` : en `ecriture`, un `turn.complete` dont la réponse finit
    par `PLAN: /x/docs/plans/a.md` → un `command.run` `clear`, puis un `prompt.submit` égal à
    `REPRISE('/x/docs/plans/a.md', [])`, dans cet ordre, aucun pendant le hook lui-même.
  - `reprise envoyée comme message de Gabriel` : le `prompt.submit` de `REPRISE` a `asUser: true`.
  - `pas de ligne PLAN : relais annulé` : réponse sans `PLAN:` → aucun `command.run`, un toast
    « relais annulé : la session n'a pas nommé son plan ».
  - `réponse en erreur ou refusée : relais annulé` : `reason: 'error'`, puis (autre test) une
    réponse avec `refusal`, `answer` vide → aucun `command.run`, même toast.
  - `interruption pendant l'écriture : relais annulé` : `isAborted: true` → aucun `command.run`,
    toast « relais annulé : interrompu ».
  - `après une annulation : pas de nouvelle demande avant la marge` : annulation à 210 000, tour à
    240 000 → aucun `prompt.submit` ; tour à 250 000 → `ECRITURE(250000)`.
  - `/clear de Gabriel pendant l'écriture : relais annulé` : en `ecriture`, `session.end`
    `reason: 'clear'` → toast « relais annulé : conversation effacée ». Avec l'option `seuil` à
    50 000 : tour à 60 000 → rien (nouvelle base, pas un déclenchement), tour à 99 000 → rien,
    tour à 100 000 → `ECRITURE(100000)`. En `effacement`, le même `session.end` (le `/clear` du
    mod) n'annule rien.
  - `/clear impossible : relais annulé` : le hook de remplacement de `command.run` rejette ; un
    message gardé avant → toast « relais annulé : /clear impossible », le message rendu
    (`asUser: true`), aucun `REPRISE` ; un `prompt.submit` tapé ensuite passe (le garde ne retient
    plus rien).
  - `fin de session d'une autre raison pendant l'écriture` : `session.end` `reason: 'resume'` →
    toast « relais annulé : session terminée ».
  - `/compact de Gabriel pendant l'écriture : relais annulé` : en `ecriture`, `session.compact`
    `trigger: 'manual'` → aucun `command.run`, toast « relais annulé : conversation compactée ».
  - `sous-agent pendant l'écriture : ignoré` : en `ecriture`, un `turn.complete` avec
    `agentId: 'x'` et sans ligne `PLAN:` → aucun toast ; puis le tour principal avec
    `PLAN: /x/a.md` → `command.run` `clear`.
  - `après la reprise : nouvelle base` : en `reprise`, tour à 60 000 → `ui.status(undefined)` ;
    tour à 99 000 → rien ; tour à 200 000 → `ECRITURE(200000)`.
  - `sous-agent pendant la reprise : ignoré` : option `seuil` à 50 000 ; en `reprise`,
    `agentId: 'x'` à 20 000, puis le tour principal à 60 000 ; tour à 80 000 → rien (base 60 000,
    pas 20 000) ; tour à 100 000 → `ECRITURE(100000)`.
  - `reprise sans taille de contexte` : en `reprise`, tour sans `tokens` → `ui.status(undefined)`,
    retour en veille ; le tour suivant à 70 000 devient la base.
- [ ] **Étape 2 : lancer les tests** : attendu, les nouveaux tests échouent.
- [ ] **Étape 3 : implémenter** les étapes `ecriture` → `effacement` → `reprise` : en `ecriture`,
  au tour principal qui porte une ligne `PLAN:`, l'étape passe à `effacement` dans le hook même,
  puis dans `$.clock.after(0, …)`, `await $.command.run({ command: 'clear' })`, étape `reprise`,
  base à `undefined`, puis `$.prompt.submit({ text: REPRISE(plan, gardes), asUser: true })` et vider
  `gardes`. Ce bloc est dans un `try/catch` : un rejet de `command.run` ou de l'envoi de `REPRISE`
  appelle `annuler($, '/clear impossible', undefined)`, sans quoi l'étape resterait en
  `effacement` et le garde retiendrait tout. Annulation par `annuler` sur : pas de ligne `PLAN:`, `isAborted`, `reason: 'error'`,
  `refusal`, et `session.end` (hors `reason: 'unload'` ; raison « conversation effacée » pour
  `clear`, « session terminée » pour les autres) ou `session.compact` manuel (« conversation
  compactée ») tant que l'étape est `ecriture`. En `reprise`, le premier tour principal pose
  base = `tokens` (`undefined` si absent : le tour suivant la prendra), appelle
  `$.ui.status(undefined)` et repasse en veille. Un `$.ui.status` par étape.
- [ ] **Étape 4 : relancer les tests** : attendu, tous passent.
- [ ] **Étape 5 : commit** `feat(claude): relais writes state, clears and resumes`.

### Tâche 5 : messages tapés pendant le relais (piège 3) et commande `/relais`

**Files :**
- Modify: `dot_claude/mods/relais/hooks/register.ts`
- Modify: `dot_claude/mods/relais/hooks/register.test.ts`

**Interfaces :**
- Consumes : `gardes: string[]` et `REPRISE` (tâche 4).
- Produces : commande `/relais`, description « Lance le relais maintenant ».

- [ ] **Étape 1 : tests qui échouent** :
  - `message tapé pendant l'écriture : gardé puis joint à la reprise` : en `ecriture`, un
    `prompt.submit` avec `origin.kind === 'composer'` « et les tests ? » n'est pas transmis (pas de
    `next`), un toast « message gardé, envoyé après le relais » ; la reprise envoie
    `REPRISE(plan, ['et les tests ?'])`.
  - `message tapé pendant l'effacement : gardé aussi` : même chose en `effacement`.
  - `message gardé puis relais annulé : message rendu` : « et les tests ? » gardé, puis un
    `turn.complete` avec `isAborted: true` → un `prompt.submit` « et les tests ? » avec
    `asUser: true`.
  - `message venu du téléphone ou du web : gardé aussi` : même chose avec `origin.kind === 'bridge'`.
  - `seuls les messages tapés sont gardés` : en `ecriture`, un `prompt.submit` d'une autre origine
    (le mod lui-même, `peer`, `channel`, `unclassified`, une notification) ou portant une commande
    (`e.command`) passe.
  - `/relais sans taille de contexte : refusé` : `context.tokens` absent → aucun `prompt.submit`,
    toast « relais impossible : taille du contexte inconnue, réessaie après un tour ».
  - `/relais en veille : écriture tout de suite` : la commande (contexte à 50 000, sous le seuil),
    puis `advance` → `ECRITURE(50000)`, sans attendre de tour.
  - `/relais pendant un relais : sans effet` : en `ecriture`, la commande n'envoie rien.
- [ ] **Étape 2 : lancer les tests** : attendu, les nouveaux tests échouent.
- [ ] **Étape 3 : implémenter** un hook `prompt.submit` qui garde le texte (réponse
  `{ drop: 'gardé pour après le relais' }`, sans `next`) seulement quand l'étape est `ecriture` ou
  `effacement`, que `e.origin?.kind` vaut `'composer'` ou `'bridge'` (les deux sont tapés par
  Gabriel) et que `e.command` est absent, et la commande (`$.command.register` à `session.start`, réponse par un hook `command.run`) qui, en
  veille, passe en `ecriture` et soumet `ECRITURE(tokens)` par `$.clock.after(0, …)`, la session
  étant au repos quand une commande tourne ; `tokens` absent → toast de refus, reste en veille.
- [ ] **Étape 4 : relancer tous les tests, puis `claude plugin validate ~/.claude/mods/relais`** :
  attendu, tous les tests passent, validation réussie au sens des contraintes globales.
- [ ] **Étape 5 : relecture indépendante** du mod (sous-agent qui n'a pas écrit le code, avec ce
  plan et l'étude, pas les conclusions de l'implémenteur) ; corrections en commits séparés.
- [ ] **Étape 6 : commit** `feat(claude): relais holds messages typed mid-relay, adds /relais`,
  puis PR en brouillon dans dotfiles.

### Tâche 6 : section d'état et consignes dans le dépôt essayé

Le dépôt et le sujet de l'essai sont choisis par Gabriel (point ouvert à la fin de la tâche 5) : un
vrai sujet long qu'il compte mener de toute façon.

**Files (dans le dépôt essayé) :**
- Modify: `docs/plans/<sujet>.md` (section « État » en tête, juste après le titre et l'objectif)
- Modify: `CLAUDE.md` (deux consignes)

- [ ] **Étape 1 : section « État »** en tête du plan, au format de la section « État » de ce plan :
  prochain pas exact, décisions prises en conversation, blocages, acquis vérifié, échecs ; dix
  lignes au plus ; on retire ce qui est fait.
- [ ] **Étape 2 : les deux consignes**, texte exact à ajouter au `CLAUDE.md` du dépôt :
  « - Le plan du sujet (`docs/plans/<sujet>.md`) commence par une section « État » (dix lignes au
  plus : prochain pas exact, décisions prises en conversation, blocages, acquis vérifié, échecs).
  Mets-la à jour chaque fois que tu rends la main, pas seulement en fin d'étape : si la
  conversation était effacée maintenant, rien ne doit se perdre.
  - À la reprise (après un `/clear`, un « on reprend » ou dans une session neuve), relis la section
  « État » du plan avant toute autre chose et annonce le pas que tu reprends. »
- [ ] **Étape 3 : PR dans le dépôt essayé** (docs seulement), relue par un sous-agent.
- [ ] **Étape 4 : copier les deux consignes** dans la section « Où se fait quoi » de ce plan
  (ligne bureau) si le texte a changé à la relecture, pour que l'étape du bureau reprenne le bon.

### Tâche 7 : essai interactif

Gabriel lance la session lui-même ; la session d'implémentation lui donne la commande (fish) et
note les résultats dans la section « État ».

- [ ] **Étape 1 : commande d'essai**, depuis le worktree du sujet :
  `claude --plugin-dir ~/.claude/mods/relais --autocompact 300000 -n <sujet>`.
- [ ] **Étape 2 : relais forcé** : Gabriel tape `/relais` après quelques échanges. Attendu : la
  session écrit l'état et finit par `PLAN: …` ; `/clear` part tout seul ; « on reprend » est envoyé ;
  la session relit l'état et annonce le bon pas.
- [ ] **Étape 3 : message pendant le relais** : pendant l'écriture, Gabriel tape une ligne ; attendu,
  le toast, puis la ligne jointe à « on reprend ».
- [ ] **Étape 4 : `/relais` après la reprise** : attendu, la commande existe encore après le
  `/clear` (aucun `session.start` ne la réenregistre) ; si elle a disparu, la noter et la
  réenregistrer à la reprise.
- [ ] **Étape 5 : relais naturel** : la session de travail continue jusqu'à ~200 k ; attendu, le
  relais part seul une fois, sans boucle, avant toute auto-compaction.
- [ ] **Étape 6 : noter** pour chaque attendu : vu ou non, avec le contexte avant et après (status
  line), et ce que Gabriel a ressenti de la reprise (manquait-il quelque chose dans l'état ?).
  Corrections du mod en commits séparés sur la même PR.

### Tâche 8 : essai en `--bg`

- [ ] **Étape 1 : commande d'essai** :
  `claude --bg --plugin-dir ~/.claude/mods/relais --autocompact 300000 -n <sujet> "<tâche>"`, suivie
  dans `claude agents`.
- [ ] **Étape 2 : relais forcé** : Gabriel envoie `/relais` depuis `claude agents` (réponse sans
  ouvrir la session). Attendu : même enchaînement qu'à la tâche 7, visible dans `claude logs`.
  Pendant l'écriture, Gabriel répond une ligne depuis `claude agents` : noter l'origine que le mod
  voit (`e.origin.kind`, par un `$.ui.status` ou le journal de débogage) et si la ligne a été
  gardée ; si cette origine n'est ni `composer` ni `bridge`, l'ajouter au garde.
- [ ] **Étape 3 : si `/clear` ou l'envoi échoue sans terminal attaché** (le `$.session.load`
  équivalent est refusé « outside the terminal » d'après les types ; `$.command.run` n'en dit rien) :
  noter le message exact, essayer une fois avec `claude attach`, et rapporter ; pas de contournement
  dans la phase 0.
- [ ] **Étape 4 : permission en attente** : noter si l'écriture de l'état reste bloquée sur une
  demande de permission (le mod n'a pas de délai : l'étape `ecriture` attend tant que personne ne
  répond).
- [ ] **Étape 5 : noter** aussi si une réponse dans `claude agents` suffit à une conversation de
  conception ou s'il a fallu `attach` (question de l'étude).

### Tâche 9 : bilan et suite

- [ ] **Étape 1 : bilan** dans ce plan (section « Résultats de l'essai ») : ce qui a marché, ce qui
  n'a pas marché, réponses aux questions « À vérifier » de l'étude touchées par la phase 0 (mods
  autorisés, `$.command.run`/`$.prompt.submit` tels que décrits, relais en `--bg`, réponse dans
  `claude agents`).
- [ ] **Étape 2 : point de décision pour Gabriel** : activer le relais pour toutes les sessions
  (`CLAUDE_CODE_PLUGIN_DIRS` dans le bloc `env` de `settings.json`, avec le filet
  d'auto-compaction en réglage global), le garder en `--plugin-dir`, ou le reprendre. Ce choix et la
  consigne d'état dans les règles perso (phase 2 de l'étude) ne se font pas sans sa réponse.
- [ ] **Étape 3 : PR prête** une fois la relecture passée et les essais notés ; « à tester » dit
  dans le rapport final.
