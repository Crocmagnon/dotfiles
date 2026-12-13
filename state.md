# Règles du harness : essais réels après déploiement (13/12)

Deux sujets du 13/12, fusionnés et déployés (`chezmoi update` de Gabriel). Il ne reste que des essais et un nettoyage.

## Fait
- [x] Sessions jetables : dotfiles#113 fusionnée (c379b7e). Spec : docs/plans/2026-12-13-sessions-jetables-design.md.
- [x] Règles allégées : dotfiles#114 fusionnée (2b11c67), reader-hub#117, reader-kobo#74, reader-xteink#55 fusionnées. Analyse : docs/plans/encrypted_2026-12-13-analyse-regles-harness.md.
- [x] Relecteur indépendant rendu aussi au bureau : dotfiles#115 (403cff4).
- [x] Commits `state.md` seuls ignorés à la fusion : reader-hub#118, reader-kobo#75, reader-xteink#56, dotfiles#116 (entrées auto-mode reader-* et nixos-config). `settings.json` appliqué.
- [x] Relais réel : `/clear` puis reprise avec l'id (13/12).
- [x] `find ~/Projects -name state.md` : aucun état laissé (13/12).
- [x] Essai #113 (sous-agent + `/clear`, dépôt jetable, 13/12) : reprise OK, notification arrivée sans rapport, sous-agent toujours joignable. Règle Relay corrigée et résultat dans la spec : dotfiles#117. Pas d'essai avec le `/clear` du mod (Gabriel).
- [x] Worktrees retirés (regles-allegees, merge-state-only, reader-*).

## Next step
- Fusion de dotfiles#117 par Gabriel, puis `chezmoi apply ~/.claude/rules/personal/gabriel-workflow.md`. Retirer le label `à tester` de #113.
- #114 : les essais de son commentaire, puis retirer son label (le chargement des règles à `paths:` est acquis, Gabriel 13/12).
Ensuite : proposer la suppression de la page de l'analyse (https://claude.ai/artifact/JLzBFdbPxguBqr4Ffv84Kt), sur oui explicite.

## Decisions
- `state.md` versionné, peut arriver sur main, sans règle de suppression ; relève = `/clear` + « let's resume ».
- Un commit qui ne touche que `state.md` après la relecture garde la relecture et ne bloque pas la fusion (`git diff --no-renames --name-only <sha relu> <tête>`).
- sia-skills : ses `## Handoff` sont du routage entre agents, pas de contradiction. md2page (lien http://state.md) : laissé tomber.
- C1 (`state.md` dans les dépôts d'équipe) inchangé ; C2 (push forcé des PR empilées, bureau vs sia) non traité.

## En cours
dotfiles#117 (branche `relay-background-tasks`) : relue « fusionnable après retouches » sur 5bc12fb (handback intermédiaire, chemin du journal, « vérifié » trop fort) ; retouches commitées, revérification par le même relecteur (SendMessage). Sans nouvelle : relancer un relecteur.

## Pour l'utilisateur, non lu
- Question (C5) : la relecture finale du subagent-driven development compte comme relecture indépendante pour fusionner si elle a tourné sur la tête fusionnée, mais ce relecteur ne lit pas la skill `relecture`. Options : garder, ou exiger toujours une relecture `relecture` séparée. Reco : garder, en demandant au relecteur final du SDD de lire `relecture` dans son brief.
- À observer : un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.
