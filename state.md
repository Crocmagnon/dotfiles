# Rétro du 22/12/2026 : PR 126 en relecture, audit des consignes à trancher

Worktree `~/.local/share/chezmoi-retro-1222`, branche `retro-2026-12-22`, PR https://github.com/Crocmagnon/dotfiles/pull/126 (brouillon).
Pages : rétro https://claude.ai/artifact/Lj3ZQtGecpSUMHLU15NWdg, audit https://claude.ai/artifact/5sjRiajdNdCQaTPMN6fEVr.

- [x] Mesures et propositions, approuvées par Gabriel (22/12)
- [x] `state.md` local au bureau, ratio de refus dans la skill `retro`, Krohnkite et relais vers `docs/` (22/12, `7bee44d`, `a520bd5`, `9dd66ee`)
- [x] Audit des consignes pour Opus 5.6 (22/12), rien d'appliqué
- [ ] Relecture indépendante de la PR 126, correctifs en commits séparés
- [ ] Constats de l'audit retenus par Gabriel : dotfiles, puis PR sia-skills
- [ ] Fusion par Gabriel, puis `chezmoi apply` des cibles touchées, retrait du worktree, suppression des deux pages proposée

**Next step** : traiter le verdict de la relecture, puis les réponses de Gabriel.

## En cours
- Relecteur Opus de la PR 126 (`abd8ce06b6ff7fa07`) : premier verdict « fusionnable après retouches » sur `9dd66ee`, corrigé dans `5d15092`, revérification demandée. Si elle passe : sortir la PR du brouillon. À relancer avec la skill `relecture` s'il a disparu sans verdict.

## Pour l'utilisateur, non lu
1. Audit : diffs prêts dans `/home/gaugendr/.local/tmp/claude-1000/s/651314814057/scratchpad/audit/` (`dotfiles.diff` D1 à D5, `sia-skills.diff` S1 à S8 ; D2 et D3 à reporter à la main, `CLAUDE.md` a changé). Reco : tout prendre. À trancher en plus : D6 (reco oui), D7 (reco oui), S9 (à voir avec son auteur).
2. Reprise dans le mauvais dossier après `/clear` : la PR 124 (16/12) ne couvre que les sessions dont la racine a bougé (`claude -w`, `EnterWorktree`, `/cd`). Reste le cas d'un worktree créé en cours de session par `git wt-add` puis `cd` dans le shell : la racine reste le clone (vu le 21/12 à 9 h 11). Proposé : la demande d'écriture du mod réclame le chemin de `state.md` dans la réponse (`e.answer` au `turn.complete`), et la reprise le cite. Ne couvre pas un `/clear` tapé. Reco : oui.
3. `dot_claude/settings.json.tmpl:53` (autorisation de retrait des worktrees) dit encore « pas de `state.md` », la règle Cleanup dit désormais « pas de `state.md` au sujet encore ouvert ». Reco : aligner ; c'est une permission, donc son accord d'abord.
4. À vérifier par lui : `/autocompact` affiche-t-il toujours 300 000 avec Opus 5.6 ?
5. Conséquence de `state.md` local au bureau : un sujet en cours n'y passe plus du portable au serveur par git, sauf par le plan commité. Écrit dans la spec ; lui demander si ça lui va.

## À observer
- Un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.
