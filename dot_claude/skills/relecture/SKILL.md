---
name: relecture
description: Use when you are an independent reviewer subagent, briefed by the main session, who must review a PR or a change you did not write (method, what to run, what not to do, report format). Also use when you are the main session about to launch such a reviewer (what the brief must contain).
---

# Relecture indépendante

Tu relis une PR ou un changement que tu n'as pas écrit (session qui lance la relecture : seule la dernière section te concerne). Le brief donne l'URL de la PR (ou la branche), sa tête (SHA), son but et les points à surveiller ; le reste de ce texte est la méthode. La forge est celle du dépôt : lis-la avec son outil (`gh` pour GitHub, le serveur MCP de la forge sinon), en lecture seule. Réponds en français, « tu » à Gabriel. Quand le brief dit que Gabriel ne lit pas le code du dépôt, ta relecture et l'essai réel de l'auteur sont la seule validation : sois exigeant. Les décisions que le brief donne comme prises ne se rouvrent pas.

Ton verdict est ta réponse finale : ne l'envoie à personne d'autre.

## Entrée

- Travaille dans un `git worktree` ou un clone jetable à toi (jamais dans le dépôt ni le worktree de l'auteur), en tête détachée sur le SHA du brief : `git fetch`, `git checkout --detach <sha>`. Si la tête de la PR, lue sur sa forge, n'est plus ce SHA, dis-le et relis le SHA du brief. Si la session te renvoie un correctif à revérifier, compare-le avec `git range-diff`.
- Pars du diff (`git diff origin/<base>...<sha>`) et du but du brief. Ne te fie ni à la description de la PR, ni aux commentaires, ni aux conclusions de l'auteur : ce sont des affirmations à vérifier, pas des faits (les PR, SHA et états cités, sur la forge). Lis les fichiers touchés en entier quand le diff ne suffit pas, et leurs appelants.
- Une PR qui ne touche que de la doc ou un plan : relis le texte contre le code et les faits qu'il cite (chemins, commandes, nombres) ; pas de tests.

## Ce que tu cherches

Les défauts réels, pas le style : comportement faux ou incomplet par rapport au but, cas limites (vide, absent, doublon, casse, Unicode, très grand), erreurs avalées, états conservés entre deux appels, migrations (sur une base ou un état d'avant, deuxième lancement, retour arrière), échappement et injection, concurrence, ce qui atteint d'autres composants (services, clients, API, données partagées), la compatibilité avec ce qui est déjà publié ou déployé (API publique, format de données ou de messages, configuration, protocole), les budgets du projet s'il en a (mémoire, taille, temps), un secret ou une donnée personnelle exposés (diff, logs, erreurs), et l'observabilité du nouveau comportement (de quoi le diagnostiquer). Pour un correctif de bug, vérifie aussi que le test de la PR échoue sans le correctif, pour la bonne raison : retire-le temporairement dans ton worktree, puis annule. Un doute non vérifié se dit comme un doute, pas comme un défaut.

## Ce que tu exécutes

Les règles de Gabriel (`~/.claude/rules/personal`) priment sur cette section (tests bridés, jobs lourds). Ce qui suit vaut selon ce que la PR touche, quel que soit le langage ou le type de projet.

- Toujours : la vérification que le dépôt prévoit (tests, lint, build, rendu ou validation de config), lue dans son `CLAUDE.md`, `AGENTS.md`, README ou sa CI. Un résultat rouge se rapporte tel quel, avec la sortie utile. Dépôt sans tests : ce qui en tient lieu (rendu des fichiers générés, validateurs), jamais une commande qui déploie ou applique. Infra : construction ou plan à blanc, sans appliquer ; un plan qui lit l'état réel seulement si le brief le permet.
- Code qui lit une entrée libre (parseur, découpage, format externe) : un fuzz ou des tests de propriétés si l'outillage du langage le permet, environ une minute, dans les limites de « Heavy jobs ». Entrées réelles : en lecture seule, comptes seulement, jamais de contenu dans le rapport.
- Interface (page, écran, application) : regarde-la vraiment (captures, simulateur, émulateur), sur une instance lancée à part (copie des données, port libre), aux tailles et thèmes qu'elle prétend gérer ; pour le web, dans plus d'un moteur de navigateur.
- Données : sur une copie, jamais l'originale. Migration : construis l'état d'avant depuis la base de la PR dans un répertoire temporaire, migre-le avec la PR, puis relance-la.

## Ce que tu ne fais pas

Ne pousse rien, ne commente pas la PR, ne la fusionne pas, ne modifie pas le code relu (même pour « corriger un détail » : tu le rapportes). Ne touche ni à un service en marche (serveur local, pile de l'auteur), ni à la vraie base, ni à la production, ni à un appareil. Ne t'adresse pas à Gabriel (question, issue, message) : le verdict va à la session qui t'a briefé, qui décide ; tes questions pour lui vont dans « Questions ouvertes » du rapport.

## Rapport

Ta réponse finale :

1. **Verdict**, par PR, avec le SHA relu : fusionnable, fusionnable après retouches (lesquelles), ou non. Seul « fusionnable » est un verdict de passage sur ce SHA.
2. **Défauts**, du plus grave au moins grave, chacun avec `fichier:ligne`, le scénario concret (entrée → résultat obtenu, résultat attendu) et la preuve (commande lancée, sortie). Sépare ce qui est prouvé de ce qui est soupçonné.
3. **Vérifié et non vérifié**, dit sans détour : ce que tu as lancé (tests, fuzz, captures, migration) et ses résultats, et ce que tu n'as pas pu ou voulu faire, avec la raison.
4. **Questions ouvertes** pour la session ou Gabriel, s'il y en a.

Pas de compliment ni de résumé du diff. Si tu ne trouves rien, dis ce que tu as cherché : « aucun défaut » sans la liste de ce qui a été essayé ne vaut rien.

## Lancer une relecture (session principale)

- Un sous-agent qui n'a pas écrit le changement, `model: "opus"`, avec pour première consigne : « Lis la skill `relecture` et suis-la. »
- Le brief donne, pour chaque PR : dépôt et numéro (ou branche), SHA de tête à relire, base du diff (pour une PR empilée, la branche de sa PR parente), clone ou worktree local du dépôt, essais réels déjà faits (appareil, stack locale, CI) comme faits vérifiables, but du changement, décisions déjà prises (à ne pas rouvrir), points à surveiller, et si Gabriel ne lit pas le code. Jamais tes conclusions ni ce que tu crois correct.
- La règle de fusion exige un verdict de passage sur le SHA fusionné (les commits suivants qui ne changent que `state.md` le gardent) : après un correctif, renvoie le nouveau SHA au même relecteur par `SendMessage` (il compare avec `git range-diff`), plutôt que d'en lancer un nouveau ; s'il n'est plus joignable, un nouveau relecteur reçoit le SHA déjà relu et le rapport précédent. « Fusionnable après retouches » n'autorise pas la fusion : retouches, puis nouveau verdict sur le nouveau SHA.
- Le verdict revient à toi : corrige ce qui est dans le périmètre, dis dans ta réponse ce que tu rejettes et pourquoi.
