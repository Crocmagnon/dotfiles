# Skill `retro` : conception

Étape 4 de `2026-12-12-sortie-du-chef.md` (phase 3 de `2026-12-12-facons-de-travailler-etude.md`,
section « Amélioration continue »). Conçu avec Gabriel le 12/12/2026.

## Intention

Une rétro hebdomadaire, lancée par Gabriel, qui remplace l'amélioration continue que portait le
chef (règles, notes, frictions du board) sans recréer d'outillage. Elle rend visible la dérive vers
l'outillage et propose peu de changements, chacun justifié par une classe d'incidents qui peut
revenir.

## Objectifs

- Lire la semaine écoulée (7 jours glissants) sur les quatre machines et en tirer **trois
  changements au plus**, chacun disant ce qu'il ajoute **et ce qu'il retire**.
- Donner des chiffres comparables de semaine en semaine : part des tokens passée sur l'outillage,
  sessions qui ont atteint le seuil du relais, refus du mode auto, coût de superpowers.
- Tirer des propositions des articles Readeck étiquetés `ia` et des nouveautés de Claude Code.
- Laisser Gabriel trancher avant toute écriture.

## Non-objectifs

- Pas de fichier d'état entre deux rétros : la tendance se recalcule depuis atuin, qui garde
  l'historique depuis le 28/09/2026 ; les décisions passées se lisent dans les PR fusionnées.
- Pas de planification automatique : Gabriel la lance quand il veut.
- Pas de serveur MCP Readeck : l'usage est rare, il chargerait le contexte de chaque session.

## Anti-objectifs (échec même si ça marche)

- Une rétro qui ajoute plus qu'elle ne retire, semaine après semaine.
- Des chiffres dont la méthode change d'une semaine à l'autre (tendance sans valeur).
- Une rétro qui ouvre des PR avant que Gabriel ait tranché.
- Une capitalisation sur un incident isolé.

## Contraintes

- Lancée de préférence **sur le serveur headless du bureau** (il voit GitHub, Readeck et Stash ; la
  maison ne voit pas Stash ; uv et atuin y sont installés par mise). Lancée à la maison, elle le dit et saute ce qu'elle ne voit pas (règles
  d'équipe sur Stash) au lieu de faire comme si.
- `atuin threads` capture les sessions Claude Code des quatre machines (synchronisées), sous-agents
  compris, avec chaque message, appel d'outil, résultat et les tokens par message assistant ; environ
  900 fils par semaine (500 principaux, 400 sous-agents ; relevé du 12/12), ce qui ne tient pas dans
  un contexte.
- Readeck est joignable du bureau et de la maison, par son API avec un jeton.
- Skill déployée partout (comme `md2page` et `relecture`), dans dotfiles.

## Approches considérées

| | 1. Prose seule | **2. Prose + script de mesure (retenue)** | 3. 2 + sous-agents par source |
|---|---|---|---|
| Principe | la session lit les sessions elle-même | un script compte et condense, la session juge | un sous-agent lit chaque source, la session synthétise |
| Pour | rien à entretenir que du texte | chiffres reproductibles, contexte léger | lecture plus profonde |
| Contre | échantillonnage, méthode qui varie | un script à suivre si le format d'atuin change | plus cher, plus d'outillage |

**Retenue : la 2**, choix de Gabriel. La 3 est notée dans la skill, à proposer seulement si
l'analyse pêche (condensé trop gros, sources survolées).

## La conception

### Fichiers

- `dot_claude/skills/retro/SKILL.md` : le déroulé, les sources, la doc courte de l'API Readeck, la
  note sur l'approche 3.
- `dot_claude/skills/retro/executable_mesure.py` : script `uv run --script` (comme `md2page`), lecture
  seule.
- `.chezmoiignore` : `!.claude/skills/retro`, sur toutes les machines.
- Jeton Readeck : `.secrets/encrypted_readeck_token` (posé par Gabriel, commande donnée par la
  session) et l'URL de l'instance dans `.secrets/encrypted_readeck_url` (personnelle, d'où le
  secret), rendus par `dot_config/private_readeck/private_config.tmpl` dans `~/.config/readeck/config`
  (0600), sur le modèle de paperless et ha-mcp. Format : deux lignes `READECK_URL=…` et
  `READECK_TOKEN=…`. La skill lit le fichier dans le même appel que `curl` (variable du shell, jamais
  affichée) : le jeton n'apparaît jamais dans la conversation. Droits du jeton (lecture seule si
  l'instance le permet) : décision de Gabriel à sa création.

