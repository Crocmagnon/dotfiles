# `veille` : mettre le PC en veille quand les sessions Claude ont fini

Approuvé par Gabriel le 31/12/2026.

## But

Le soir, Gabriel laisse des sessions Claude travailler et veut que le PC se mette en veille une fois qu'elles ont fini
ou qu'elles l'attendent. Jusqu'ici il le demandait à une session, qui réécrivait un script à chaque fois et devait garder
son accord malgré relais. La commande `veille` fait la même chose sans Claude, toujours de la même façon, et s'annule.

## Approches

- **Commande sans Claude (retenue)** : aucun accord à garder, aucun conflit avec relais, aucun token. Les trois
  dernières nuits se décident avec des règles fixes.
- **Skill ou agent** : lit mieux les cas ambigus, mais il faut une session sans relais, son accord, et des tokens.
- **Unité systemd** : survit à la fermeture de l'onglet, mais s'annule moins simplement qu'un Ctrl-C.

## Règles, et ce qui les justifie

| Vu | Règle |
|---|---|
| 29/12 à 1 h 48 : session inactive avec une commande de fond | un shell lancé par une session compte comme du travail |
| 01/01 : une commande de fond attend la fermeture d'issues confiées à des sessions arrêtées, le PC reste allumé toute la nuit | un shell ne compte plus après 2 h sans activité dans aucune session ; sur 1288 commandes de fond, le plus long silence avant une fin est de 1 h 17 (31/12) |
| 30/12 : un sous-agent lancé avant un `/clear` écrit sous l'ancien identifiant | l'activité est la dernière entrée écrite dans une transcription, toutes sessions et sous-agents compris |
| 31/12 : Claude Code touche environ chaque heure le fichier d'une session inactive, sans rien y écrire | c'est la date de l'entrée qui compte, pas celle du fichier |
| 31/12 : `rust-analyzer` pris pour du travail | seuls les enfants directs dont la commande lit `.claude/shell-snapshots/` comptent |
| 5/12 : rappel de veille encore armé au retour de Gabriel | si le PC s'est endormi pendant la surveillance, elle s'arrête |

- Calme : aucune session `busy` (ni d'état inconnu), aucune commande de fond (état `shell` ou processus) sauf après 2 h
  sans activité, et 15 min sans activité. `idle` et `waiting`
  (demande d'autorisation) comptent comme arrêtées. Les silences des vraies sessions au travail sans commande en cours
  restent sous 10 min, à une exception près (30 min, le 4/12, sur 1663 sous-agents).
- Annonce : notification avec la date et l'heure et un bouton « Annuler », 2 min de délai, puis `systemctl suspend`.
  Si le travail reprend pendant ce délai, la surveillance continue.
- Une observation qui échoue (format interne changé) compte comme du travail et s'affiche dans l'onglet.
- Annulation : Ctrl-C dans l'onglet, ou le bouton.
- Toutes les sessions de la machine comptent. Pas d'option.
- Machines perso Arch seulement.

## Limites acceptées

- Une commande de fond oubliée (serveur de dev) garde le PC allumé 2 h de plus.
- Un calcul de plus de 2 h, seul et sans rien écrire dans une session, est suspendu puis reprend au réveil.
- Une session qui attend un réveil programmé ou la fin d'un quota, sans commande en cours, passe pour arrêtée.
- Pas de résumé de ce qui attend Gabriel.

## Plus tard, si le besoin se montre

- Une heure limite (« au plus tard à 1 h », demandé une fois le 4/12).
- Ignorer une session ou une commande de fond précise.
