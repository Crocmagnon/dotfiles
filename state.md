# Marketplace sia-skills au bureau (16/12)

`dot_claude/settings.json.tmpl` : au bureau seulement (`$work`), `extraKnownMarketplaces.sia-skills` (hôte Stash tiré de `.secrets/encrypted_host_stash`, rien en clair) et `sia-secret-input@sia-skills` activé (seul plugin de la marketplace). Non commité, sur main.

## Next step
- Attendre le relecteur Opus, corriger, puis branche + PR + `chezmoi apply ~/.claude/settings.json` (le diff restant n'est que l'ordre des clés réécrit par Claude Code).

## En cours
- Relecteur Opus (sous-agent) sur le diff non commité : à son retour, traiter ses constats. Relance : nouveau relecteur avec le même brief (skill relecture, rendus work/perso, pas d'hôte en clair).

---

# Relais : redemander state.md avant le /clear (16/12)

dotfiles#121 et #122 fusionnées, branches supprimées, mod appliqué ici. ADR : docs/decisions/2026-12-16-relais-redemande-state-md.md.

## Next step
- Essai réel au prochain relais (Gabriel) : toast « writing state.md », réponse « state.md updated », puis reprise. Si le toast « state.md written » ne vient jamais, le mod est bloqué en écriture : `/clear` à la main, et revoir la sortie de secours écartée dans l'ADR.

---




# Règles du harness : essais réels après déploiement (13/12)

Deux sujets du 13/12, fusionnés et déployés (`chezmoi update` de Gabriel). Il ne reste que l'essai du bureau.

## Fait
- [x] Sessions jetables : dotfiles#113 fusionnée (c379b7e). Spec : docs/plans/2026-12-13-sessions-jetables-design.md.
- [x] Règles allégées : dotfiles#114 fusionnée (2b11c67), reader-hub#117, reader-kobo#74, reader-xteink#55 fusionnées. Analyse : docs/plans/encrypted_2026-12-13-analyse-regles-harness.md.
- [x] Relecteur indépendant rendu aussi au bureau : dotfiles#115 (403cff4).
- [x] Commits `state.md` seuls ignorés à la fusion : reader-hub#118, reader-kobo#75, reader-xteink#56, dotfiles#116 (entrées auto-mode reader-* et nixos-config). `settings.json` appliqué.
- [x] Relais réel : `/clear` puis reprise avec l'id (13/12).
- [x] `find ~/Projects -name state.md` : aucun état laissé (13/12).
- [x] Essai #113 (sous-agent + `/clear`, dépôt jetable, 13/12) : reprise OK, notification arrivée sans rapport, sous-agent toujours joignable. Règle Relay corrigée et résultat dans la spec : dotfiles#117 fusionnée et appliquée, label de #113 retiré. Pas d'essai avec le `/clear` du mod (Gabriel).
- [x] Worktrees retirés (regles-allegees, merge-state-only, reader-*).
- [x] Relecture finale du SDD : dotfiles#118 fusionnée (f5bfb8f) et appliquée (13/12).
- [x] Page de l'analyse supprimée (13/12, oui de Gabriel).
- [x] Branche rules-sdd-final-review-relecture supprimée (13/12).
- [x] Accord permanent (13/12, dotfiles#119 fusionnée, règle et `settings.json` appliqués) : commits `state.md` seuls poussés sur main des dépôts perso (règle Relay + `autoMode.allow`). Relecteur Opus : D1 (vérifier `origin/main..HEAD`, pas le seul commit), D2, D3 (hors forks), D4 (année) corrigés.

## Next step
- #114 : reste l'essai du bureau (amend + `--force-with-lease` d'une PR Stash en brouillon, retrait d'un `wip:` du titre, sans refus), puis Gabriel retire le label. Fait : règles à `paths:` chargées (Gabriel) ; retrait de worktrees fusionnés sans refus du mode auto (6 `git worktree remove` le 13/12, dont essai-rm ; `claude rm` ne s'applique qu'aux sessions d'arrière-plan : « No session matching » pour une session `claude -w` interactive).

## Decisions
- C5 (13/12, Gabriel) : la relecture finale du SDD reste valable pour fusionner ; son brief demande de lire `relecture`. Option (b) aussi (13/12) : une relecture finale passée sur une tête antérieure + la re-relecture des correctifs passée sur la tête fusionnée suffisent. PR #118.
- `state.md` versionné, peut arriver sur main, sans règle de suppression ; relève = `/clear` + « let's resume ».
- Un commit qui ne touche que `state.md` après la relecture garde la relecture et ne bloque pas la fusion (`git diff --no-renames --name-only <sha relu> <tête>`).
- sia-skills : ses `## Handoff` sont du routage entre agents, pas de contradiction. md2page (lien http://state.md) : laissé tomber.
- C1 (`state.md` dans les dépôts d'équipe) inchangé ; C2 (push forcé des PR empilées, bureau vs sia) non traité.

## En cours
Rien.

## Pour l'utilisateur, non lu
- À observer : un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.

---

# Sujet parallèle : token de prod sans l'historique (15/12)

Passé à une session de travail dans un autre dépôt (son `state.md` y porte tout). Rien à faire ici.

---

# Sujet parallèle : statusline, dépôt et branche en fin de ligne (15/12)

- [x] `dot_claude/executable_statusline.sh` : ordre modèle | #PR | contexte | quotas | dépôt[worktree]:branche. Relecteur Opus : fusionnable. Appliqué (15/12).

## Next step
Gabriel regarde la nouvelle ligne et fusionne la PR `statusline-order`.

## En cours
Rien.
