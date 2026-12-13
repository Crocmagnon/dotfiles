# Sessions jetables : plan d'implémentation

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal :** l'état du travail toujours dans un `state.md` (non versionné depuis la révision du
13/12, voir la spec), les décisions durables en ADR,
et un relais qui vide la conversation au seuil sans attendre Gabriel.

**Architecture :** deux livrables indépendants dans ce dépôt chezmoi : le mod `relais` allégé
(TypeScript, `dot_claude/mods/relais/`) et les règles perso (`gabriel-workflow.md.tmpl`) avec le
gitignore global. Puis déploiement et essai réel par Gabriel.

**Tech Stack :** mod Claude Code (module de hooks TypeScript, tests `claude-code/testing`),
templates chezmoi, Markdown.

**Spec :** `docs/plans/2026-12-13-sessions-jetables-design.md` (approuvée le 13/12/2026).

## Contraintes globales

- Branche `sessions-jetables` partie de `origin/main` à jour ; PR sur GitHub ; Gabriel fusionne
  (dotfiles n'est pas un dépôt à fusion automatique).
- Messages de commit en anglais, une ligne ; commentaires dans les fichiers en français.
- Les textes envoyés au modèle et les règles restent en anglais.
- Seuil par défaut `200000`, marge `40_000`, `autoCompactWindow: 300000` inchangé.
- Prompt de reprise exact : `let's resume (previous conversation: <id>)`, `<id>` étant l'id de la
  conversation **avant** le `/clear`.
- Rendu des règles vérifié pour les deux profils (`work` true et false) ; rien d'autre ne doit
  changer dans le rendu `work`.
- Pas de `chezmoi apply` avant la tâche 3.

## Points de vigilance de la relecture

1. **Id lu après le `/clear`** : la reprise donnerait l'id de la nouvelle conversation. Attendu :
   l'id d'avant. Test « reprise : id d'avant le /clear » (tâche 1).
2. **Message tapé pendant le `/clear`** : perdu ou envoyé deux fois. Attendu : envoyé une fois,
   après « let's resume ». Tests de la tâche 1.
3. **Base déjà au-dessus du seuil après la reprise** : boucle de relais. Attendu : nouvelle base,
   pas de relais. Test « base au-dessus du seuil : pas de boucle ».
4. **Tour interrompu (Échap, erreur, refus) au-dessus du seuil** : `state.md` peut être périmé.
   Attendu : pas de `/clear`. Test « tour interrompu au-dessus du seuil : pas de /clear ».
5. **Règle de reprise rendue différemment au bureau** : la section « Relay » est commune ; une
   garde mal placée la ferait disparaître d'un profil. Vérification de rendu (tâche 2).

---

### Task 1: mod `relais` allégé

**Files :**
- Modify : `dot_claude/mods/relais/hooks/register.ts` (réécrit)
- Modify : `dot_claude/mods/relais/hooks/register.test.ts` (réécrit)
- Modify : `dot_claude/mods/relais/dot_claude-plugin/plugin.json`
- Modify : `CLAUDE.md` (note de layout `dot_claude/mods/relais/`)
- Modify : `docs/plans/2026-12-12-relais-phase0.md` (une ligne en tête)

**Interfaces :**
- Produces : le mod n'expose rien à la tâche 2 ; il envoie `let's resume (previous conversation:
  <id>)` comme message de l'utilisateur, que la règle « Relay » (tâche 2) reconnaît.

Comportement (spec, « Mod relais, allégé ») : état par session dans une variable du module,
`{ phase: 'armed' | 'clearing' | 'resumed', base?: number, held?: Held[] }`. À `turn.complete`
de la session principale (`e.agentId` absent) : premier tour ou tour après reprise → nouvelle base ;
`e.reason === 'answer'` et `tokens >= max(seuil, base + 40 000)` en `armed` → lire
`$.session.id()`, passer en `clearing`, `/clear`, puis `prompt.submit` du prompt de reprise
(`asUser: true`), puis renvoi des messages retenus. `prompt.submit` en `clearing` : message
retenu (`drop`), sauf les prompts du mod lui-même, du SDK et les commandes. Échec du `/clear` :
`armed` avec la même base, toast, messages retenus renvoyés. Les messages retenus gardent leur
origine comme aujourd'hui (`resend`). Pas de `session.start`, pas de `command.run`.

Toasts (préfixe `relay: `) : `base <n>, relay from <m>` ; `clearing at <n> (threshold <m>)` ;
`resumed, new base <n>, relay from <m>` ; `/clear failed: <message>` ; `context size unknown,
turn skipped`.

- [x] **Étape 1 : branche à jour**

Run : `git fetch && git switch -c sessions-jetables origin/main && git branch --show-current`
Expected : `sessions-jetables`. Si les deux fichiers de spec et de plan sont non suivis dans
`main`, ils suivent dans la branche.

- [x] **Étape 2 : réécrire les tests**

Garder `harness` (sans `ready`), avec `session.id` qui renvoie `'sess-1'` avant
tout `/clear` et `'sess-2'` après. Constante `RESUME = "let's resume (previous conversation: sess-1)"`.
Tests, chacun avec ses assertions :

- `sous le seuil : rien` : tours à 30 000 puis 199 000 → `ran` vide.
- `au seuil : /clear puis reprise, sans attendre` : 30 000 puis 200 000 → `ran == ['clear']`,
  `sent` contient `RESUME` une fois avec `asUser: true`, et `clear` précède l'envoi.
- `reprise : id d'avant le /clear` : `RESUME` contient `sess-1`, jamais `sess-2`.
- `message tapé pendant le /clear : renvoyé une fois après la reprise` : `clearGate` retenu,
  `typed('hello')` → résultat `drop` ; après déblocage, `sent` = `[RESUME, 'hello']` dans cet
  ordre, `hello` en `asUser: true`, une seule fois.
- `message d'un pair pendant le /clear : renvoyé sous le nom du mod` : origine `peer` → renvoyé
  avec le préfixe `(held during the relay, sent by peer) `, `asUser: false`.
- `prompt du mod, du SDK ou commande pendant le /clear : passent`.
- `/clear qui échoue : retour en armé` : `failClear` → toast `relay: /clear failed: boom`, pas de
  `RESUME`, messages retenus renvoyés ; un tour suivant au-dessus du seuil relance un `/clear`.
- `tour interrompu au-dessus du seuil : pas de /clear` : un test par `reason` `'aborted'`,
  `'error'`, `'refusal'` → `ran` vide.
- `tour de sous-agent ignoré` : `agentId` présent au-dessus du seuil → `ran` vide, base inchangée.
- `base au-dessus du seuil : pas de boucle` : après une reprise, premier tour à 230 000 → nouvelle
  base 230 000, pas de `/clear` ; relais seulement à 270 000.
- `seuil réglé à 100 000 : lu dans l'option` et `seuil sous base + marge : la marge l'emporte`
  (repris de l'ancien fichier).
- `deux sessions : ne se mélangent pas` (repris).
- `taille du contexte inconnue : toast, tour ignoré, base inchangée` (repris).
- `toasts : base, relais, reprise` : les trois textes ci-dessus, dans l'ordre.
- `pas de commande /relais` : après `$.session.start`, `registered` est vide (comme le test « /relais enregistré au démarrage » de l'ancien fichier, inversé).

- [x] **Étape 3 : lancer les tests, les voir échouer**

Run : `chezmoi apply ~/.claude/mods/relais && claude plugin test ~/.claude/mods/relais`
Expected : échecs sur les nouveaux tests (l'ancien code attend un message, envoie `HANDOVER`).
`chezmoi apply` d'un mod non chargé hors des sessions est sans effet sur les sessions en cours ;
c'est la manière documentée de lancer ses tests (`CLAUDE.md`).

- [x] **Étape 4 : réécrire `register.ts`**

`export const register: Register = (on, options) => { … }` avec `on('turn.complete', …)` et
`on('prompt.submit', …)` seulement. Garder l'en-tête d'attribution (article « My agents run /clear
on their own ») et y ajouter l'article de l'épisode 2 (« A good harness makes /clear free »,
https://medium.com/@tpierrain/a-good-harness-makes-clear-free-5f22c0e01d34). Retirer `HANDOVER`,
`hardHandover`, `RESUME_HARD`, `limite`, `immediate`, `hard`, `startedAt`, les phases `writing`
et `ready`.

- [x] **Étape 5 : `plugin.json`**

`version` `0.2.0` ; `description` : « Relais automatique : à la fin d'un tour au-delà du seuil,
lance /clear puis « let's resume » avec l'id de l'ancienne conversation ; l'état est déjà dans
state.md. D'après les articles de Thomas Pierrain. » ; `userConfig` : `seuil` seul, description
sans la limite dure (« Tokens de contexte à partir desquels le relais part : max(seuil, base +
40 000). Garde-le sous la compaction automatique, vers 267 000 avec autoCompactWindow à
300 000. »).

- [x] **Étape 6 : tests au vert**

Run : `chezmoi apply ~/.claude/mods/relais && claude plugin test ~/.claude/mods/relais`
Expected : tous les tests passent.

- [x] **Étape 7 : documentation**

`CLAUDE.md`, puce `dot_claude/mods/relais/` réécrite : ce que fait le mod maintenant (au seuil,
`/clear` puis le prompt de reprise avec l'id ; retenue des messages pendant le `/clear` ; échec →
armé ; toasts ; chargé par `CLAUDE_CODE_PLUGIN_DIRS`, `autoCompactWindow` 300 000 en filet ; tests
sur la cible déployée ; dossier `dot_claude-plugin`), et que l'état vient de la règle « Relay »
(`state.md` réécrit à chaque rendu de main). Renvoyer à la spec du 13/12 et au plan de phase 0
pour l'historique. `docs/plans/2026-12-12-relais-phase0.md` : sous le titre, « > Remplacé par
`docs/plans/2026-12-13-sessions-jetables-design.md` (13/12/2026). »

- [x] **Étape 8 : commit**

```bash
git add dot_claude/mods/relais CLAUDE.md docs/plans/
git commit -m "relais: clear at the threshold without waiting, state.md is always current"
```

### Task 2: règles perso et gitignore

> Révisé le 13/12/2026, après exécution : `state.md` n'est plus versionné (la ligne du gitignore
> global reste, l'étape 4 est annulée), aucune règle ne le supprime, et une relève est `/clear`
> puis « let's resume ». Les textes des étapes 2 et 3 sont ceux d'origine ; le texte en vigueur
> est dans `gabriel-workflow.md.tmpl` et la spec.

**Files :**
- Modify : `dot_claude/rules/personal/gabriel-workflow.md.tmpl` (sections « Relay », « Workflow
  coaching », ligne « Large tasks »)
- Modify : `dot_config/git/ignore` (retirer la ligne 50 `state.md`)

**Interfaces :**
- Consumes : le prompt de reprise de la tâche 1, `let's resume (previous conversation: <id>)`.

- [x] **Étape 1 : rendu de référence**

Run : `for w in true false; do chezmoi --override-data "{\"work\":$w,\"headless\":false}" cat ~/.claude/rules/personal/gabriel-workflow.md > $SCRATCH/avant-$w.md; done` (bash ; `$SCRATCH` = répertoire scratch de la session).

- [x] **Étape 2 : section « Relay »**

Remplacer la puce actuelle par ce texte :

```markdown
## Relay

- `state.md`, at the root of the working directory, is the only state of the topic in progress.
  While a topic is in progress, the main session rewrites it before every hand-back to Gabriel,
  so that a `/clear` at any moment loses nothing; a lone question with no work in progress writes
  nothing, and subagents never write it. Short Markdown: the topic; the plan's path for a large
  task (its boxes stay there), else the steps as boxes, checked with date and commit; **Next
  step** (the real one), **Decisions**, **Blocked**; branch, worktree, PR and artifact links;
  « En cours »: each background task, what to do with its result, how to relaunch it; « Pour
  Gabriel, non lu »: waiting questions, each with what he needs to answer without the old
  conversation (context, options, your recommendation), decisions taken without him and results
  he has not seen (a long one goes to a file or an artifact, linked here).
- It is committed with the work, and deleted in the commit that hands the PR to Gabriel (review,
  merge, `à tester`), the PR or the issue carrying what remains; in reader-hub, reader-kobo and
  reader-xteink, in the last commit before the merge. A review that restarts the work recreates
  it. In a repository that is not Gabriel's (upstream contribution), it stays untracked, listed
  in `.git/info/exclude`.
- A decision that will explain later why things are as they are, or why something was not done
  (approach, rejected option, accepted trade-off or edge case), gets an ADR when it is taken:
  `docs/decisions/YYYY-MM-DD-<title>.md`, with `Date: … · Status: accepted | superseded by
  <file>`, then Context, Decision, Rejected options and why, Consequences. `state.md` points to
  it. A spec's decisions stay in the spec. In an upstream repository, the PR description holds
  them instead.
- When told "let's resume" or "on reprend" (the relay sends it after its `/clear`, with the
  previous conversation's id): read `state.md`, then the plan it names; repeat « Pour Gabriel,
  non lu » to the user, with `claude --resume <id>` when the id is given; announce in one line the
  step you resume (its Next step, not necessarily the first unchecked box) before writing
  anything; name the background tasks you wait for, handle their notifications with what
  `state.md` says, and relaunch one that never reports (you can no longer message it). Ask what
  to resume only if the topic is finished; without `state.md`, say so and ask. If the message is
  about another topic, say so instead of acting on it.
```

- [x] **Étape 3 : « Workflow coaching » et « Large tasks »**

Remplacer le paragraphe « A handoff leaves the next session nothing to rediscover. … `claude
--resume <id>` after. » par :

```markdown
A handoff costs nothing: `state.md` is already up to date. Give the fish command that starts the
next session from it, in the worktree if there is one, with `let's resume` as its first message.
The old session stays reachable: `SendMessage` while it runs, `claude --resume <id>` after.
```

Ligne « Large tasks » : après « the plan kept up to date », ajouter « (its boxes; the current
state is in `state.md`) ».

- [x] **Étape 4 : gitignore** (annulée par la révision du 13/12)

Retirer la ligne `state.md` de `dot_config/git/ignore` (et un commentaire qui ne servirait qu'à
elle). Ne pas toucher `**/state.md` dans `.chezmoiignore`.

- [x] **Étape 5 : vérifier les rendus**

Run : même boucle qu'à l'étape 1 vers `apres-$w.md`, puis `diff avant-$w.md apres-$w.md` pour
chaque profil.
Expected : pour `true` comme pour `false`, la différence se limite à la section « Relay » et au
paragraphe de relève ; pour `false` seulement, en plus, la ligne « Large tasks ». Aucune ligne
vide ajoutée ou perdue ailleurs. `chezmoi diff ~/.config/git/ignore` ne montre que la ligne
retirée.

- [x] **Étape 6 : commit**

```bash
git add dot_claude/rules/personal/gabriel-workflow.md.tmpl dot_config/git/ignore
git commit -m "rules: state.md rewritten at every hand-back, ADRs for lasting decisions"
```

- [x] **Étape 7 : PR**

Pousser la branche, ouvrir la PR (description : renvoi à la spec et au plan, ce qui a été vérifié,
l'essai à faire), label `à tester`. Relecture indépendante (sous-agent Opus, brief avec le skill
`relecture`) avant de la remettre à Gabriel.

### Task 3: déploiement et essai réel (Gabriel, après fusion)

- [x] **Étape 1 : `state.md` qui traînent** : sans objet depuis la révision du 13/12 (`state.md`
  reste dans le gitignore global).
- [ ] **Étape 2 : déployer** : `chezmoi diff` puis `chezmoi apply` ; les sessions déjà ouvertes
  gardent l'ancien mod et l'ancienne règle jusqu'à leur redémarrage.
- [ ] **Étape 3 : essai du relais**, seuil baissé par `/config` : au seuil, `/clear` sans attente,
  reprise avec l'id d'avant, « Pour Gabriel, non lu » répété.
- [ ] **Étape 4 : écriture à chaque rendu de main**, sur plusieurs tours ordinaires d'un vrai sujet.
- [ ] **Étape 5 : sous-agent et `/clear`** : sous-agent en arrière-plan qui attend une minute puis
  répond un mot convenu ; `/clear` tapé pendant l'attente, puis la même chose avec le `/clear` du
  mod. Écrire le résultat dans la spec (section « let's resume », point 4) et ajuster la règle si
  la notification se perd.
