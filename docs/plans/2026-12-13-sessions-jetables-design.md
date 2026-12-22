# Sessions jetables : l'état dans le dépôt, le relais sans attente

D'après « A good harness makes /clear free » (Thomas Pierrain, 09/08/2026, épisode 2 de « Work
smaller, ship fewer bugs with AI ») : https://medium.com/@tpierrain/a-good-harness-makes-clear-free-5f22c0e01d34

## Intention

Gabriel veut des sessions jetables : pouvoir faire `/clear` (ou laisser le relais le faire) à
n'importe quel moment sans rien perdre, et reprendre avec « let's resume » sans rien réexpliquer.
Le test de l'article : « si je vide la conversation maintenant, qu'est-ce que je perds ? » ; la
réponse attendue est « rien ».

Aujourd'hui ce test échoue : `state.md` n'est écrit qu'au seuil du relais (200 k), sur `/relais` ou
à une relève. Entre deux, l'état ne vit que dans la conversation.

Gabriel veut aussi garder durablement la trace des décisions : pourquoi une chose a été faite comme
elle l'a été, ou pourquoi elle n'a pas été faite.

## Objectifs

- L'état du travail est sur le disque à chaque fois que la session rend la main à Gabriel.
- Une seule source d'état par sujet : `state.md` à la racine du répertoire de travail
  (versionné à l'origine, plus depuis le 22/12, voir « Décisions »).
- Les décisions qui comptent au-delà du sujet sont écrites durablement, au moment où elles sont
  prises, dans `docs/decisions/`.
- « let's resume » repart du bon endroit et répète à Gabriel ce qu'il n'a pas lu.
- Le relais devient un simple `/clear` + « let's resume » au seuil, sans attendre Gabriel.

## Non-objectifs

- Les boucles où l'agent lance lui-même une session neuve par étape (épisode 3 de Pierrain).
- Un hook de commit de `state.md`.
- Vérifier que l'état écrit est juste ou que les décisions sont bonnes (l'article ne le promet pas
  non plus).

## Anti-objectifs

- Deux documents qui se contredisent sur l'état d'un sujet (`state.md` contre un `## Handoff`).
- Une décision qui n'existe que dans `state.md` et disparaît avec lui.
- Un relais qui vide la conversation alors que Gabriel n'a pas lu une question ou un résultat qui
  n'est écrit nulle part.

## Approches considérées

**Où vit l'état**

- A. Uniquement dans le plan du sujet (`docs/plans/`), `state.md` supprimé : impose un plan même
  pour une petite tâche.
- B. **Retenue, reformulée par Gabriel** : `state.md` est le plan de l'article (le
  `plans/current-work.md` de Pierrain), versionné. Petite tâche bien délimitée : `state.md` suffit.
  Grosse tâche : spec et plan superpowers, `state.md` pointe vers le plan.
- C. `state.md` seul, non versionné, réécrit à chaque rendu de main : rien de relu ni de versionné.

Révision (Gabriel, 13/12/2026) : B est gardée, mais `state.md` n'est plus supprimé à la remise de
la PR et peut arriver sur la branche cible. Supprimé à chaque remise, il laissait sans place l'état
d'après la remise (essai, nettoyage, questions non lues) et l'état entre deux phases d'un plan en
plusieurs PR. Non versionné (envisagé puis écarté le même jour), il ne suivait ni un changement de
worktree ni un changement de machine. Coûts acceptés : un `state.md` hérité du sujet précédent,
réécrit à la première écriture, et un conflit quand deux sujets avancent en parallèle dans le même
dépôt (rare, réglé en gardant la version du sujet en cours).

**Nom du fichier** : un fichier unique `state.md` plutôt qu'un fichier par sujet
(`docs/plans/<date>-<sujet>.md` + pointeur) : choix de Gabriel, « sinon on ne saura pas sur quel
plan repartir ».

**Décisions durables**

