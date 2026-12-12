# Façons de travailler avec Claude Code : étude et choix retenu

Étude du 12/12/2026, sans aucune modification de config ni d'outil. Carte `dotfiles-explorer-workflows`.

## Pourquoi

Dans les mots de Gabriel : « je voudrais explorer d'autres façons de travailler avec Claude Code qui
pourraient me convenir au bureau et à la maison. je ne suis pas attaché au chef et à chef-board. »

Aujourd'hui, un chef (`~/.claude/agents/chef.md`, 616 lignes, 48 Ko) délègue à des workers et des
relecteurs en sessions de fond et suit tout sur chef-board / claude-chef-ui. Gabriel le trouve
sur-dimensionné ; dotfiles#87 (conception « délégations C ») en est l'exemple.

Repères de l'[étude du 11/12](https://claude.ai/artifact/29X5ebv3CFPC5txeFF616A) :

| | Maison | Bureau |
|---|---|---|
| Messages de Gabriel par jour, avant → depuis le chef | 48 → 181 | 55 → 87 |
| Tokens au travail depuis le 02/12 | 20 % | 76 % |
| Tokens à construire l'outillage du chef | 52 % | — |
| Tokens de coordination | 27 % | 18 % |

Environ 200 commits mentionnent le chef dans dotfiles depuis le 02/12.

## Ce que Gabriel a dit

**Ce qui pèse**

- les demandes incessantes des sessions, et les refus du mode auto quand il veut déléguer ;
- l'outil devait réduire le temps passé à surveiller les sessions ; il passe plus de temps à le
  construire qu'à faire des choses intéressantes ;
- les tangentes : les sessions en ouvrent énormément, et son cerveau a tendance à les explorer et à
  perdre de vue l'objectif principal.

**Ce qui doit survivre**

- une vue globale des sessions et de leur état, et pouvoir leur parler ; hors du terminal est un
  bonus ;
- au bureau : peu de travail en parallèle, mais des sessions longues sur des sujets complexes
  (exemple heureux : un gros chantier récent, des sessions « autonomes » qui se passent le relais et
  abattent du gros travail). L'auto-compaction n'est pas idéale : il faut une passation
  automatique ;
- à la maison : accéder aux sessions depuis le téléphone (impossible au bureau, réseau). Abandonné
  avec l'approche retenue, voir plus bas ;
- des délégations permanentes, sans ré-approuver : « pour tel sujet, merge sur master ok de 9 h à
  17 h du lundi au jeudi » ne doit plus produire de demande de fusion dans ces créneaux ;
- à la maison, des projets entièrement délégués, mais ne pas oublier de tester (les liseuses) ;
  que la fusion ait lieu avant ou après le test lui importe peu ;
- le ménage évident sans demande : un worktree dont tous les commits sont dans master et dont les
  sessions sont terminées se supprime ;
