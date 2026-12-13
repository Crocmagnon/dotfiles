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

## Pour Gabriel, non lu
Rien de neuf : le dernier rapport (PR prête, vérifié / non vérifié, décisions prises sans lui) a été affiché. Rappels en attente de sa réaction :
- À observer pendant l'essai : un message tapé pile pendant la fin du tour qui déclenche le relais peut passer dans l'ancienne conversation puis être effacé par le /clear (fenêtre courte). Reco : observer, puis retenir ces messages si ça arrive.
- Question ouverte du relecteur final : la règle d'équipe du bureau (sia-skills) parle-t-elle encore de `## Handoff` ? Elle contredirait la nouvelle règle dans les dépôts d'équipe.
- Défaut md2page : `state.md` hors code dans une citation devient un lien http://state.md.
- Décidé (13/12, final) : `state.md` versionné, peut arriver sur main, aucune règle de suppression, conflits gérés à la main (un seul sujet en parallèle en pratique) ; section renommée « Pour l'utilisateur, non lu » ; relève = `/clear` + « let's resume ». Le `mv` entre worktrees et la question du nettoyage tombent. Commit b211710 poussé.

- Relecture finale : « fusionnable » sur 7314280. Pages spec et plan republiées (mêmes liens, aides mises à jour, sans marques de changement : les anciennes pages n'avaient pas de révision enregistrée).
- À dire / décider par Gabriel : reader-hub et reader-kobo fusionnent avec `--match-head-commit <reviewed sha>` (leur CLAUDE.md) : un commit `state.md` après la relecture fera échouer la commande ; il faudra y passer la tête courante après avoir vérifié que seul `state.md` a changé depuis le SHA relu (PR dans chacun de ces dépôts, hors de cette PR). reader-xteink : fork d'un amont, un `state.md` commité sur son main suivrait une contribution amont.