- **Retenue** : un ADR par décision, `docs/decisions/AAAA-MM-JJ-<titre>.md`.
- Écartées : un journal unique `docs/decisions.md` (conflit à chaque fusion de branches
  parallèles, qui ajoutent toutes en fin de fichier) ; les messages de commit et les PR (mal
  cherchables, et les commits sont d'une ligne).

**Relais**

- Le garder allégé en attendant le prochain message de Gabriel (pour qu'il lise la dernière
  réponse) : écarté par Gabriel, puisque tout ce qu'il doit lire est dans `state.md`.
- Supprimer le mod et faire les `/clear` à la main (épisode 2 tel quel) : écarté, on garde
  l'automatisme.
- **Retenue** : `/clear` + « let's resume » dès la fin du tour qui passe le seuil.

## Décisions (de Gabriel, 13/12/2026)

- `state.md` à la racine du répertoire de travail, versionné ; on commite aussi dans les dépôts de
  l'équipe au bureau. Il peut arriver sur la branche cible (révisé le 13/12). Révisé le 22/12 pour les
  dépôts de l'équipe, puis pour tous, voir plus bas.
- Il est réécrit à chaque rendu de main de la session principale.
- Les décisions importantes vont dans un ADR, format court, sans autre convention.
- Aucune règle ne supprime `state.md` (révisé le 13/12 : d'abord supprimé à la remise de la PR) :
  il vit autant que nécessaire, au pire vide de tout ce qui reste à faire. Révisé le 17/12 pour les
  dépôts de l'équipe au bureau : jamais de commit qui ne change que `state.md`, sauf le dernier, qui
  le retire avant que la PR quitte le brouillon quand le sujet finit avec elle ; ensuite il reste
  sur le disque, non commité, jusqu'à la fusion. Cause : un tiers à la moitié des commits de la
  branche cible ne touchaient que `state.md`, et Gabriel demandait le retrait à la main. Écarté :
  le garder non suivi, comme en upstream (un clone partagé n'aurait qu'un `state.md` pour toutes
  ses branches, `git worktree remove` efface les fichiers ignorés, la phase suivante d'un plan en
  plusieurs PR n'en hériterait plus). **Révisé le 22/12** : dans les dépôts de l'équipe, `state.md`
  n'est plus commité du tout, il est dans le gitignore global des machines de travail. Gabriel l'a
  demandé les 21 et 22/12, et la règle du 17/12 ne suffisait pas (11 commits l'ont touché depuis dans
  un seul dépôt). Les trois objections : deux sujets en parallèle prennent chacun leur worktree ; la
  règle Cleanup ne retire pas sans demander un worktree dont le `state.md` a encore un sujet
  ouvert ; d'une PR à l'autre, c'est le plan commité qui porte la suite. Conséquence : dans ces
  dépôts, un sujet en cours ne passe plus d'une machine à l'autre par git, sauf ce que porte le
  plan. **Étendu le 22/12 à tous les dépôts**, à la demande de Gabriel : `state.md` n'est plus commité
  nulle part, le gitignore global le couvre sur toutes les machines. Cause : 28 des 98 commits de
  dotfiles depuis le 13/12 ne changeaient que lui, et une seule règle vaut mieux que deux. Accepté :
  reprendre un sujet sur une autre machine demande un transfert explicite, sans mécanisme tant que le
  besoin ne se présente pas. Le changement de worktree, l'autre raison du 13/12, est couvert en partie :
  la reprise après un relais cite le chemin du fichier.
- Un accord donné dans la conversation (fusion, déploiement, suppression) ne passe pas le `/clear`
  (17/12) : le classifieur du mode auto ne voit que la conversation courante. `state.md` le note
  sous **Decisions**, la session reprise le redemande en une ligne.
- La section des lectures en attente s'appelle « Pour l'utilisateur, non lu » (révisé le 13/12),
  pour se lire aussi dans les dépôts de l'équipe.
- Le relais n'attend plus Gabriel ; la phase d'écriture, `HANDOVER`, la limite dure, la commande
  `/relais` disparaissent. Révisé le 22/12 : `/relais` revient
  (`docs/decisions/2026-12-22-relais-commande-et-chemin.md`).
- La relève `## Handoff` des plans est remplacée par `state.md`.

## Conception

### `state.md`

Racine du répertoire de travail de la session (racine du worktree en pratique). Contenu, en
Markdown, court :

```markdown
# <sujet>

Plan : docs/plans/<fichier>.md   (grosse tâche seulement)

## Suivi            (petite tâche : les étapes ; grosse tâche : les cases restent dans le plan)
- [x] <étape> (2026-12-13 · a1b2c3d)
- [ ] <étape>

**Prochaine étape** : <la vraie, pas forcément la première case non cochée>
**Décisions** : <décisions de travail ; les durables renvoient à docs/decisions/…>
**Bloqué** : <ce qui attend un événement extérieur>

## En cours      (seulement s'il y a des tâches de fond)
- <sous-agent, commande ou workflow en arrière-plan : ce qu'il fait, ce qu'il faut faire de son
  résultat, comment le relancer si le résultat se perd>

## Pour l'utilisateur, non lu
- <question en attente, avec tout le contexte pour y répondre sans l'ancienne conversation :
  options, recommandation>
- <décision prise sans lui, résultat important qu'il n'a pas vu>
```

- **Quand** : avant chaque rendu de main de la session principale (fin de tour qui attend
  Gabriel), dès qu'un sujet est en cours. Une question isolée sans travail en cours (« quelle heure
  à Tokyo ») n'écrit rien. Les sous-agents n'écrivent jamais `state.md`.
- **« Pour l'utilisateur, non lu »** : vidée de ce que Gabriel a vu et traité. Une réponse longue (rapport,
  étude) n'y est pas recopiée : elle va dans un fichier ou un artifact, et la section y renvoie.
- **Commit** : aucun depuis le 22/12, dans aucun dépôt (voir « Décisions ») ; à l'origine, `state.md`
  partait avec les commits du travail. Il est sur le disque : un `/clear` ne perd rien. Dans ce dépôt chezmoi, les modifications restent non
  commitées pour relecture : même chose, le fichier est sur le disque.
- **Fin de sujet** : aucune règle de suppression ; `state.md` peut arriver sur la branche cible.
  Depuis le 22/12, cela et ce qui suit sur l'héritage, les conflits et la relecture ne valent que pour
  les branches qui le suivent encore. Un nouveau worktree n'en hérite plus : la session qui passe la
  main y écrit le `state.md` du sujet.
  Une branche partie de la cible en hérite : la phase suivante d'un plan en plusieurs PR y
  retrouve l'état, un nouveau sujet le réécrit à sa première écriture (la reprise dit d'abord que
  c'est un autre sujet).
- **Conflit** : deux sujets en parallèle dans le même dépôt réécrivent le même fichier ; au
  conflit, garder la version du sujet en cours.
- **Relecture** : un commit qui ne change que `state.md` ne demande pas de nouvelle relecture ; la
  relecture passée sur la tête d'avant vaut pour la fusion (révisé le 13/12, sinon chaque tour
  après la relecture en exigerait une nouvelle).
