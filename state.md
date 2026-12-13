# Analyse des règles du harness, puis application des 3 recommandations (13/12)

Worktree : ~/.local/share/chezmoi/.claude/worktrees/regles-allegees, branche `regles-allegees` (depuis origin/main e4a93a8). Analyse : docs/plans/encrypted_2026-12-13-analyse-regles-harness.md (à commiter dans cette branche) ; page https://claude.ai/artifact/JLzBFdbPxguBqr4Ffv84Kt

- [x] Analyse (3 sous-agents opus) et synthèse publiée (13/12)
- [x] Gabriel : ok pour les 3 recommandations ; C1 (`state.md` dans les dépôts d'équipe) : on ne change rien, trop frais (13/12)
- [x] Règles allégées, Go à `paths:`, section superpowers, autoMode, memory-guard (sonnet) ; analyse commitée ; PR https://github.com/Crocmagnon/dotfiles/pull/114 (tête 4c1d6f9) (13/12)
- [x] Règles reader-* vers les dépôts (13/12) : reader-hub#117 (f33e639), reader-kobo#74 (e32bd27), reader-xteink#55 (1e3a85e, dans docs/reader-xteink/AGENTS.md, fait par moi ; les règles 2-3 y étaient déjà). Worktrees `.claude/worktrees/regles-fusion` dans chaque clone
- [x] Relectures : reader-hub#117 et reader-kobo#74 fusionnables → **fusionnées** (13/12) ; reader-xteink#55 corrigée puis fusionnable sur f1eed3d → **fusionnée** ; worktrees reader-* retirés (13/12) ; dotfiles#114 : « à corriger » sur 4c1d6f9 → corrigé dans dda1b5f → **fusionnable** sur dda1b5f ; label `à tester` + commentaire d'essai (13/12)
- [ ] PR reader-* (docs) : fusion squash par moi après relecture (règle docs-only)
- [ ] PR dotfiles : push + PR, Gabriel fusionne ; settings.json appliqué par Gabriel lui-même

**Next step** : Gabriel fusionne dotfiles#114 et applique (settings.json lui-même), puis fait les essais du commentaire de la PR. Ensuite : retirer le worktree regles-allegees ; proposer la suppression de la page de l'analyse.

**Decisions** : la puce Shared clone et « Clones are shared » restent séparées (sens différents) ; règle relecture Habits gardée au bureau ; pas de règle de fenêtre de production (option écartée, KISS) ; C2 (push forcé des PR empilées, bureau vs sia) non traité ; titre de pane Herdr retiré (sans effet mesuré).

## En cours
- Rien. S'ils sont perdus après /clear : vérifier `git log` du worktree et les branches docs/merge-rules des dépôts reader-*, relancer sur ce qui manque.

## Pour l'utilisateur, non lu
- Question (C5) : la section superpowers dit que la relecture finale du subagent-driven development, si elle a tourné sur la tête fusionnée, compte comme relecture indépendante pour une fusion. Ce relecteur ne lit pas la skill `relecture`. Options : garder (moins de relectures en double) ou exiger toujours une relecture `relecture` séparée avant fusion. Reco : garder, mais demander dans le brief du relecteur final du SDD de lire `relecture`.
- Les règles Go ne se chargent qu'après lecture ou écriture d'un fichier `*.go` ou `go.mod` : une session qui lance `go test` sans ouvrir de fichier Go ne les a pas. Compromis accepté par l'analyse.
- Le chargement réel de go.md (règle à `paths:` dans `~/.claude/rules/personal/`) n'est pas vérifié : à essayer après application.

---

# Sujet précédent (en attente de Gabriel)

# Sessions jetables (article Pierrain « A good harness makes /clear free »)

PR #113 fusionnée le 13/12 à 16:35 (squash, c379b7e), déployée par Gabriel (`chezmoi update`). Worktree et branche retirés.
PR : https://github.com/Crocmagnon/dotfiles/pull/113 (fusionnée, label `à tester`).
Spec : docs/plans/2026-12-13-sessions-jetables-design.md ; plan : docs/plans/2026-12-13-sessions-jetables-plan.md (dans la branche).
Pages : spec et plan supprimées le 13/12.

## Réglé
- Exécution subagent-driven terminée : Task 1 (mod relais allégé), Task 2 (règles Relay + gitignore), relecture finale opus + vague de corrections (rétro mesure.py reconnaît le préfixe « let's resume », règle « before every end of turn », helper `rearm`, CLAUDE.md). Tout relu. Registre SDD supprimé (rulings recopiés dans le dernier rapport à Gabriel).
- Tests sur cd39697 : mod 20/20 (destination isolée : `chezmoi --source $WT --destination <scratch>/dest apply --force <dest>/.claude/mods/relais` puis `claude plugin test`), rétro 41/41 (`uv run --with pytest pytest .tests/retro -q`).
- Rien déployé (`chezmoi apply` = Task 3, à Gabriel).

## Prochaine étape exacte
Task 3, essai réel par Gabriel (PR fusionnée et déployée, label `à tester` encore posé) :
- [x] Relais déclenché et reprise avec l'id (13/12, conversation 78bb75ef… → celle-ci).
- [ ] « Pour l'utilisateur, non lu » répété à la reprise, state.md réécrit à chaque tour.
- [ ] Sous-agent qui attend 1 min + /clear pendant : la notification arrive-t-elle ? Résultat à écrire dans la spec, section « let's resume » point 4.
- [ ] `find ~/Projects -name state.md` (états laissés par d'anciens sujets).
Ensuite Gabriel retire le label et ferme. Le worktree `.claude/worktrees/regles-allegees` n'est pas celui de ce sujet : n'y pas toucher.

## En cours (à côté)
Règle « independent reviewer » rendue partout : PR https://github.com/Crocmagnon/dotfiles/pull/115 (branche `rules-reviewer-everywhere`). Rebasée sur main après la fusion de #114 (conflit résolu : règle complète dans « Habits » sans condition, retirée de « Working style »). Première relecture « fusionnable » sur 323adc2 (avant rebase) ; seconde relecture opus en cours sur fc07fd3 (commit relu ce46a1a). À son retour : corriger dans le périmètre, puis fusionner (demandé par Gabriel le 13/12) : `gh pr merge 115 --squash --delete-branch`, revenir sur main, `chezmoi diff ~/.claude/rules/personal/gabriel-workflow.md` puis `chezmoi apply` de ce fichier. Si elle ne revient pas : relancer (brief : skill `relecture`, but, rendus work=true/false).

## Pour Gabriel, non lu
Rien de neuf : le dernier rapport (PR prête, vérifié / non vérifié, décisions prises sans lui) a été affiché. Rappels en attente de sa réaction :
- À observer pendant l'essai : un message tapé pile pendant la fin du tour qui déclenche le relais peut passer dans l'ancienne conversation puis être effacé par le /clear (fenêtre courte). Reco : observer, puis retenir ces messages si ça arrive.
- Question ouverte du relecteur final : la règle d'équipe du bureau (sia-skills) parle-t-elle encore de `## Handoff` ? Elle contredirait la nouvelle règle dans les dépôts d'équipe.
- Défaut md2page : `state.md` hors code dans une citation devient un lien http://state.md.
- Décidé (13/12, final) : `state.md` versionné, peut arriver sur main, aucune règle de suppression, conflits gérés à la main (un seul sujet en parallèle en pratique) ; section renommée « Pour l'utilisateur, non lu » ; relève = `/clear` + « let's resume ». Le `mv` entre worktrees et la question du nettoyage tombent. Commit b211710 poussé.

- Relecture finale : « fusionnable » sur 7314280. Pages spec et plan republiées (mêmes liens, aides mises à jour, sans marques de changement : les anciennes pages n'avaient pas de révision enregistrée).
- À dire / décider par Gabriel : reader-hub et reader-kobo fusionnent avec `--match-head-commit <reviewed sha>` (leur CLAUDE.md) : un commit `state.md` après la relecture fera échouer la commande ; il faudra y passer la tête courante après avoir vérifié que seul `state.md` a changé depuis le SHA relu (PR dans chacun de ces dépôts, hors de cette PR). reader-xteink : fork d'un amont, un `state.md` commité sur son main suivrait une contribution amont.
