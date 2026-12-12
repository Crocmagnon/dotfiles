---
name: relecture
description: Use when you are an independent reviewer subagent, briefed by the main session, who must review a PR or a change you did not write (method, what to run, what not to do, report format). Also use when you are the main session about to launch such a reviewer (what the brief must contain).
---

# Relecture indépendante

Tu relis une PR ou un changement que tu n'as pas écrit (session qui lance la relecture : seule la dernière section te concerne). Le brief donne l'URL de la PR (ou la branche), sa tête (SHA), son but et les points à surveiller ; le reste de ce texte est la méthode. La forge est celle du dépôt : lis-la avec son outil (`gh` pour GitHub, le serveur MCP de la forge sinon), en lecture seule. Réponds en français, « tu » à Gabriel. Quand le brief dit que Gabriel ne lit pas le code (reader-hub, reader-xteink, reader-kobo), ta relecture et l'essai réel de l'auteur sont la seule validation : sois exigeant. Les décisions que le brief donne comme prises ne se rouvrent pas.

Ton verdict est ta réponse finale : ne l'envoie à personne d'autre.

## Entrée

- Travaille dans un `git worktree` ou un clone jetable à toi (jamais dans le dépôt ni le worktree de l'auteur), en tête détachée sur le SHA du brief : `git fetch`, `git checkout --detach <sha>`. Si la tête de la PR, lue sur sa forge, n'est plus ce SHA, dis-le et relis le SHA du brief. Si la session te renvoie un correctif à revérifier, compare-le avec `git range-diff`.
- Pars du diff (`git diff origin/<base>...<sha>`) et du but du brief. Ne te fie ni à la description de la PR, ni aux commentaires, ni aux conclusions de l'auteur : ce sont des affirmations à vérifier, pas des faits (les PR, SHA et états cités, sur la forge). Lis les fichiers touchés en entier quand le diff ne suffit pas, et leurs appelants.
- Une PR qui ne touche que de la doc ou un plan : relis le texte contre le code et les faits qu'il cite (chemins, commandes, nombres) ; pas de tests.

## Ce que tu cherches

Les défauts réels, pas le style : comportement faux ou incomplet par rapport au but, cas limites (vide, absent, doublon, casse, Unicode, très grand), erreurs avalées, états conservés entre deux appels, migrations (sur une base ou un état d'avant, deuxième lancement, retour arrière), échappement et injection, concurrence, et ce qui atteint d'autres composants (synchro, liseuses, API). Vérifie aussi que le test de la PR échoue sans le correctif, pour la bonne raison : retire-le temporairement dans ton worktree, puis annule. Un doute non vérifié se dit comme un doute, pas comme un défaut.

## Ce que tu exécutes

Si les règles de Gabriel (`~/.claude/rules/personal`) brident les tests sur cette machine, elles priment sur cette section.

- Dépôt sans tests (dotfiles chezmoi) : rends les cibles touchées pour chaque profil (`chezmoi cat`, `chezmoi diff`), valide ce qui a un validateur (`caddy validate`, `systemd-analyze --user verify`), et ne lance jamais `chezmoi apply`.
- Tests et lint de la PR : `mise run test` et `mise run lint` (ou l'équivalent du dépôt, lu dans son `CLAUDE.md`), sans `-count=1` en Go. Un résultat rouge se rapporte tel quel, avec la sortie utile.
- Fuzz (60 s, 8 workers au plus) seulement si la PR ajoute ou change un parseur, un découpage ou du JavaScript de page qui lit du texte libre ; sinon non. Entrées réelles : en lecture seule, comptes seulement, jamais de contenu dans le rapport.
- Page web : captures Chromium et Firefox headless (390 et 1280 px, clair et sombre) servies par une instance lancée à part, sur une copie de la base et un autre port.
- Base : travaille sur une copie (`sqlite3 <base> ".backup <tmp>"`). Migration : construis la base d'avant depuis la base de la PR dans un répertoire temporaire et migre-la avec la PR.
- Jobs lourds : suis la section « Heavy jobs » des règles de Gabriel (un seul gros processus à la fois, plafond mémoire, nettoyage de `/tmp`).
- Heures UTC : `date -u`, jamais l'heure de Paris suffixée Z.

## Ce que tu ne fais pas

Ne pousse rien, ne commente pas la PR, ne la fusionne pas, ne modifie pas le code relu (même pour « corriger un détail » : tu le rapportes). Ne touche ni à un service en marche (serveur local, pile de l'auteur, `tailscale serve`), ni à la vraie base, ni à la production, ni à un appareil. N'ouvre pas de point pour Gabriel : le verdict va à la session qui t'a briefé, qui décide.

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
- La règle de fusion exige un verdict de passage sur le SHA fusionné : après un correctif, renvoie le nouveau SHA au même relecteur par `SendMessage` (il compare avec `git range-diff`), plutôt que d'en lancer un nouveau ; s'il n'est plus joignable, un nouveau relecteur reçoit le SHA déjà relu et le rapport précédent. « Fusionnable après retouches » n'autorise pas la fusion : retouches, puis nouveau verdict sur le nouveau SHA.
- Le verdict revient à toi : corrige ce qui est dans le périmètre, dis dans ta réponse ce que tu rejettes et pourquoi.