- **Dépôts qui ne sont pas à Gabriel** (contribution amont, par exemple Readeck) : `state.md` n'y
  est pas suivi (gitignore global depuis le 22/12, `.git/info/exclude` avant) ; les décisions durables vont dans la description de
  la PR amont, pas dans `docs/decisions/`. Dans les dépôts de l'équipe au bureau, les ADR sont
  commités, sans convention d'équipe préalable ; `state.md` ne l'est plus (révisé le 22/12).
- **Ignoré par git** : la ligne `state.md` de `dot_config/git/ignore` est retirée, puis remise le
  22/12, d'abord sur les seules machines de travail, puis sur toutes. `.chezmoiignore` garde `state.md` (sinon un `state.md` à la racine du source chezmoi serait déployé dans `~`).

### ADR : `docs/decisions/AAAA-MM-JJ-<titre>.md`

- Un fichier par décision, la date sert d'identifiant (pas de numéro : deux branches parallèles
  prendraient le même).
- Format court :

```markdown
# <titre de la décision>

Date : 2026-12-13 · Statut : acceptée | remplacée par <fichier>

## Contexte
## Décision
## Options écartées et pourquoi
## Conséquences
```

- **Quelles décisions** : celles qui expliqueront plus tard pourquoi le code ou le setup est comme
  il est, ou pourquoi une chose n'a pas été faite : choix d'approche, refus d'une option,
  compromis accepté, cas limite accepté. Pas les décisions de travail (ordre des étapes, nom d'une
  variable locale).
- **Quand** : écrit au moment où la décision est prise, pas en fin de sujet ; `state.md` y
  renvoie. Une décision qui en remplace une autre crée un nouvel ADR et passe l'ancien en
  « remplacée par ».
