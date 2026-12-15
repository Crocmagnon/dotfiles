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

# Sujet parallèle : donner un token de prod à Claude sans l'historique (15/12)

Idée : Claude demande le token, un panneau s'ouvre avec l'URL `__token` de l'appli/env, Gabriel colle, Claude l'utilise sans le voir. Workflow validé par Gabriel ; destination : sia-skills (partage équipe).

- [x] État de l'art (15/12) : mods existants. Meilleur candidat : `YouHyuksoo/secret-input` (MIT, 0.3.0, ~470 lignes, un seul commit visible) : outil `request_secret(name, reason)`, panneau masqué, valeur en mémoire seule, `'{{secret:NAME}}'` substitué dans Bash, sortie masquée. Autres : `SaharCarmel/claude-secrets` (presse-papiers macOS, détection du collage dans le chat, fichiers `~/.claude-secrets`), `Rixmerz/hide` (trousseau OS), `secret-pane` (bengous, non examiné). Clones : scratchpad `repos/`.

## Next step
- Réponse de Gabriel : réutiliser secret-input (vendu dans sia-skills à un commit relu + une table appli/env → URL dans une skill qui dit à Claude de mettre l'URL dans `reason`), ou construire le nôtre. Puis essai local (`claude --plugin-dir`) et audit du code par un relecteur indépendant.

## Pour l'utilisateur, non lu
- Recommandation : réutiliser secret-input plutôt que reconstruire (voir réponse du 15/12).
