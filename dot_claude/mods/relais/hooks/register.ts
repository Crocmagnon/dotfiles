// Relais automatique, repris de « My agents run /clear on their own » (Thomas Pierrain, 09/11/2026) :
// https://medium.com/@tpierrain/my-agents-run-clear-on-their-own-5d7727180b43
import type { Register } from 'claude-code'

const MARGIN = 40_000
type State = { phase: 'armed' | 'writing' | 'clearing' | 'resumed'; base?: number; held?: string[] }

const HANDOVER =
  'The conversation is getting long. Update state.md in ten lines at most: ' +
  'what is settled, what was tried and failed, and the exact next step. ' +
  'Then answer "state.md updated" and nothing else.'

export const register: Register = (on, options) => {
  const seuil = Number(options.seuil)
  // État propre à la session : une variable du module vit autant que la session et survit à /clear
  // (vérifié le 12/12/2026) ; sous une clé de $.store il serait partagé entre sessions et persistant.
  let state: State = { phase: 'armed' }
  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    if (e.agentId) return result
    const s = state
    const tokens = (await $.session.usage()).context.tokens ?? 0

    if (s.phase === 'writing' && e.reason !== 'answer') {
      // Échap, erreur ou refus : l'état n'a pas été écrit, on ne vide pas la conversation.
      state = { phase: 'armed', base: s.base }
      for (const text of s.held ?? []) $.clock.after(0, () => void $.prompt.submit({ text, asUser: true }))
    } else if (s.phase === 'writing') {
      state = { ...s, phase: 'clearing' }
      $.clock.after(0, async () => {
        try {
          await $.command.run({ command: 'clear' })
          state = { ...s, phase: 'resumed' }
          await $.prompt.submit({ text: "let's resume", asUser: true })
        } catch (err) {
          const held = state.held ?? []
          state = { phase: 'armed', base: s.base }
          $.ui.toast(`relay: /clear failed: ${err instanceof Error ? err.message : String(err)}`)
          for (const text of held) await $.prompt.submit({ text, asUser: true }).catch(() => undefined)
        }
      })
    } else if (s.phase === 'resumed' || s.base === undefined) {
      state = { phase: 'armed', base: tokens }
      for (const text of s.held ?? []) $.clock.after(0, () => void $.prompt.submit({ text, asUser: true }))
    } else if (s.phase === 'armed' && tokens >= Math.max(seuil, s.base + MARGIN)) {
      state = { ...s, phase: 'writing' }
      $.clock.after(0, () => void $.prompt.submit({ text: HANDOVER }))
    }
    return result
  })

  on('prompt.submit', async ($, e, next) => {
    if (e.origin.kind === 'plugin' || e.command) return next(e)
    const s = state
    if (s.phase !== 'writing' && s.phase !== 'clearing') return next(e)
    state = { ...s, held: [...(s.held ?? []), e.text] }
    return { drop: 'Relay in progress: your message will be sent again right after the resume.' }
  })
}
