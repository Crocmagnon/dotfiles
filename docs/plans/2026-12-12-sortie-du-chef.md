# Sortie du chef : ordre des étapes

Suite de l'étude `2026-12-12-facons-de-travailler-etude.md` (approche 1, sessions natives seules) et
du relais (`2026-12-12-relais-phase0.md`, actif partout depuis dotfiles#96). Décidé avec Gabriel le
12/12 ; l'ordre remplace celui des phases 1 à 4 de l'étude.

## État

- Étapes 1 et 2 faites (12/12 ; dotfiles#97, et #98 pour la règle du rasoir d'Occam, fusionnées et
  appliquées).
- Étape 3 faite (12-13/12) : propositions dans `2026-12-12-distillation-board.md`, décidées par
  Gabriel ; bases archivées dans `~/pCloudDrive/Archives` (`2026-12-12 - chef-board maison.db`,
  `2026-12-11 - chef-board bureau.db`, `2026-12-12 - chef-board distillation JSON/`).
- Étape 4 : skill `retro` fusionnée (dotfiles#105). Première rétro : Gabriel la fait au bureau.
- Étape 5 faite (13/12) :
  - code retiré de dotfiles (dotfiles#108), avec un script `run_once` qui, avant le retrait des
    fichiers, désactive les unités et la config `tailscale serve` sur les desktops Arch, la ligne
    cron et le serveur sur le serveur du travail ; `session-age.py` laisse la taille du contexte au
    relais et `sessionMaxContext` disparaît (dotfiles#109) ;
  - les 11 worktrees du chef supprimés (tous fusionnés) ;
  - claude-chef-ui (qui porte aussi `chef-board`) : note d'expérience terminée dans le README
    (claude-chef-ui#290), dépôt GitHub archivé ;
  - archivés dans `~/pCloudDrive/Archives` puis supprimés : `~/.local/state/claude-chef-ui` du
    desktop (bases seules, sans clé ni certificat) et le dossier local du chef
    `~/Projects/github.com/Crocmagnon/chef-board` (avec son historique git).
- Reste : `chezmoi update` sur le laptop et au bureau ; au bureau, vérifier qu'aucun chef ne tourne
  (`claude agents`), retrouver la session `setup-delegation`, et archiver
  `~/.local/state/claude-chef-ui` et `~/Projects/local/gaugendr/chef` de la même façon.
- Une fois appliqué sur les quatre machines et toutes les sessions relancées : retirer
  `run_once_before_claude-chef-ui-retrait.sh.tmpl`, les entrées de `.chezmoiremove` ajoutées par
  dotfiles#108 (chef et claude-chef-ui, `claude-usage` compris) et celles de Caddy pour
  claude-chef-ui, et l'argument `--context` toléré par `session-age.py`.

## Étapes

1. **Arrêter** (fait le 12/12) : session chef arrêtée (scope `claude-chef-1796832520`, avec la stack
   reader-hub locale qu'elle portait), `claude-chef-ui` et `claude-chef-ui-tailscale` désactivés et
   arrêtés (`systemctl --user disable --now`). Les `run_onchange` ne les réactivent que si leur
   contenu change. La base reste : `~/.local/state/claude-chef-ui/board.db`.
2. **PR « règles »** (dotfiles, règles perso ; phase 2 de l'étude et partie règles de la phase 4) :
   - règle de modèles, décision de Gabriel du 12/12 : les sessions avec lesquelles Gabriel interagit
     sont sur Opus ; elles délèguent l'implémentation à des sous-agents Sonnet et la relecture à des
     sous-agents Opus (remplace la règle du board `relectures-modele`, confirme `diagnostic-opus`) ;
   - ménage, tangentes, « à tester » (maison, bureau, 3D) ;
   - retrait de ce qui suppose le chef (accords relayés) ;
   - la consigne d'état et de reprise est déjà dans les règles perso (section `Relay`, `state.md`,
     dotfiles#96) : rien à ajouter.
3. **Distillation de la base**, relue par Gabriel avant toute écriture : un document de propositions
   par dépôt, publié en artifact. Pour chaque règle (33), note (26), friction (113) et carte ouverte
   (≈ 20) : règle de permission, `CLAUDE.md` du dépôt, issue, ou rien. Les délégations retenues
   deviennent les PR de permissions de chaque dépôt (phase 1 de l'étude à la maison ; au bureau, sur
   la machine du bureau). Les cartes `chef-*` sont sans objet.
4. **Skill `retro`** (phase 3 de l'étude), puis une première rétro.
5. **Sort du code** : chef-board, claude-chef-ui, dans dotfiles `agents/chef.md`, `roles/`, les
   unités et scripts `run_onchange` de claude-chef-ui, `chef.fish`, la statusline, l'entrée
   `.chezmoidata/claude-chef-ui.yaml`, le lien SSH ; clore dotfiles#87 (délégations C) et la
   session `setup-delegation`. Supprimer ou archiver : décision de Gabriel.

L'étape 2 ne dépend pas de la 3.
