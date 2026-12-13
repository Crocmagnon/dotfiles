# Règles du harness : essais réels après déploiement (13/12)

Deux sujets du 13/12, fusionnés et déployés (`chezmoi update` de Gabriel). Il ne reste que des essais et un nettoyage.

## Fait
- [x] Sessions jetables : dotfiles#113 fusionnée (c379b7e). Spec : docs/plans/2026-12-13-sessions-jetables-design.md.
- [x] Règles allégées : dotfiles#114 fusionnée (2b11c67), reader-hub#117, reader-kobo#74, reader-xteink#55 fusionnées. Analyse : docs/plans/encrypted_2026-12-13-analyse-regles-harness.md.
- [x] Relecteur indépendant rendu aussi au bureau : dotfiles#115 (403cff4).
- [x] Commits `state.md` seuls ignorés à la fusion : reader-hub#118, reader-kobo#75, reader-xteink#56, dotfiles#116 (entrées auto-mode reader-* et nixos-config). `settings.json` appliqué.
- [x] Relais réel : `/clear` puis reprise avec l'id (13/12).
- [x] `find ~/Projects -name state.md` : aucun état laissé (13/12).
- [x] Essai #113 (sous-agent + `/clear`, dépôt jetable, 13/12) : reprise OK, notification arrivée sans rapport, sous-agent toujours joignable. Règle Relay corrigée et résultat dans la spec : dotfiles#117 fusionnée et appliquée, label de #113 retiré. Pas d'essai avec le `/clear` du mod (Gabriel).
- [x] Worktrees retirés (regles-allegees, merge-state-only, reader-*).

## Next step
- #114 : reste l'essai du bureau (amend + `--force-with-lease` d'une PR Stash en brouillon, retrait d'un `wip:` du titre, sans refus), puis Gabriel retire le label. Fait : règles à `paths:` chargées (Gabriel) ; retrait de worktrees fusionnés sans refus du mode auto (6 `git worktree remove` le 13/12, dont essai-rm ; `claude rm` ne s'applique qu'aux sessions d'arrière-plan : « No session matching » pour une session `claude -w` interactive).
Ensuite : proposer la suppression de la page de l'analyse (https://claude.ai/artifact/JLzBFdbPxguBqr4Ffv84Kt), sur oui explicite.

## Decisions
- C5 (13/12, Gabriel) : la relecture finale du SDD reste valable pour fusionner ; son brief demande de lire `relecture`. PR `rules-sdd-final-review-relecture`.
- `state.md` versionné, peut arriver sur main, sans règle de suppression ; relève = `/clear` + « let's resume ».
- Un commit qui ne touche que `state.md` après la relecture garde la relecture et ne bloque pas la fusion (`git diff --no-renames --name-only <sha relu> <tête>`).
- sia-skills : ses `## Handoff` sont du routage entre agents, pas de contradiction. md2page (lien http://state.md) : laissé tomber.
- C1 (`state.md` dans les dépôts d'équipe) inchangé ; C2 (push forcé des PR empilées, bureau vs sia) non traité.

## En cours
dotfiles#118 (branche `rules-sdd-final-review-relecture`) : relue « fusionnable après retouche » sur a60ca1c ; retouche (qui briefe, format du verdict) en 12a64fa, revérifiée par le même relecteur (SendMessage). Ensuite Gabriel fusionne ; puis, sur main à jour, `chezmoi apply ~/.claude/rules/personal/gabriel-workflow.md` après `chezmoi diff`. Pas de `chezmoi update` avant la fusion (clone sur la branche).

## Pour l'utilisateur, non lu
- À observer : un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.
- Question (relecteur de #118) : le SDD enchaîne relecture finale → correctifs → re-relecture limitée à ces correctifs, donc la tête fusionnée est presque toujours postérieure à la relecture finale complète, et « when it ran on that head » ne s'applique presque jamais : il faut alors une relecture `relecture` séparée sur la tête finale. Options : (a) garder ainsi ; (b) accepter la re-relecture des correctifs comme suffisante si elle porte sur la tête finale et suit le format `relecture`. Reco : (b), la re-relecture voit les seuls changements depuis une relecture complète passée.