- **Grosse tâche** : les décisions de la spec y restent (elle est versionnée) ; un ADR sert pour
  une décision prise hors spec ou qui la change.
- Commit avec le travail, comme `state.md`.

### « let's resume »

Règle « Relay » des règles perso, réécrite :

1. Lire `state.md` du répertoire de travail, puis le plan qu'il désigne s'il y en a un.
2. Répéter à Gabriel la section « Pour l'utilisateur, non lu », avec l'id de l'ancienne conversation
   quand le prompt de reprise le donne (`claude --resume <id>`).
3. Annoncer en une ligne l'étape reprise (celle de « Prochaine étape », pas forcément la première
   case non cochée), avant d'écrire quoi que ce soit.
4. Si la section « En cours » liste des tâches de fond, annoncer celles qu'on attend. Leur
   notification arrive dans la conversation vidée, du moins après un `SendMessage` de la nouvelle
   conversation (essai du 13/12, voir « Vérifications ») : la traiter avec ce que `state.md` en
   dit. Le sous-agent survit au `/clear` : `ListAgents` le liste encore et `SendMessage`
   l'atteint. Ne relancer la tâche que si `ListAgents` ne la liste plus et qu'elle n'a rien
   rendu.
5. Ne demander sur quoi repartir que si le sujet est fini. Sans `state.md`, le dire et demander.
   Si le message de Gabriel parle d'un autre sujet, le dire au lieu d'agir.

### Mod `relais`, allégé

Comportement : à la fin d'un tour de la session principale (`e.agentId` absent) terminé
normalement (`e.reason === 'answer'`), si le contexte dépasse `max(seuil, base + 40 000)` :
`/clear` puis « let's resume » envoyé comme message de l'utilisateur, avec l'id de l'ancienne
conversation (`let's resume (previous conversation: <id>)`).

Gardé :

- la base (taille du contexte au premier tour) et la marge de 40 000 ;
- l'option `seuil` (défaut 200 000) ;
- la retenue des messages tapés pendant le `/clear` (phase `clearing`), renvoyés après la reprise
  avec leur origine ;
- l'échec du `/clear` : retour en `armed`, messages retenus renvoyés, toast ;
- les toasts d'observabilité (base, relais lancé, reprise et nouvelle base, échec, taille
  inconnue) ;
- l'état en variable du module, par session ;
- `autoCompactWindow: 300000` dans `settings.json`, comme filet.

Retiré : phases `writing` et `ready`, prompts `HANDOVER` et `hardHandover`, option `limite`, mode
`immediate` et `hard`, commande `/relais` (un `/clear` tapé à la main suffit désormais), détection
du reset manuel en `ready`, passage des messages avec pièces jointes ou mention `@` (seule la
fenêtre `clearing` retient encore).

Tests : `register.test.ts` réécrit pour ce comportement, lancés comme aujourd'hui
(`chezmoi apply ~/.claude/mods/relais`, puis `claude plugin test ~/.claude/mods/relais`).
`plugin.json` : description et `userConfig` mis à jour, version 0.2.0.

### Règles et documentation à mettre à jour

