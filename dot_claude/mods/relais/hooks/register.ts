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
  phase: 'armed' | 'writing' | 'clearing' | 'resumed'
  base?: number
  held?: Held[]
  // Le tour qui répond à la demande d'écriture : un tour déjà en file avant elle ne la conclut pas.
  writingTurn?: string
}
const HUMAN = new Set(['composer', 'bridge'])

// La règle « Relay » demande déjà d'écrire state.md à chaque fin de tour, mais le modèle l'oublie parfois :
// le mod le redemande une fois avant de vider la conversation.
const HANDOVER =
  'The relay is about to clear this conversation. If a topic is in progress, rewrite state.md now, ' +
  'following the "Relay" rule, so that nothing of this conversation is lost ' +
  '(including what your last answer told the user); otherwise write nothing. ' +
  'Then answer "state.md updated" and nothing else.'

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

// /clear ramène la conversation neuve au dossier de lancement : une session passée dans un worktree
// en sortirait et sa reprise lirait le state.md du clone. On y retourne par /cd, avant toute reprise.
// La racine, pas le dossier courant : un `cd` dans le shell ne doit pas devenir la racine après /clear.
const root = ($: any): Promise<string | undefined> => $.session.root().catch(() => undefined)

async function backTo($: any, before: string | undefined) {
  if (before === undefined) return
  try {
    if ((await $.session.cwd()) !== before) await $.command.run({ command: 'cd', args: before })
  } catch (err) {
    $.ui.toast(`relay: /cd ${before} failed after /clear: ${err instanceof Error ? err.message : String(err)}`)
  }
}

// Vide la conversation puis reprend ; l'état est relu à chaque étape pour ne pas perdre un message retenu entre-temps.
// Le module n'accepte `$` que dans des fonctions déclarées ici, d'où `get` et `set` pour l'état de la session.
function clear($: any, previousId: string, get: () => State, set: (v: State) => void) {
  $.clock.after(0, async () => {
    let step = '/clear failed'
    try {
      const before = await root($)
      await $.command.run({ command: 'clear' })
      await backTo($, before)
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

  on('turn.start', async ($, e, next) => {
    const result = await next(e)
    if (!e.agentId && state.phase === 'writing' && !state.writingTurn && e.text.includes(HANDOVER)) {
      state = { ...state, writingTurn: e.turnId }
    }
    return result
  })

  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    if (e.agentId) return result
    // Pendant l'écriture, seul le tour de la demande compte ; les autres passent sans rien changer.
    if (state.phase === 'writing' && e.turnId !== state.writingTurn) return result
    const usage = await $.session.usage()
    // Lu après l'attente : un message tapé pendant `usage()` a pu être retenu entre-temps.
    const s = state
    const tokens = usage.context.tokens
    const note = (text: string) => $.ui.toast(`relay: ${text}`)
    // Le tour d'écriture se conclut même sans taille de contexte : sinon les messages resteraient retenus.
    if (s.phase === 'writing' && e.turnId !== s.writingTurn) {
      // Un tour étranger a fini pendant `usage()` : rien à faire.
    } else if (s.phase === 'writing' && e.reason !== 'answer') {
      // Échap, erreur ou refus : state.md n'est peut-être pas écrit, on ne vide pas la conversation.
      note(`state.md not written (${e.reason}), back to armed`)
      rearm($, s.held, s.base, (v) => (state = v))
    } else if (s.phase === 'writing') {
      state = { ...s, phase: 'clearing', writingTurn: undefined }
      note('state.md written, clearing')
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
    } else if (tokens === undefined) {
      // Sans taille, ni base ni seuil : le tour est sauté.
      if (s.phase !== 'clearing') note('context size unknown, turn skipped')
    } else if (s.phase === 'resumed' || s.base === undefined) {
      rearm($, s.held, tokens, (v) => (state = v))
      note(s.phase === 'resumed' ? `resumed, new base ${tokens}, relay from ${from(tokens)}` : `base ${tokens}, relay from ${from(tokens)}`)
    } else if (s.phase === 'armed' && e.reason === 'answer' && tokens >= from(s.base)) {
      state = { ...s, phase: 'writing' }
      note(`writing state.md at ${tokens} (threshold ${from(s.base)})`)
      $.clock.after(0, async () => {
        let why: string | undefined
        try {
          // Écartée par un hook, la demande ne lance aucun tour : sans retour en armé, tout resterait retenu.
          why = (await $.prompt.submit({ text: HANDOVER })).drop
        } catch (err) {
          why = err instanceof Error ? err.message : String(err)
        }
        if (why === undefined) return
        note(`state.md request failed, back to armed: ${why}`)
        rearm($, state.held, state.base, (v) => (state = v))
      })
    }
    return result
  })

  // Un /clear tapé. Celui du relais, lancé d'une horloge, ne passe pas par ce hook : clear() fait de même.
  // Une commande ne peut pas en lancer une autre depuis ce hook, d'où le /cd au tour d'horloge suivant.
  on('command.run', async ($, e, next) => {
    if (e.command !== 'clear') return next(e)
    const before = await root($)
    const result = await next(e)
    $.clock.after(0, () => backTo($, before))
    return result
  })

  on('prompt.submit', async ($, e, next) => {
    if ((e.origin.kind === 'plugin' && e.origin.name === $.plugin.name) || e.origin.kind === 'sdk' || e.command) return next(e)
    if (state.phase !== 'writing' && state.phase !== 'clearing') return next(e)
    state = { ...state, held: [...(state.held ?? []), { text: e.text, kind: e.origin.kind }] }
    return { drop: 'Relay in progress: your message will be sent again once the relay is done.' }
  })
}
