# Relais : redemander state.md avant le /clear (16/12)

Branche `relais-state-md`, PR : voir ci-dessous. ADR : docs/decisions/2026-12-16-relais-redemande-state-md.md.

- [x] Mod : au seuil, demande d'écrire `state.md` (réponse « state.md updated »), puis `/clear` + reprise (16/12, f363ee1).
- [x] Relecture Opus de f363ee1 : 4 points corrigés (4d9235f). Re-relecture de 4d9235f : fusionnable ; sonde réelle : le `turn.start` du tour lancé par le mod porte bien le texte de la demande (16/12).
- [ ] Fusion par Gabriel, puis `chezmoi apply ~/.claude/mods/relais` sur les autres machines (appliqué ici).
- [ ] Essai réel : au prochain relais, toast « writing state.md », réponse « state.md updated », puis reprise.

## Next step
Gabriel fusionne la PR, puis essai réel au prochain relais.

## Decisions
- Sortie de secours si la demande ne lance jamais de tour (mod bloqué en écriture) : pas codée, cas non provoqué ; à décider par Gabriel.

## En cours
Rien.

## Pour l'utilisateur, non lu
- Question : si la demande d'écriture est retirée de la file sans lancer de tour, le mod reste en écriture et écarte tes messages jusqu'à la fin de la session (seul `/clear` à la main ou une nouvelle session en sort). Cas non provoqué par le relecteur. Options : (a) l'accepter pour l'instant (reco, minimal) ; (b) coder la sortie : un `turn.start` principal sans la demande, après son envoi, fait revenir en armé.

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
