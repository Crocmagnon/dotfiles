// Relais automatique, repris de « My agents run /clear on their own » (Thomas Pierrain, 09/11/2026) :
// https://medium.com/@tpierrain/my-agents-run-clear-on-their-own-5d7727180b43
import type { Register } from 'claude-code'

const MARGIN = 40_000
// Un message retenu garde l'origine qu'il avait : celui de la personne revient comme tapé, tout autre
// (pair, notification de tâche) revient sous le nom du mod, jamais comme les mots de la personne.
type Held = { text: string; kind: string }
// `immediate` : le /clear part dès que state.md est écrit, sans attendre un message de la personne
// (limite dure, ou /relais tapé : elle a déjà lu la dernière réponse).
type State = {
  phase: 'armed' | 'writing' | 'ready' | 'clearing' | 'resumed'
  base?: number
  held?: Held[]
  startedAt?: number
  immediate?: boolean
  // Limite dure : la reprise fait répéter à la session la section « Pour Gabriel, non lu » de state.md.
  hard?: boolean
}
const HUMAN = new Set(['composer', 'bridge'])

const HANDOVER =
  'The conversation is getting long. Update state.md, keeping it short: ' +
  'what is settled, what was tried and failed, and the exact next step. ' +
  'Also keep whatever is needed to understand the user\'s reply to your last answer ' +
  '(for instance the options or the list you proposed). ' +
  'Then answer "state.md updated" and nothing else.'

// Le state.md écrit au seuil est périmé quand la limite dure est atteinte : il est réécrit, avec ce que la personne n'a pas lu.
const hardHandover = (sessionId: string) =>
  HANDOVER.replace('Then answer', 'Also add a section "Pour Gabriel, non lu" listing: questions waiting for the user, ' +
    'decisions you took without him, important results he has not seen yet (for instance from subagent reports), ' +
    `and the id of this conversation, ${sessionId}, so he can run \`claude --resume ${sessionId}\` to read it. ` +
    'Then answer')

const RESUME = "let's resume"
const RESUME_HARD =
  `${RESUME}. Start by repeating to the user the section "Pour Gabriel, non lu" of state.md, including the claude --resume line.`

const resend = ($: any, h: Held) =>
  $.prompt.submit(
    HUMAN.has(h.kind) ? { text: h.text, asUser: true } : { text: `(held during the relay, sent by ${h.kind}) ${h.text}` },
  )

// Vide la conversation puis reprend ; l'état est relu à chaque étape pour ne pas perdre un message retenu entre-temps.
// Le module n'accepte `$` que dans des fonctions déclarées ici, d'où `get` et `set` pour l'état de la session.
function clear($: any, get: () => State, set: (v: State) => void) {
  $.clock.after(0, async () => {
    try {
      const { hard } = get()
      await $.command.run({ command: 'clear' })
      set({ ...get(), phase: 'resumed' })
      await $.prompt.submit({ text: hard ? RESUME_HARD : RESUME, asUser: true })
    } catch (err) {
      const { held = [], base } = get()
      set({ phase: 'armed', base })
      $.ui.toast(`relay: /clear failed: ${err instanceof Error ? err.message : String(err)}`)
      for (const h of held) await resend($, h).catch(() => undefined)
    }
  })
}

