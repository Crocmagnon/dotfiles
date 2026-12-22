# `/relais` revient, et la reprise cite le chemin de state.md

Date: 2026-12-22 · Status: accepted

## Contexte

La refonte du 13/12 (`docs/plans/2026-12-13-sessions-jetables-design.md`) avait retiré la commande
`/relais` : un `/clear` tapé à la main devait suffire. Depuis le 16/12
(`2026-12-16-relais-redemande-state-md.md`), le relais fait réécrire `state.md` avant le `/clear` ;
un `/clear` tapé ne le fait pas. Par ailleurs, quand le sujet vit dans un worktree rejoint par un
`cd` du shell, la session reprise repart du clone principal et y lit un autre `state.md`.

## Décision

- `/relais` déclenche la même séquence que le seuil, sans l'attendre, même pendant un tour.
- La demande d'écriture fait répondre le chemin absolu du `state.md` écrit ; la reprise le cite.
  Sans chemin reconnu, la reprise reste celle d'avant.

## Options écartées

- `/cd` vers le dossier du `state.md` : le chemin cité suffit à la session reprise.
- Couvrir aussi le `/clear` tapé à la main : `/relais` est là pour ça.
- Accepter le chemin mis en forme (guillemets, gras, chevrons, lien) : pas vu dans les essais
  réels ; à reprendre si une reprise sans chemin se produit.

## Conséquences

`/relais` suivi d'un `/clear` tapé pendant le même tour : le `/clear` passe avant la demande,
`state.md` n'est pas réécrit et la reprise cite la conversation neuve ouverte par ce `/clear`, pas
l'ancienne (à retrouver par `/resume`).

Constaté en essai réel le 22/12 : Échap pendant que la demande est en file la fait rejeter, et le
mod revient en armé. Le blocage accepté le 16/12 ne vaut donc pas pour ce cas.