### Le script `mesure.py`

Entrée : la fenêtre (par défaut les 7 derniers jours, et les 6 semaines d'avant pour la tendance).
Il lit `atuin threads list --style ndjson` (sans filtre ni limite : tout lire, puis filtrer sur
`started_at` et sur `harness == "claude-code"`), puis `atuin threads show <id> --style ndjson` pour
les fils de la fenêtre. Il ne juge rien : il compte et il extrait.

Pièges du format relevés le 12/12 (atuin 18.24.4) :

- Une même réponse de l'API apparaît en plusieurs messages `assistant` (réflexion, texte, appel
  d'outil) qui répètent les mêmes `tokens` : les **totaux** se prennent dans les `tokens` de l'en-tête
  du fil (ou de `list`), jamais en sommant les messages ; le **pic de contexte** est le maximum par
  message.
- `is_error` d'un résultat d'outil est un booléen JSON (vérifié sur 7 079 résultats ; un premier
  relevé l'avait lu comme une chaîne, à tort).
- `title` manque sur environ 10 % des fils : prendre `preview` à défaut.
- Un fil `parent_kind: subagent` compte avec le dépôt de son `cwd` mais pas comme session
  principale ; un `fork` compte comme une session principale *(choix de la session)*.

Sortie : un condensé Markdown (ou JSON) dans le répertoire temporaire de la session, avec :

1. **Chiffres par semaine** (la semaine et les 6 précédentes) :
   - tokens en **équivalent entrée**, poids fixes figés une fois pour toutes (entrée 1, sortie 5,
     cache écrit 1,25, cache lu 0,1), soit le rapport des tarifs : sans pondération, le cache lu
     écraserait tout *(choix de la session)*. Le raisonnement a le poids 0 : il est très
     probablement déjà compris dans la sortie (jamais supérieur à elle dans les 3 559 fils), à
     confirmer à la construction. Les écritures de cache d'une heure coûtent 2× l'entrée, mais atuin
     ne les distingue pas : le poids reste 1,25 ;
   - trois colonnes, par préfixe de `cwd` explicite (comparé avec le `/` final, worktrees compris
     puisqu'ils sont sous le dépôt) :
     - **outillage** : dotfiles (`/home/gaugendre/.local/share/chezmoi/`,
       `/home/gaugendr/.local/share/chezmoi/`, l'ancienne copie
       `/home/gaugendr/Projects/codeberg/Crocmagnon/dotfiles/`) et arch-config
       (`/home/gaugendre/Projects/codeberg.org/Crocmagnon/arch-config/`,
       `/home/gaugendre/Projects/github.com/Crocmagnon/arch-config/`) ;
     - **chef**, à part *(choix de la session)* : chef-board et claude-chef-ui
       (`/home/gaugendre/Projects/github.com/Crocmagnon/chef-board/`, `…/claude-chef-ui/`) et
       `/home/gaugendr/Projects/local/gaugendr/chef/`. Ils pèsent environ 45 % des tokens des deux
       dernières semaines : les exclure ferait croire à une part d'outillage de 2 à 4 % ; les
       afficher à part garde la tendance honnête, et la colonne s'éteint d'elle-même une fois le
       chef retiré ;
     - **travail** : tout le reste, nixos-config compris ; les sous-agents de relecture comptent
       avec le dépôt où ils tournent ;
   - par monde, bureau ou maison, d'après le `cwd` (`/home/gaugendr/` au bureau,
     `/home/gaugendre/` à la maison, avec le `/` final : `/home/gaugendr` est un préfixe de
     `/home/gaugendre`), sans table de correspondance des `host` d'atuin *(choix de la
     session)* ; la skill sait qu'elle tourne au bureau par la donnée chezmoi `work` ;
   - nombre de sessions principales dont le contexte (entrée + cache lu + cache écrit d'un message
     assistant, maximum sur le fil) a atteint 200 000, valeur figée dans le script pour garder la
     tendance comparable même si le seuil du mod change (il déclenche à `max(seuil, base + 40 000)`,
     `dot_claude/mods/relais/hooks/register.ts`) *(choix de la session)* ; et nombre de relais
     déclenchés : un relais ouvre un nouveau fil dont l'aperçu (`preview`) vaut `/clear`, suivi de
     « let's resume » (le mod) ou « on reprend » (Gabriel) ;
   - nombre de refus du mode auto (résultats d'outil en erreur portant le message de refus du
     classifieur ; la forme exacte est à relever sur un vrai refus à l'implémentation) ;
   - appels de skills superpowers (appels d'outil `Skill` dont le nom commence par `superpowers:`),
     par skill. Le « coût » de superpowers se lit là pour commencer (combien de fois chaque skill
     part, donc d'étapes en plus) ; mesurer les tokens qu'elles entraînent attend qu'un besoin se
     voie *(choix de la session)*.
2. **Condensé de la semaine**, borné en taille :
   - les messages de Gabriel qui corrigent ou recadrent (pas tous ses messages : un filtre simple,
     par exemple messages courts après une réponse de l'assistant, à caler à l'implémentation),
     avec la session et le dépôt ;
   - chaque refus du mode auto avec l'appel refusé et le dépôt ;
   - les sessions les plus coûteuses, avec titre et dépôt.

Le condensé et la page mêlent sessions du bureau et de la maison, extraits compris : décision de
Gabriel, la page reste privée tant qu'il ne la partage pas.

Le script échoue clairement si atuin est absent ou si le format a changé (champ attendu manquant),
plutôt que de rendre des chiffres faux.

### Le déroulé de la skill

1. Dire d'où elle est lancée (bureau ou maison) et ce qu'elle ne pourra pas voir.
2. Lancer `mesure.py` et lire son condensé.
3. Lire les sources :
   - les nouveautés de Claude Code depuis la dernière semaine (changelog officiel) ;
   - les articles Readeck étiquetés `ia` ajoutés dans la semaine, lus ou non (pas l'arriéré, qui
     reviendrait chaque semaine) *(choix de la session)* (API, jeton du fichier
     de config) ;
   - les règles et skills perso (`~/.claude/rules`, `~/.claude/skills`) et, au bureau, les skills
     d'équipe du clone `~/Projects/ovh/isupport/sia-skills` (même chemin sur le portable et le
     serveur), lues sur `origin/<branche par défaut>` après un `git fetch` (`git show`), sans toucher
     la branche du clone partagé ; c'est là que va la PR d'un changement qui les touche.
4. Ne retenir qu'une **classe d'incidents qui peut revenir** (plusieurs occurrences, ou un risque
   qui se répétera), jamais un cas isolé.
5. Présenter à Gabriel, en artifact (règle « Documents to read in artifacts ») : les chiffres et
   leur tendance, les incidents retenus, **trois propositions au plus**, chacune avec ce qu'elle
   ajoute et ce qu'elle retire, sa source (incident, article, nouveauté) et le dépôt touché.
6. Gabriel tranche dans la conversation.
7. Seulement ensuite : **une PR par dépôt touché** (remplace le « dans une seule PR » de l'étude,
   impossible quand un changement vise sia-skills sur Stash) (dotfiles sur GitHub, règles d'équipe sur
   Stash), avec la relecture indépendante habituelle.

### Doc Readeck dans la skill

Quelques lignes : authentification par `Authorization: Bearer <jeton>`, liste des signets filtrée
par étiquette et date, lecture d'un article (contenu ou Markdown), et le pointeur vers la doc de
l'API servie par l'instance (`/docs/api`). Les endpoints exacts sont relevés dans cette doc à
l'implémentation.

### Sujets déjà connus pour la première rétro

- Les règles perso et d'équipe qui se recouvrent au bureau (premier sujet).
- Le seuil du relais (200 000 au départ).
- Le coût du plugin superpowers et ses doublons avec le natif.

## Laissé au constructeur

- Le format exact du condensé (Markdown ou JSON) et ses bornes de taille.
- Le filtre des messages « de correction ».
- La forme exacte d'un refus du mode auto dans atuin.
- Les endpoints Readeck précis et la source du changelog de Claude Code.

## Plus tard

- L'approche 3 (sous-agents par source) si le condensé ne suffit pas.
- Les fils dont le `cwd` est sous `/tmp` (2 aujourd'hui) : ni bureau ni maison, comptés à part.
- Une proposition refusée par Gabriel ne laisse pas de trace et peut revenir la semaine suivante.
- Le cas d'une rétro lancée deux fois dans la semaine (rien de prévu : elle recalcule).