- `gabriel-workflow.md.tmpl` :
  - section « Relay » : écriture de `state.md` à chaque rendu de main, son contenu, les ADR, la
    reprise, la fin de sujet ;
  - « Workflow coaching » : le paragraphe de relève (`## Handoff` d'un plan) devient « `state.md`
    est déjà à jour : `/clear` puis « let's resume » suffit ; une commande fish seulement si la
    session suivante démarre ailleurs (autre worktree ou dépôt) ou si celle-ci reste ouverte
    (session de design) » (révisé par Gabriel le 13/12) ; la ligne « Handoff due » garde ses déclencheurs ;
  - « Large tasks » : le plan garde ses cases ; l'état courant est dans `state.md`.
- `CLAUDE.md` du dépôt : la note de layout du mod `relais` réécrite pour le nouveau comportement.
- `docs/plans/2026-12-12-relais-phase0.md` : une ligne en tête qui renvoie à cette spec.
- `dot_config/git/ignore` : ligne `state.md` retirée.

Périmètre (choix de Claude) : ces consignes vont dans les sections communes aux deux profils
(`work` et personnel) du template ; vérifier le rendu des deux.

Transition (choix de Claude) : pas de migration. Les `## Handoff` existants (claude-chef-ui
surtout) restent comme historique ; la règle ne vaut que pour le travail neuf. Avant le
`chezmoi apply` qui retire la ligne du gitignore global sur chaque machine, chercher les
`state.md` qui traînent (`find ~/Projects -name state.md`) et les traiter.

## Vérifications

Essai réel du nouveau mod, sur la machine perso, seuil baissé :

1. Relais : au seuil, `/clear` part sans attendre, « let's resume » repart de `state.md` et répète
   « Pour l'utilisateur, non lu » avec l'id de l'ancienne conversation.
2. Écriture : sur plusieurs tours ordinaires, `state.md` est bien réécrit à chaque rendu de main.
3. Sous-agent et `/clear` : lancer un sous-agent en arrière-plan qui attend une minute puis
   répond un mot convenu, taper `/clear` pendant l'attente, et voir si sa réponse arrive dans la
   conversation vidée. Refaire avec le `/clear` du mod. Le résultat est écrit dans la section
   « En cours » ci-dessus (la consigne de reprise change si la notification se perd).

   Résultat (13/12, `/clear` tapé à la main, dépôt jetable) : la reprise répète « Pour
   l'utilisateur, non lu » et annonce l'étape ; le sous-agent survit au `/clear`, `ListAgents` le
   liste et `SendMessage` l'atteint ; `ListAgents` le disait « completed » alors que son `sleep`
   d'arrière-plan tournait encore (en pause sur son propre travail, pas fini). Le `SendMessage` de
   l'essai lui a fait rendre un handback intermédiaire (« pas encore… ») ; la notification de fin
   renvoyait à ce handback, et le résultat final, écrit ensuite en texte simple, n'était que dans
   son journal (`~/.claude/projects/<projet>/<session>/subagents/agent-<id>.jsonl`). Ce journal
   est coupé en deux : une partie sous l'id de l'ancienne conversation, la suite sous la nouvelle.
   Non vérifié : un sous-agent qu'on ne relance pas et qui finit seul après le `/clear` (sa
   notification atteint-elle la conversation vidée ?). Pas d'essai avec le `/clear` du mod (Gabriel,
   13/12).

## Laissé au constructeur

- Le texte exact des règles (en anglais, comme le reste du fichier) et des toasts.
- Le découpage en phases du plan et l'ordre des modifications.
- La forme des tests du mod.

## Plus tard

- Deux sessions dans le même répertoire écrivent le même `state.md` : la règle « une session par
  worktree » couvre déjà le cas.
- Session lancée dans `~` ou hors de tout dépôt : `state.md` y est écrit non versionné (dossiers 3D
  compris) ; `~` reste à éviter.
- Un dépôt qui suit déjà un `state.md` pour autre chose : aucun connu.
- Sujet repris sur une autre machine : `state.md` n'y est pas (révisé le 22/12), demander un
  transfert à la session avant de changer de machine.
- Deux sujets en parallèle, sur une branche qui suit encore `state.md` : si B fusionne après A, la phase suivante de A, partie de la cible,
  hérite du `state.md` de B et perd « En cours » et « Pour l'utilisateur, non lu » de A (le plan
  garde ses cases ; l'ancienne conversation reste lisible par `/resume`).
- Deux branches qui finissent le même jour sur un ADR de même titre : renommer à la main.

## Risques de perte tranchés par Gabriel (13/12/2026)

- **Le modèle oublie de mettre à jour `state.md` avant un tour qui déclenche le relais** : accepté,
  puis corrigé le 16/12/2026 (l'oubli s'est produit) : le mod redemande l'écriture avant le
  `/clear`, voir `docs/decisions/2026-12-16-relais-redemande-state-md.md`.
  Ce qui s'est passé depuis la dernière écriture reste lisible par `claude --resume <id>` (l'id est
  dans le prompt de reprise). Vérifier que l'écriture a bien lieu les premières fois ; un hook de fin
  de tour qui refuse de rendre la main tant que `state.md` n'a pas été modifié n'est ajouté que si
  l'oubli se produit vraiment.
- **Sous-agents ou tâches de fond encore en cours au moment du relais** : accepté, avec la section
  « En cours » de `state.md` et la consigne de reprise ci-dessus. Le risque existait déjà avec le
  relais actuel.
