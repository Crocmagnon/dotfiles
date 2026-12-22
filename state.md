# Rétro du 22/12/2026 : tout est fusionné sauf la petite PR 129

Worktree : `~/.local/share/chezmoi-ask-first` (pas le clone principal), branche `rules-drop-ask-first`, PR https://github.com/Crocmagnon/dotfiles/pull/129.
Pages : rétro https://claude.ai/artifact/Lj3ZQtGecpSUMHLU15NWdg, audit https://claude.ai/artifact/5sjRiajdNdCQaTPMN6fEVr.
Fichiers locaux au serveur : `~/.local/share/retro-2026-12-22/` (`rapport.md`, `decisions.md`, diffs).

- [x] PR 126 (`303bd20`), 127 (`8df81ca`), 128 (`925b269`) et sia-skills 89 fusionnées (22/12), appliquées sur le serveur, sauf `~/.claude/settings.json` (Gabriel) ; tests du mod déployé : 54 réussis
- [ ] PR 129 : mention du « ask first » retirée de la règle du bureau ; relecture, sortie du brouillon, fusion par Gabriel
- [ ] Essai de `/relais` par Gabriel dans une vraie session
- [ ] Machines de Gabriel : `chezmoi update` (portable du bureau, machines perso), skills de l'équipe sur le portable
- [ ] Suppression des deux pages, à proposer à Gabriel
- [ ] Chantier à part : ranger les clones du bureau selon leur remote (D1)

**Next step** : verdict de la relecture de la PR 129, la sortir du brouillon, attendre sa fusion. Ensuite, dans le clone principal : `git restore state.md dot_claude/rules/personal/encrypted_gabriel-workflow-work.md.tmpl` (même contenu que la PR, déjà appliqué), `git merge --ff-only origin/main`, retirer le worktree.

## Decisions
- Détail de l'audit dans `decisions.md`. Réponses du 22/12 : `state.md` local au bureau accepté ; S9 devient « Ask before deploying, publishing or releasing. » ; le relais cite le chemin de `state.md`, et une commande le déclenche à la main ; l'autorisation de retrait des worktrees suit la règle Cleanup ; D1 à part, sans autre session ouverte, serveur puis portable, en rangeant aussi `github` dans `github.com` et les deux clones isolés (`aquaproj`, `gpio-esi`).
- D1, inventaire du serveur : 172 clones sous `ovh`, 22 sous `github`, 7 worktrees liés (plus ceux de ce sujet), 102 dossiers `~/.claude/projects` à renommer.
- `/autocompact` affiche bien 300 000 avec Opus 5.6 (vérifié par Gabriel).
- `~/.claude/settings.json` : c'est Gabriel qui l'applique.
- Le nom d'hôte de la forge du bureau n'est en clair nulle part dans ce dépôt public : ne pas l'écrire dans `retro/SKILL.md` ni les tests pour D1.

## En cours
Relecteur Opus `ac44d9633f3fb68a9` (`SendMessage`) : relit la PR 129 sur `69ea4b1`.

## Pour l'utilisateur, non lu
1. Appliquer `~/.claude/settings.json` lui-même sur le serveur : `chezmoi apply ~/.claude/settings.json`.
2. Essayer `/relais` dans une nouvelle session (le mod est déployé) : `state.md` réécrit, conversation vidée, reprise qui cite le bon `state.md`. Une deuxième fois après la reprise. Ne pas taper `/clear` juste après `/relais`.
3. Portable du bureau : `git pull` et `./install.sh claude` dans `sia-skills`, puis `chezmoi update`.
4. Machines perso : après `chezmoi update`, `claude mcp list` hors du dossier Home Assistant ne doit pas afficher `home-assistant` (la PR 127 a supprimé le script qui le retirait).
5. Supprimer les deux pages (rétro, audit) ? Question posée, reco : oui.

## À observer
- Relais, soupçon non reproduit et antérieur à la PR 128 : un `/clear` tapé pendant la phase d'écriture ne remettrait pas le mod en armé (`register.ts:172-178`), alors que l'ADR du 16/12 le dit.
- Relais : un chemin de `state.md` mis en forme (gras, guillemets, chevrons) n'est pas reconnu, et la reprise part alors sans chemin, sans toast. Pas vu en vrai ; à corriger si ça arrive.
- Un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.
