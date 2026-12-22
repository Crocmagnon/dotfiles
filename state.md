# Rétro du 22/12/2026 : PR 126 fusionnée, PR 127, 128 et sia-skills 89 à fusionner

Worktree principal du sujet : `~/.local/share/chezmoi-retro-audit` (pas le clone principal), branche `retro-2026-12-22-audit`.
Pages : rétro https://claude.ai/artifact/Lj3ZQtGecpSUMHLU15NWdg, audit https://claude.ai/artifact/5sjRiajdNdCQaTPMN6fEVr.
Fichiers locaux au serveur : `~/.local/share/retro-2026-12-22/` (`rapport.md`, `decisions.md`, diffs).

| PR | Worktree (`~/.local/share/…`) | Branche |
|---|---|---|
| https://github.com/Crocmagnon/dotfiles/pull/127 (audit) | `chezmoi-retro-audit` | `retro-2026-12-22-audit` |
| https://github.com/Crocmagnon/dotfiles/pull/128 (relais : `/relais` et chemin de `state.md`) | `chezmoi-relais` | `relais-manual-and-path` |
| sia-skills, PR 89 sur Stash | `sia-skills-audit` | `dev/gaugendr/prompt-audit` |

- [x] Mesures, propositions, audit des consignes (22/12)
- [x] PR 126 relue, fusionnable sur `cd65a4c` (ex-`5d15092`, même contenu) ; ensuite seul `state.md` a changé
- [x] Historique de la PR 126 réécrit pour retirer un prénom (22/12)
- [x] PR 126 fusionnée (`303bd20`, 22/12), cibles appliquées sur le serveur ; reste `chezmoi update` par Gabriel sur le portable du bureau
- [ ] PR 127 : relue, sortie du brouillon, rebasée sur `main` (`2b68bd5`, range-diff identique, 22/12) ; revérification en cours, puis fusion par Gabriel
- [ ] PR 128 (relais) : relue, sortie du brouillon, rebasée sur `main` (`adc645e`, range-diff identique, 22/12) ; revérification en cours, puis fusion et essai par Gabriel
- [ ] PR sia-skills 89 : relue, fusionnable sur `4a9de23`, sortie du brouillon (22/12), pas de CI sur ce dépôt ; restent l'accord de Gabriel sur les exemples Renovate et la fusion
- [ ] Chantier à part : ranger les clones du bureau selon leur remote (D1)
- [ ] Retrait des worktrees (`chezmoi-retro-1222` retiré le 22/12, restent trois), suppression des deux pages proposée

**Next step** : lire le verdict de la revérification des PR 127 et 128 après leur rebase, puis attendre Gabriel (points 1 et 2 ci-dessous). Après chaque fusion : `chezmoi diff`, `chezmoi apply` des cibles touchées (sauf `~/.claude/settings.json`), rebase de l'autre PR.

## Decisions
- Détail de l'audit dans `decisions.md`. Réponses du 22/12 : `state.md` local au bureau accepté ; S9 devient « Ask before deploying, publishing or releasing. » ; le relais cite le chemin de `state.md`, et une commande le déclenche à la main ; l'autorisation de retrait des worktrees suit la règle Cleanup ; D1 à part, sans autre session ouverte, serveur puis portable, en rangeant aussi `github` dans `github.com` et les deux clones isolés (`aquaproj`, `gpio-esi`).
- D1, inventaire du serveur : 172 clones sous `ovh`, 22 sous `github`, 7 worktrees liés (plus ceux de ce sujet), 102 dossiers `~/.claude/projects` à renommer.
- `/autocompact` affiche bien 300 000 avec Opus 5.6 (vérifié par Gabriel).
- `~/.claude/settings.json` : c'est Gabriel qui l'applique.
- Le nom d'hôte de la forge du bureau n'est en clair nulle part dans ce dépôt public : ne pas l'écrire dans `retro/SKILL.md` ni les tests pour D1.

## En cours
Relecteur Opus `ac44d9633f3fb68a9` : revérifie les têtes rebasées `2b68bd5` (PR 127) et `adc645e` (PR 128). Réutilisable par `SendMessage` : PR 128 `ac44d9633f3fb68a9`, PR 89 `aa5107f5c70a6f159`.

## Pour l'utilisateur, non lu
1. Fusionner les PR 127 et 128, dans l'ordre qu'il veut (elles ne se gênent pas).
2. Question en attente : les exemples Renovate (section « Examples » de `skills/sia-renovate-unblock/SKILL.md`, PR 89) lui vont-ils ? Il voulait garder un exemple de redémarrage et voir le diff. Cinq exemples montrés : redémarrage suffisant, deux blocages de suite, tidy manquant, openai-go v4 (tests en TLS), PR en retard sur sa cible (corrigé ensuite : rebase Stash, et non plus lancement du workflow `renovate`), avec le chapeau « Patterns to recognise, not rules. » Reco : oui. Pas de fusion de la 89 avant sa réponse.
3. PR 128 (relais), après fusion et `chezmoi apply` : essayer `/relais` en vrai (la relecture l'a vu encore disponible après un `/clear`, avec Haiku). Tapé pendant un tour, il part à la fin du tour et les messages tapés entre-temps sont retenus jusqu'après la reprise. Ne pas taper `/clear` juste après `/relais` : `state.md` ne serait pas réécrit.
4. Sur les machines perso : `claude mcp list` hors du dossier Home Assistant ne doit pas afficher `home-assistant` (la PR 127 supprime le script qui le retirait).
5. Déjà dit : les anciens commits de la PR 126 (avec le prénom) restent lisibles sur GitHub par leur SHA ; seul le support GitHub peut les purger.

## À observer
- Relais, soupçon non reproduit et antérieur à la PR 128 : un `/clear` tapé pendant la phase d'écriture ne remettrait pas le mod en armé (`register.ts:172-178`), alors que l'ADR du 16/12 le dit.
- Relais : un chemin de `state.md` mis en forme (gras, guillemets, chevrons) n'est pas reconnu, et la reprise part alors sans chemin, sans toast. Pas vu en vrai ; à corriger si ça arrive.
- Après la fusion de sia-skills 89 : la règle du bureau (`encrypted_gabriel-workflow-work.md.tmpl`) cite encore le « ask first » de l'équipe, qui n'existera plus. Mot à retirer.
- Un message tapé pile pendant la fin du tour qui déclenche le relais pourrait être perdu par le `/clear`. Reco : observer avant de corriger.
