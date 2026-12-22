# Rétro du 22/12/2026 : attend la décision de Gabriel

Page : https://claude.ai/artifact/Lj3ZQtGecpSUMHLU15NWdg (chiffres, incidents, deux propositions).

- [x] Mesures, changelog, Readeck, article de claude.dev, règles (22/12)
- [ ] Gabriel tranche les deux propositions
- [ ] PR dotfiles (branche + relecture indépendante), PR sia-skills si l'audit y trouve quelque chose

**Next step** : appliquer ce que Gabriel retient ; rien n'est modifié avant.

## Pour l'utilisateur, non lu
1. Au bureau, ne plus commiter `state.md` : ligne dans le gitignore global des machines de travail (`dot_config/git/ignore`, à passer en template), paragraphe « team repositories » de la règle Relay remplacé par une phrase, règle Cleanup assouplie (un `state.md` sans rien d'ouvert ne bloque plus le retrait du worktree), spec du 13/12 révisée. Il l'a demandé deux fois (21/12, 22/12). Reco : oui.
2. Audit des consignes pour Opus 5.6 : `/doctor prompt-audit`, paragraphes Krohnkite et relais de `CLAUDE.md` vers `docs/`, une ligne dans la skill `retro`. Reco : oui, après la 1.
3. À vérifier par lui : `/autocompact` affiche-t-il toujours 300 000 avec Opus 5.6 ?

## À observer
- Un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.
