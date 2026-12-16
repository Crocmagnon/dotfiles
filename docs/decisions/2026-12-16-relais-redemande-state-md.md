# Le relais redemande state.md avant le /clear

Date: 2026-12-16 · Status: accepted

## Contexte

Depuis le 13/12 (`docs/plans/2026-12-13-sessions-jetables-design.md`), le mod `relais` lance
`/clear` dès la fin du tour qui atteint le seuil, sans écrire `state.md` : la règle « Relay »
demande au modèle de le réécrire avant chaque fin de tour. Le risque d'oubli avait été accepté,
à revoir s'il se produisait. Il s'est produit : le modèle oublie parfois, et la reprise repart
d'un `state.md` périmé.

## Décision

Au seuil, le mod envoie d'abord, sous son nom, une demande de réécrire `state.md` selon la règle
« Relay », puis de répondre « state.md updated ». Quand ce tour finit normalement (`answer`), il
lance `/clear` et la reprise, sans attendre Gabriel. S'il finit autrement (Échap, erreur, refus) ou
si la demande échoue, le mod revient en armé, sur la même base : le tour suivant au-dessus du seuil
redemande. Les messages arrivés pendant l'écriture sont retenus comme pendant le `/clear`.

## Options écartées

- Garder l'acceptation du risque : l'oubli arrive vraiment.
- Hook de fin de tour qui refuse de rendre la main tant que `state.md` n'a pas changé : coûte un
  aller-retour à chaque tour, et bloque les tours où la règle dit de ne rien écrire (pas de sujet
  en cours).
- Revenir à l'ancienne phase d'écriture complète (attente du message suivant, limite dure,
  `/relais`) : seule la demande d'écriture manquait.

## Conséquences

Un tour de plus par relais, quelques milliers de tokens. Un message envoyé entre la fin du tour au
seuil et l'envoi de la demande peut démarrer un tour qui sera pris pour le tour d'écriture : le
`/clear` part alors après lui (la règle « Relay » lui a aussi fait écrire `state.md`).