- Gabriel garde la conception (« ne pas laisser l'agent faire sa sauce dans son coin »), donne les
  tâches, et donne la vision des projets qui guide les choix de conception et d'implémentation ;
- une amélioration continue du workflow, nourrie par l'état de l'art, l'historique des sessions,
  les skills et règles personnelles et du bureau.

## Décisions de Gabriel

- **Vue d'ensemble : les sessions et ce qui l'attend, pas de backlog.** Le backlog vit dans les
  issues GitHub ou un carnet à la maison, dans Jira ou un carnet au bureau. Que les sessions
  puissent y noter des idées n'est pas une obligation.
- **Approche 1 : les sessions natives seules**, sans page téléphone : « ça me fera du bien de
  détox ».
- Remote Control est désactivé par l'organisation (constaté par Gabriel). Le compte Claude étant
  celui du bureau, il l'est aussi à la maison (déduit, non vérifié).

## Sources

| Source | Ce qu'on en tire |
|---|---|
| Étude du setup du 11/12 | chiffres ci-dessus, frictions, refus du mode auto |
| Docs Claude Code (code.claude.com, lues le 12/12, CLI 2.1.346) | agent view, Remote Control, hooks, permissions, agent teams, Claude Approvals |
| Pages et dépôts des outils tiers (API GitHub, Repology, le 12/12) | Vibe Kanban, Cline Kanban, Kangentic, Kandev, Kanban Code, Claude Squad, CloudCLI |
| 11 articles de Thomas Pierrain (Readeck de Gabriel, juin à novembre 2026) | relais automatique, état dans le plan, pièges de l'outillage |
| Règles et skills d'équipe du bureau (données par Gabriel le 12/12) | ce qui est déjà la norme au bureau, ce qui produit des demandes |

Aucun outil tiers n'a été installé ni essayé.

## Ce que disent les articles de Thomas Pierrain

1. **La passation automatique tient en 40 lignes, sans orchestrateur** (« My agents run /clear on
   their own », 09/11). Un *mod* Claude Code (plugin avec un module TypeScript) écoute la fin de
   chaque tour, lit la taille du contexte et, au-delà de la base du premier tour plus 40 k, demande à
   Claude de mettre `state.md` à jour en dix lignes au plus (ce qui est acquis, ce qui a échoué, le
   prochain pas exact), puis lance lui-même `/clear` et envoie « let's resume » ; une ligne du
   `CLAUDE.md` dit de relire `state.md`. Trois pièges : un seuil sous la base relance le relais en
   boucle ; `/clear` ne part pas depuis le hook lui-même (`$.clock.after(0, …)`) ; un message tapé
   pendant le relais est mis de côté puis renvoyé. Fonctionne en CLI et Desktop, sur un compte Team.
2. **L'état vit dans le plan, écrit à chaque fois que la session rend la main**, pas en fin
   d'étape (« A good harness makes /clear free »). Trois choses qu'aucune case ne dit : le vrai
   prochain pas, les décisions prises en conversation, les blocages. Le test : « si je fais
   `/clear` maintenant, je perds quoi ? ». Écrire l'état est un jugement (le modèle) ; seul le
   commit du plan est mécanique (un hook).
3. **La note de relais** : une ligne par entrée ; ce qui reste ouvert ; seulement ce qui est
   vérifié ; on retire ce qui est fait ; rien de ce que le code, le plan ou git gardent déjà ; une
   question à l'humain seulement si aucun essai ne peut y répondre.
4. **Le piège de l'outillage a un nom** (« Knowing when to capitalize instead of just fixing ») :
   « oublier le produit » (le méta-travail est confortable, on y a toujours raison), « la cathédrale
   de garde-fous », « tuer l'hydre, pas ses têtes » (cinq mécanismes contre un même problème, dont
   trois devenus inutiles une fois la cause corrigée). Ne capitaliser que sur une classe d'incidents
   qui peut revenir. Les 52 % de tokens maison et la suite prose → règles du board → #87 sur les
   délégations en relèvent.
5. **« L'IA pose les questions, l'humain décide »** (« The hardest part begins when it works »,
   « Back in the equation », « chronos / kairos »). Le danger est la posture passive : lire et
   confirmer à longueur de journée. Les « ok pour … » et les fusions à approuver sont de la
   confirmation passive ; l'attention de Gabriel va là où il produit : conception, vision, essais.
   La digestibilité de ce que l'agent renvoie fait partie du travail.
6. **Interactif pour livrer, boucle pour explorer** (« My two modes today »). Une boucle autonome
   (*loop engineering*) est un petit programme qui remplace l'humain entre les sessions : il lit
   l'état dans le plan, ouvre une session neuve, lui fait faire un pas vérifié, écrit l'état, jette
   la session et recommence, jusqu'à une condition d'arrêt vérifiable (tests verts, lint propre).
   La forme la plus simple est une boucle shell autour de `claude -p` ; les routines (sessions
   planifiées dans le cloud) en sont proches. Le relais en est la version interactive : même état
   écrit, même session neuve, mais l'humain reste là. Les boucles autonomes coûtent beaucoup de
   tokens, demandent un backlog taillé pour elles, et « vert » n'est pas « fini » (45 défauts
   trouvés dans un travail déclaré terminé). L'auteur ne les fait pas au travail.
