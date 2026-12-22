# Rétro du 22/12/2026 : PR 126 à fusionner, audit des consignes en partie tranché

Worktree `~/.local/share/chezmoi-retro-1222` (pas le clone principal, dont le `state.md` est plus vieux), branche `retro-2026-12-22`, PR https://github.com/Crocmagnon/dotfiles/pull/126 (relue, prête, sortie du brouillon).
Pages : rétro https://claude.ai/artifact/Lj3ZQtGecpSUMHLU15NWdg, audit https://claude.ai/artifact/5sjRiajdNdCQaTPMN6fEVr.
Fichiers locaux au serveur : `~/.local/share/retro-2026-12-22/` (`rapport.md`, `decisions.md`, `dotfiles.diff`, `sia-skills.diff`).

- [x] Mesures et propositions, approuvées par Gabriel (22/12)
- [x] `state.md` local au bureau, ratio de refus dans la skill `retro`, Krohnkite et relais vers `docs/` (22/12, `7bee44d`, `a520bd5`, `9dd66ee`)
- [x] Audit des consignes pour Opus 5.6 (22/12), rien d'appliqué
- [x] Relecture indépendante de la PR 126 : fusionnable sur `5d15092` ; ensuite seul `state.md` a changé
- [ ] Fusion de la PR 126 par Gabriel, puis `chezmoi apply` des cibles touchées ici (et par lui sur le portable du bureau)
- [ ] PR dotfiles : D2 à D7, plus les points 3 et 4 s'il dit oui ; relecture indépendante
- [ ] PR sia-skills : S1 à S5, S7, S8, plus S6 et S9 selon ses réponses ; relecture indépendante
- [ ] Chantier à part : ranger les clones du bureau selon leur remote (D1)
- [ ] Retrait du worktree, suppression des deux pages proposée

**Next step** : lire ses réponses aux questions ci-dessous ; une fois la PR 126 fusionnée, préparer les deux PR (elles n'attendent pas D1).

## Decisions
Réponses de Gabriel sur l'audit (22/12), détail dans `decisions.md` :
- D1 : ranger les clones du bureau selon leur remote plutôt qu'écrire une exception (renommer `ovh`, le reste à la main). D2 : appliquer. D3 : supprimer `run_onchange_after_claude-mcp.sh.tmpl` et corriger `CLAUDE.md`. D4 : supprimer la section. D5 : écrire « worktree git ». D6 : rebase d'une PR enfant avec `--force-with-lease` autorisé, maison et bureau (règles et `settings.json.tmpl`). D7 : pas de délégation d'une implémentation très courte.
- S1 à S5, S7, S8 : appliquer. S9 : retirer la phrase entière (question 2 posée ensuite).
- D2 et D3 se reportent à la main : `CLAUDE.md` a changé depuis `dotfiles.diff`.
- `~/.claude/settings.json` : c'est Gabriel qui l'applique.
- Le nom d'hôte de la forge du bureau n'est en clair nulle part dans ce dépôt public : ne pas l'écrire dans `retro/SKILL.md` ni les tests pour D1.

## En cours
Rien : aucune tâche de fond, les deux sous-agents (audit, relecture) ont rendu leur rapport.

## Pour l'utilisateur, non lu
Questions posées dans la dernière réponse, sans réponse :
1. S6 : la section « Examples » de la skill d'équipe de déblocage Renovate raconte six PR, plusieurs avec l'ancienne méthode (PR de remplacement) alors que la skill demande de corriger dans la PR Renovate. Ne garder que le cas openai-go v4 ? Reco : oui.
2. S9 : la phrase retirée demande aussi un accord avant de déployer, publier, installer ou pousser, pour toute l'équipe. Garder « Ask before deploying, publishing or releasing. » ou tout retirer ? Reco : garder la phrase courte.
3. D1 : inventaire du serveur : 172 clones sous `ovh`, 22 sous `github`, `aquaproj` et `gpio-esi` à la racine de `~/Projects`, 7 worktrees liés, 102 dossiers `~/.claude/projects` à renommer pour garder historique et mémoire. Chantier à part, sans autre session ouverte, serveur puis portable ? Ranger aussi `github` dans `github.com` et les deux isolés ? Reco : oui aux deux.
4. Reprise dans le mauvais dossier après `/clear` : la PR 124 (16/12) ne couvre que les sessions dont la racine a bougé (`claude -w`, `EnterWorktree`, `/cd`). Reste un worktree créé en cours de session puis rejoint par `cd` : la racine reste le clone (vu le 21/12 à 9 h 11). Proposé : la demande d'écriture du mod réclame le chemin de `state.md` dans la réponse (`e.answer` au `turn.complete`), la reprise le cite. Ne couvre pas un `/clear` tapé. Reco : oui.
5. `dot_claude/settings.json.tmpl:53` (autorisation de retrait des worktrees) bloque dès qu'un `state.md` existe, la règle Cleanup seulement si son sujet est ouvert. Aligner ? Reco : oui.
6. Au bureau, un sujet en cours ne passe plus du portable au serveur par git, sauf par le plan commité. Ça lui va ? À dire avant de fusionner la PR 126.
7. Le prénom d'un collègue est dans deux anciens commits de `state.md` de la branche (dépôt public), retiré du fichier. Squash, réécriture de la branche (refusée par le mode auto, à autoriser) ou laisser ? Reco : squash ; il reste visible dans les commits de la PR.
8. À vérifier par lui : `/autocompact` affiche-t-il toujours 300 000 avec Opus 5.6 ?

## À observer
- Un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.