export const register: Register = (on, options) => {
  const seuil = Number(options.seuil)
  // État propre à la session : une variable du module vit autant que la session et survit à /clear
  // (vérifié le 12/12/2026) ; sous une clé de $.store il serait partagé entre sessions et persistant.
  let state: State = { phase: 'armed' }
  const limite = Number(options.limite)
  const from = (base: number) => Math.max(seuil, base + MARGIN)
  // Toujours au-dessus du seuil, d'une marge : le temps d'écrire state.md avant la compaction automatique.
  const hard = (base: number) => Math.max(limite, from(base) + MARGIN)

  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'relais', description: 'Write state.md now, then /clear and resume' })
    return next(e)
  })

  on('command.run', { command: 'relais' }, async $ => {
    if (state.phase === 'writing' || state.phase === 'clearing') {
      $.ui.toast('relay: already in progress')
      return { text: 'Relay already in progress.' }
    }
    // L'état passe à writing au moment de l'envoi, pas avant : un turn.complete en attente d'usage() ne doit pas
    // prendre son propre tour pour la réponse à la demande d'écriture.
    $.clock.after(0, () => {
      if (state.phase === 'writing' || state.phase === 'clearing') {
        $.ui.toast('relay: already in progress')
        return
      }
      state = { ...state, phase: 'writing', immediate: true, hard: false }
      $.ui.toast('relay: writing state.md on request')
      void $.prompt.submit({ text: HANDOVER })
    })
    return { text: 'Relay started: writing state.md.' }
  })

  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    if (e.agentId) return result
    const wasWriting = state.phase === 'writing'
    const usage = await $.session.usage()
    // Lu après l'attente : un message tapé pendant `usage()` a pu être retenu entre-temps.
    const s = state
    const tokens = usage.context.tokens
    const note = (text: string) => $.ui.toast(`relay: ${text}`)
    // L'écriture demandée pendant usage() : ce tour est antérieur à la demande, il n'y répond pas.
    if (s.phase === 'writing' && !wasWriting) return result
    if (s.phase === 'writing' && e.reason !== 'answer') {
      // Échap, erreur ou refus : l'état n'a pas été écrit, on ne vide pas la conversation.
      state = { phase: 'armed', base: s.base }
      note(`state.md not written (${e.reason}), back to armed`)
      for (const h of s.held ?? []) $.clock.after(0, () => void resend($, h))
    } else if (s.phase === 'writing' && (s.immediate || s.held?.some(h => HUMAN.has(h.kind)))) {
      // Relais sans attente : demandé, limite dure, ou la personne a déjà écrit pendant l'écriture (son message attend).
      state = { ...s, phase: 'clearing' }
      clear($, () => state, (v) => (state = v))
    } else if (s.phase === 'writing') {
      // Le /clear attend le prochain message : la réponse affichée n'est pas encore lue.
      state = { phase: 'ready', base: s.base, startedAt: usage.startedAt }
      note('state.md written, relay at your next typed message')
      // Les messages d'autres origines retenus passent sans déclencher le relais, comme tout message non humain en ready.
      for (const h of s.held ?? []) $.clock.after(0, () => void resend($, h))
    } else if (tokens === undefined) {
      // Sans taille, ni base ni seuil : le tour est sauté, mais jamais pendant l'écriture (branches ci-dessus).
      if (s.phase !== 'clearing' && s.phase !== 'ready') note('context size unknown, turn skipped')
    } else if (s.phase === 'resumed' || s.base === undefined) {
      state = { phase: 'armed', base: tokens }
      note(s.phase === 'resumed' ? `resumed, new base ${tokens}, relay from ${from(tokens)}` : `base ${tokens}, relay from ${from(tokens)}`)
      for (const h of s.held ?? []) $.clock.after(0, () => void resend($, h))
    } else if ((s.phase === 'armed' || s.phase === 'ready') && tokens >= hard(s.base)) {
      // Limite dure : la compaction automatique approche, le relais part sans attendre la personne.
      state = { ...s, phase: 'writing', immediate: true, hard: true }
      note(`hard limit: relay without waiting for you at ${tokens} (limit ${hard(s.base)})`)
      const prompt = hardHandover(await $.session.id())
      $.clock.after(0, () => void $.prompt.submit({ text: prompt }))
    } else if (s.phase === 'armed' && tokens >= from(s.base)) {
      state = { ...s, phase: 'writing' }
      note(`writing state.md at ${tokens} (threshold ${from(s.base)})`)
      $.clock.after(0, () => void $.prompt.submit({ text: HANDOVER }))
    }
    return result
  })

  on('prompt.submit', async ($, e, next) => {
    if ((e.origin.kind === 'plugin' && e.origin.name === $.plugin.name) || e.origin.kind === 'sdk' || e.command) return next(e)
    const hold = { text: e.text, kind: e.origin.kind }
    const holdAndDrop = () => {
      state = { ...state, held: [...(state.held ?? []), hold] }
      return { drop: 'Relay in progress: your message will be sent again right after the resume.' }
    }
    if (state.phase === 'writing' || state.phase === 'clearing') return holdAndDrop()
    // En ready, seul un message de la personne lance le relais ; les autres passent sans rien changer.
    if (state.phase !== 'ready' || !HUMAN.has(e.origin.kind)) return next(e)
    const usage = await $.session.usage()
    // L'état a pu changer pendant l'attente : un autre message a pu lancer le relais.
    if (state.phase === 'writing' || state.phase === 'clearing') return holdAndDrop()
    if (state.phase !== 'ready') return next(e)
    const tokens = usage.context.tokens
    // /clear repart d'un startedAt neuf ; /compact le garde mais fait tomber la taille du contexte.
    const reset =
      usage.startedAt !== state.startedAt ||
      (tokens !== undefined && state.base !== undefined && tokens < from(state.base))
    if (reset) {
      state = { phase: 'armed' }
      $.ui.toast(`relay cancelled: conversation was reset${tokens === undefined ? '' : ` (context ${tokens})`}`)
      return next(e)
    }
    // Pièces jointes et mentions @ ne sont pas développées pour un prompt de mod : renvoyés, ils seraient perdus.
    if (e.attachments?.length || /(^|\W)@\S/.test(e.text)) {
      $.ui.toast('relay: message with attachments or @ mentions sent as is, relay at the next one')
      return next(e)
    }
    state = { ...state, phase: 'clearing', held: [hold] }
    clear($, () => state, (v) => (state = v))
    return { drop: 'Relay: your message will be sent again after the context reset.' }
  })
}