7. **Confirmations de choix déjà faits** : `MEMORY.md` porte des pointeurs vers le plan, jamais des
   copies (« Des pointeurs, pas des copies ») ; la vérification est externe (un juge qui n'a pas vu
   le raisonnement) ; couper le contexte vers 150-200 k (« Comment éviter de devenir zinzin »),
   comme les seuils de Gabriel (150 k aujourd'hui, 200 k pour le relais) ; la compaction échoue
   sur les tâches longues (0 sur 71 essais dans l'étude citée par « Same model »).

## Ce que disent les règles et skills d'équipe du bureau

Seules les conclusions sont gardées ici ; le détail reste interne.

1. **Tenir un plan par phases dans `docs/plans/` et le mettre à jour au fil du travail est déjà la
   norme d'équipe.** Le relais s'appuie sur cette habitude ; il lui faut en plus l'état écrit à
   chaque rendu de main et la consigne de relire le plan à la reprise.
2. **La règle d'équipe fait demander un accord avant les actions git et les effets hors du dépôt
   local.** Risque : une session longue et autonome y demanderait à chaque étape, si les règles
   perso de Gabriel ne lèvent pas cette demande pour les sujets qu'il délègue (voir « À vérifier »).
3. **Certains skills d'équipe délèguent déjà des actions précises sans accord.** Les délégations
   permanentes de Gabriel prolongent une pratique qui existe, elles n'en inventent pas une.
4. **Les règles d'équipe et les règles perso se recouvrent en partie**, et les deux sont chargées
   dans chaque session au bureau : du contexte en double, et deux textes qui peuvent diverger.
   C'est un premier sujet pour la rétro.
5. **La digestibilité de ce que l'agent écrit** (Pierrain) est déjà outillée par l'équipe.

## Ce qu'offre Claude Code nativement (2.1.346)

Lu dans la doc de code.claude.com le 12/12 ; rien n'a été essayé. Seuls `claude agents`, `--bg`,
`-n`, `-w`, `attach`, `logs`, `stop`, `rm` et le mode `auto` sont confirmés en plus par
`claude --help` de la 2.1.346 ; le reste est marqué (doc).

- **Agent view** (`claude agents`) : les sessions de fond rangées en « Needs input », « Working »,
  « Ready for review », « Completed » (doc) ; Espace pour lire la fin d'une session et lui répondre
  sans l'ouvrir, une demande de permission imposant `claude attach` (doc) ; notifications de bureau
  quand une session attend, finit ou échoue (doc). `claude --bg`, `attach`, `logs`, `stop`, `rm`
  (qui retire aussi un worktree créé par Claude, sauf commits non poussés : doc).
- **Remote Control** : téléphone et navigateur, connexions sortantes seulement (doc) ; désactivé par
  l'organisation (constaté par Gabriel).
- **Contexte** : pas d'auto-clear natif (doc ; demandes ouvertes anthropics/claude-code#11455 et
  #90089, vues dans une recherche web, non relues). Fenêtre d'auto-compaction réglable
  (`autoCompactWindow`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW` : doc ; `--autocompact` : `--help`).
  Hooks `PreCompact` (`auto`/`manual`, peut bloquer) et `SessionStart` (`source` = `startup`,
  `resume`, `clear`, `compact`) (doc). Les mods (plugins avec module TypeScript) peuvent lancer
  `/clear` et soumettre un message (article de Pierrain, novembre 2026 ; non essayé).
- **Permissions** : le mode auto est celui des réglages de Gabriel (`defaultMode: auto`) ; les
  règles `permissions.allow/ask/deny` s'appliquent avant le classifieur (doc) ; `autoMode.allow` et
  `autoMode.environment` en prose ; `/sandbox` pour Bash (doc).
- **Claude Approvals** : GitHub seulement, plans Team et Enterprise, bêta (doc). Hors jeu au bureau,
  dont les dépôts sont sur Stash (Bitbucket Server), que Claude Approvals ne connaît pas ; non
  évalué pour les dépôts GitHub de la maison.
- **Agent teams** : expérimentales, beaucoup de tokens, pas de reprise de session (doc).
- **Notifications** : hook `Notification` (`permission_prompt`, `idle_prompt`,
  `agent_needs_input`, `agent_completed`) (doc).

## Approches

| | 1. Sessions natives seules (retenue) | 2. Sessions natives + page téléphone | 3. Outil kanban tout fait |
|---|---|---|---|
| Vue d'ensemble | `claude agents` | `claude agents` ; à la maison, CloudCLI ou claude-chef-ui réduit | Kandev ou Kangentic |
| Téléphone | non | à la maison | oui (app ou tunnel) |
| À maintenir | rien | une page, ou un outil tiers à exposer | un outil jeune à suivre |
| Risque | le terminal pour tout | retomber dans l'outillage | backlog imposé, abonnement via Agent SDK (Kandev), un mainteneur et télémétrie (Kangentic), réseau du bureau non vérifié |

Communs aux trois : plus de chef, passation par relais, délégations en règles de permission, « à
tester » sur la forge, ménage sans demande, tangentes en une ligne, rétro hebdomadaire.

Écartées d'emblée : garder le chef (c'est ce qu'on remet en question) ; les agent teams
(expérimentales, coûteuses, sans reprise) ; les boucles autonomes (trop chères aujourd'hui, de
l'avis de l'auteur qui les pratique) ; Vibe Kanban (éditeur fermé le 10/04/2026, GitHub seul) ;
Cline Kanban (préversion sans commit depuis le 06/11, aucune forge) ; Kanban Code (pas de Linux).

> [!IMPORTANT]
> **Retenue : l'approche 1, sessions natives seules, au bureau comme à la maison.** C'est le choix
> de Gabriel, et la suite de l'étude la décrit. L'étude proposait la 2 (téléphone en plus à la
> maison) ; Gabriel préfère couper le téléphone aussi.

## La façon de travailler retenue

### Lancer, suivre, répondre

- Gabriel lance chaque session lui-même, une par sujet, dans un worktree : `claude -w <nom>` en
  interactif, ou `claude --bg -n <nom> "<tâche>"` pour un travail long, puis la suit dans
  `claude agents`. Le brief est la tâche plus la vision du projet ; les rôles worker et reviewer
  n'ont plus d'usage.
- La session pose ses questions de conception dans sa propre conversation (la skill brainstorming le
  fait déjà) ; Gabriel y répond dans `claude agents` ou par `claude attach`.
- Les relectures indépendantes restent, en sous-agent de la session (règle déjà en place), pas en
  session séparée.

### Passation automatique (le relais)

- L'état du sujet vit dans le plan du dépôt (`docs/plans/<sujet>.md`, section d'état en tête), mis
  à jour à chaque fois que la session rend la main ; la règle `## Handoff` de Gabriel devient
  continue au lieu d'attendre la relève.
- Un mod « relais », dans dotfiles : au-delà du seuil (base du premier tour plus une marge, calée
  pour déclencher vers 200 k), il fait écrire l'état, lance `/clear`, puis envoie « on reprend » ;
  la session relit le plan et annonce le pas qu'elle reprend. Les trois pièges de Pierrain sont à
  couvrir dès la première version.
- Le seuil : 200 k pour commencer, choix de Gabriel, qui trouve 150 k un peu bas aujourd'hui. Une
  session démarre déjà lourde (chef.md, worker.md, sorties de chef-board) ; une fois ce qui est
  chargé au démarrage réduit (phase 4), le seuil se revoit à la rétro.
- Filet : une fenêtre d'auto-compaction plus large que le seuil du relais, pour les cas où le relais
  ne part pas.
- Le hook `session-age.py` devient inutile pour le contexte une fois le relais en place ; il peut
  rester pour l'âge et les compactions.

### Délégations permanentes

- Une délégation est une règle de permission exacte dans les réglages du dépôt concerné (fusion de
  PR, suppression de branche fusionnée…), plus jamais une phrase pour le classifieur.
- Une délégation bornée dans le temps (« sujet X, lundi-jeudi, 9 h-17 h ») ajoute un petit hook
  `PreToolUse` qui refuse hors créneau, avec le créneau dans un fichier de config du dépôt.
  Combinaison attendue : dans le créneau, le hook laisse passer et la règle `allow` autorise sans
  passer par le classifieur ; hors créneau, le refus du hook l'emporte sur la règle `allow`, et la
  session le dit au lieu de demander. Non essayé : voir « À vérifier ».
- Pas de serveur, pas d'avis, pas de SHA vérifié : dotfiles#87 devient sans objet si le chef part
  (décision à la phase 4).

### « À tester »

- À la maison, une session qui fusionne un changement à essayer sur appareil (liseuses) ouvre une
  issue GitHub étiquetée `à tester` (ou pose le label sur la PR) ; Gabriel la ferme après son essai.
- Au bureau, la session le dit dans son rapport final ; Gabriel le reporte dans Jira ou son carnet.
  Hypothèse, à voir à l'usage : quand le sujet a un ticket, un statut Jira pourrait en tenir lieu.

### Ménage

- Une règle personnelle : un worktree dont tous les commits sont dans la branche cible et dont les
  sessions sont terminées se supprime sans demander (`claude rm` pour ceux de Claude,
  `git worktree remove` pour ceux de `wt-add`).

### Conception 3D

Les sessions de conception 3D (SolidCraft par son MCP, par exemple `~/pCloudSync/cad/quacken`)
suivent la même façon de travailler, avec trois différences, car le dossier vit dans pCloud, sans
git ni forge :

- **L'état** : le dossier a déjà son document de conception (`DESIGN.md`, décisions datées au fil
  de l'eau) ; il y gagne la même section d'état en tête, et le relais s'appuie dessus. Les sessions
  3D en ont particulièrement besoin : les réponses du MCP sont lourdes (un contour DXF importé
  coûte environ 8 k tokens), le contexte monte vite.
- **« À tester »** : une pièce à imprimer et essayer va dans une section « À imprimer et essayer »
  du document de conception, que Gabriel vide après son essai ; pas d'issue, faute de forge.
- **Délégations et ménage** : rien à fusionner ni de worktree à supprimer ; les permissions utiles
  sont celles des outils du MCP SolidCraft et des copies entre `/tmp/solidcraft-mcp-*`, `cad/` et
  `exports/`, à déclarer dans les réglages du dossier plutôt qu'à approuver à chaque fois.

### Tangentes

- Une idée hors sujet tient en une ligne dans le rapport final de la session, rien de plus : ni
  carte, ni point, ni issue créée par la session.

### Amélioration continue

- Une rétro hebdomadaire, lancée par Gabriel (une skill `retro` dans dotfiles) :
  - elle lit l'historique atuin de la semaine (messages, refus du mode auto, contexte), les
    nouveautés de Claude Code, les articles Readeck étiquetés `ia`, les règles et skills perso et du
    bureau ;
  - elle propose trois changements au plus, dans une seule PR ;
  - elle ne capitalise que sur une classe d'incidents qui peut revenir, et dit ce qu'on peut
    retirer autant que ce qu'on ajoute ;
  - elle rapporte la part des tokens passés sur l'outillage, pour que la dérive se voie ;
  - premier sujet tout trouvé : les règles perso et d'équipe qui se recouvrent au bureau ;
  - à suivre aussi : le seuil du relais (200 k pour commencer) et le coût du plugin superpowers.

### Le plugin superpowers

Ce qu'il apporte encore, d'après l'usage des 30 derniers jours sur le desktop maison (occurrences
d'un appel de ses skills dans les transcriptions de 521 sessions principales : un ordre de
grandeur, pas un compte exact) et ce que Claude Code fait aujourd'hui nativement :

| Skill | Appels | Équivalent natif ou déjà dans les règles de Gabriel |
|---|---|---|
| brainstorming | 97 | aucun trouvé : le mode plan prépare un plan à approuver, pas une conversation de conception |
| writing-plans | 64 | en partie : le mode plan, et la règle « plan par phases dans `docs/plans/` » |
| systematic-debugging | 41 | en partie : la règle « test reproducteur d'abord » |
| subagent-driven-development | 37 | en partie : l'outil `Workflow` (orchestration de sous-agents, sur demande explicite) et la règle de relecture indépendante |
| test-driven-development | 11 | en partie : la règle « test reproducteur d'abord » |
| executing-plans, finishing-a-development-branch | 9 | oui : mode plan, `claude -w`, `/code-review` |
| using-git-worktrees, requesting-code-review, dispatching-parallel-agents | non comptés | oui : `-w` et `EnterWorktree`, `/code-review`, l'outil `Agent` |

- **Ce qui reste unique, et précieux pour cette façon de travailler, c'est le brainstorming** : la
  session pose les questions et Gabriel tranche, exactement le « l'IA pose les questions, l'humain
  décide » de Pierrain et ce que Gabriel veut garder (la conception, ne pas laisser l'agent faire sa
  sauce). Le débogage systématique est le deuxième plus utile.
- **Le coût** : le plugin s'injecte au début de chaque session (environ 3 Ko) et pousse à invoquer
  un skill dès qu'il y a « 1 % de chance » qu'il s'applique, d'où des étapes en plus (vérification
  par un constructeur, document de conception) même pour une petite tâche.
- **Recommandation** : le garder pour l'instant, puisqu'il est maintenu par d'autres et que le
  brainstorming n'a pas d'équivalent ; ne pas le recopier en skills perso (ce serait de
  l'outillage à entretenir). La rétro mesure ce qu'il coûte et coupe ce qui fait doublon avec le
  natif. « Subagent-driven » n'a plus besoin d'être le mode par défaut des grosses tâches : une
  session interactive qui tient grâce au relais, avec relecture indépendante en sous-agent,
  couvre le cas courant.

### Ce qui n'a plus d'usage

Dans cette façon de travailler, plus rien ne sert : l'agent chef, les rôles worker et reviewer,
chef-board, claude-chef-ui, les points, cartes, règles et frictions du board, la relève serveur, les
règles sur les accords relayés. Leur sort (garder, archiver, supprimer) est décidé par Gabriel à la
phase 4 ; jusque-là, rien n'est retiré.

### Ce qu'on perd

Le téléphone (maison), une vue hors terminal, une vue commune aux machines (chaque `claude agents`
ne montre que sa machine), et le carnet d'idées partagé avec les sessions.

## Phases

0. **Essai du relais au bureau** : vérifier d'abord que l'organisation n'interdit pas les mods.
   Puis le minimum pour que le relais ait de quoi reprendre : la section d'état en tête du plan du
   sujet (`docs/plans/<sujet>.md`), la consigne de l'écrire à chaque rendu de main et celle de
   relire le plan à la reprise (dans le `CLAUDE.md` du dépôt essayé ; au bureau, le plan par phases
   de l'équipe existe déjà, il faut y ajouter la section d'état et ces deux consignes) ; enfin le
   mod, lancé sur une vraie session longue, en interactif puis en `--bg`. C'est le plus utile et le
   plus incertain.
1. **Délégations** : la règle de permission et le hook de créneau sur le sujet du bureau déjà
   délégué ; vérifier qu'une règle `allow` passe bien avant le classifieur du mode auto, et que le
   hook refuse bien hors créneau malgré elle.
2. **Règles** : ménage, tangentes, « à tester » ; la consigne d'état et de reprise de la phase 0
   passe dans les règles perso, pour tous les dépôts et dossiers de travail (3D compris).
3. **Rétro** : la skill `retro`, puis une première rétro.
4. **Retrait du chef** : arrêter le chef et ses sessions ; retirer des règles perso ce qui suppose
   le chef ; décider avec Gabriel du sort de chef-board, claude-chef-ui et de dotfiles#87.

Chaque phase est une PR à part ; un plan d'implémentation par phase.

## À vérifier

- Les mods sont-ils autorisés par l'organisation (comme Remote Control ne l'est pas) ? Si non, repli
  : le hook `session-age.py` prévient et Gabriel tape `/clear` puis « on reprend ».
- `$.command.run({command: 'clear'})` et `$.prompt.submit` existent-ils tels que décrits dans la
  2.1.346 ? Pierrain les utilise en novembre 2026.
- Une règle `permissions.allow` passe-t-elle avant le classifieur du mode auto dans tous les cas (la
  doc le dit, non essayé) ?
- Une réponse donnée dans `claude agents` à une session `--bg` suffit-elle pour une conversation de
  conception, ou faut-il `attach` ?
- Au bureau, les règles perso de Gabriel lèvent-elles la demande d'accord que la règle d'équipe
  impose avant les actions git, au moins pour les sujets délégués ? Sinon, une session longue
  autonome risque d'y demander à chaque étape.
- Le mod relais tourne-t-il dans une session `--bg` sans terminal attaché (le `/clear` puis le
  message soumis), le mode prévu pour les travaux longs ?
- Un refus d'un hook `PreToolUse` l'emporte-t-il sur une règle `permissions.allow` en mode auto, et
  la règle `allow` évite-t-elle bien le classifieur dans le créneau ?
