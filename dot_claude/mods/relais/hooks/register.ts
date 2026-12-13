// Relais automatique, repris de « My agents run /clear on their own » (Thomas Pierrain, 09/11/2026) :
// https://medium.com/@tpierrain/my-agents-run-clear-on-their-own-5d7727180b43
// et de l'épisode 2, « A good harness makes /clear free » :
// https://medium.com/@tpierrain/a-good-harness-makes-clear-free-5f22c0e01d34
import type { Register } from 'claude-code'

const MARGIN = 40_000
// Un message retenu garde l'origine qu'il avait : celui de la personne revient comme tapé, tout autre
// (pair, notification de tâche) revient sous le nom du mod, jamais comme les mots de la personne.
type Held = { text: string; kind: string }
type State = {
  phase: 'armed' | 'clearing' | 'resumed'
  base?: number
  held?: Held[]
}
const HUMAN = new Set(['composer', 'bridge'])

const resumePrompt = (previousId: string) => `let's resume (previous conversation: ${previousId})`

const resend = ($: any, h: Held) =>
  $.prompt.submit(
    HUMAN.has(h.kind) ? { text: h.text, asUser: true } : { text: `(held during the relay, sent by ${h.kind}) ${h.text}` },
  )

// Repasse à l'état armé sur `base` et renvoie les messages retenus, chacun sur son propre tour d'horloge.
function rearm($: any, held: Held[] = [], base: number | undefined, set: (v: State) => void) {
  set({ phase: 'armed', base })
  for (const h of held) $.clock.after(0, () => void resend($, h).catch(() => undefined))
}

// Vide la conversation puis reprend ; l'état est relu à chaque étape pour ne pas perdre un message retenu entre-temps.
// Le module n'accepte `$` que dans des fonctions déclarées ici, d'où `get` et `set` pour l'état de la session.
function clear($: any, previousId: string, get: () => State, set: (v: State) => void) {
  $.clock.after(0, async () => {
    let step = '/clear failed'
    try {
      await $.command.run({ command: 'clear' })
      set({ ...get(), phase: 'resumed' })
      step = 'resume prompt failed after /clear'
      await $.prompt.submit({ text: resumePrompt(previousId), asUser: true })
    } catch (err) {
      $.ui.toast(`relay: ${step}: ${err instanceof Error ? err.message : String(err)}`)
      rearm($, get().held, get().base, set)
    }
  })
}

export const register: Register = (on, options) => {
  const seuil = Number(options.seuil)
  // État propre à la session : une variable du module vit autant que la session et survit à /clear
  // (vérifié le 12/12/2026) ; sous une clé de $.store il serait partagé entre sessions et persistant.
  let state: State = { phase: 'armed' }
  const from = (base: number) => Math.max(seuil, base + MARGIN)

  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    if (e.agentId) return result
    const usage = await $.session.usage()
    // Lu après l'attente : un message tapé pendant `usage()` a pu être retenu entre-temps.
    const s = state
    const tokens = usage.context.tokens
    const note = (text: string) => $.ui.toast(`relay: ${text}`)
    if (tokens === undefined) {
      // Sans taille, ni base ni seuil : le tour est sauté.
      if (s.phase !== 'clearing') note('context size unknown, turn skipped')
    } else if (s.phase === 'resumed' || s.base === undefined) {
      rearm($, s.held, tokens, (v) => (state = v))
      note(s.phase === 'resumed' ? `resumed, new base ${tokens}, relay from ${from(tokens)}` : `base ${tokens}, relay from ${from(tokens)}`)
    } else if (s.phase === 'armed' && e.reason === 'answer' && tokens >= from(s.base)) {
      // state.md est déjà à jour : la règle « Relay » le réécrit avant chaque fin de tour de la main.
      state = { ...s, phase: 'clearing' }
      note(`clearing at ${tokens} (threshold ${from(s.base)})`)
      // Lu avant le /clear : après, c'est l'id de la conversation neuve.
      let id: string
      try {
        id = await $.session.id()
      } catch (err) {
        note(`session id unavailable, relay skipped: ${err instanceof Error ? err.message : String(err)}`)
        rearm($, state.held, state.base, (v) => (state = v))
        return result
      }
      clear($, id, () => state, (v) => (state = v))
    }
    return result
  })

  on('prompt.submit', async ($, e, next) => {
    if ((e.origin.kind === 'plugin' && e.origin.name === $.plugin.name) || e.origin.kind === 'sdk' || e.command) return next(e)
    if (state.phase !== 'clearing') return next(e)
    state = { ...state, held: [...(state.held ?? []), { text: e.text, kind: e.origin.kind }] }
    return { drop: 'Relay in progress: your message will be sent again right after the resume.' }
  })
}
