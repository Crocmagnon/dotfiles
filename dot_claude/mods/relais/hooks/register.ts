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
  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    if (e.agentId) return result
    const key = `relay:${await $.session.root()}`
    const s = ((await $.store.get(key)) as State | undefined) ?? { phase: 'armed' }
    const tokens = (await $.session.usage()).context.tokens ?? 0

    if (s.phase === 'writing' && e.reason !== 'answer') {
      // Échap, erreur ou refus : l'état n'a pas été écrit, on ne vide pas la conversation.
      await $.store.set(key, { phase: 'armed', base: s.base })
      for (const text of s.held ?? []) $.clock.after(0, () => void $.prompt.submit({ text, asUser: true }))
    } else if (s.phase === 'writing') {
      await $.store.set(key, { ...s, phase: 'clearing' })
      $.clock.after(0, async () => {
        try {
          await $.command.run({ command: 'clear' })
          await $.store.set(key, { ...s, phase: 'resumed' })
          await $.prompt.submit({ text: "let's resume", asUser: true })
        } catch (err) {
          const held = (((await $.store.get(key)) as State | undefined)?.held ?? [])
          await $.store.set(key, { phase: 'armed', base: s.base })
          $.ui.toast(`relay: /clear failed: ${err instanceof Error ? err.message : String(err)}`)
          for (const text of held) await $.prompt.submit({ text, asUser: true }).catch(() => undefined)
        }
      })
    } else if (s.phase === 'resumed' || s.base === undefined) {
      await $.store.set(key, { phase: 'armed', base: tokens })
      for (const text of s.held ?? []) $.clock.after(0, () => void $.prompt.submit({ text, asUser: true }))
    } else if (s.phase === 'armed' && tokens >= Math.max(seuil, s.base + MARGIN)) {
      await $.store.set(key, { ...s, phase: 'writing' })
      $.clock.after(0, () => void $.prompt.submit({ text: HANDOVER }))
    }
    return result
  })

  on('prompt.submit', async ($, e, next) => {
    if (e.origin.kind === 'plugin' || e.command) return next(e)
    const key = `relay:${await $.session.root()}`
    const s = ((await $.store.get(key)) as State | undefined) ?? { phase: 'armed' }
    if (s.phase !== 'writing' && s.phase !== 'clearing') return next(e)
    await $.store.set(key, { ...s, held: [...(s.held ?? []), e.text] })
    return { drop: 'Relay in progress: your message will be sent again right after the resume.' }
  })
}
