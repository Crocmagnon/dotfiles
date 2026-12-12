import { expect, mock, test } from 'claude-code/testing'

const RESUME_HARD =
  `let's resume. Start by repeating to the user the section "Pour Gabriel, non lu" of state.md, including the claude --resume line.`
const HANDOVER =
  'The conversation is getting long. Update state.md, keeping it short: ' +
  'what is settled, what was tried and failed, and the exact next step. ' +
  'Also keep whatever is needed to understand the user\'s reply to your last answer ' +
  '(for instance the options or the list you proposed). ' +
  'Then answer "state.md updated" and nothing else.'

type Sent = { text: string; asUser: boolean }

// Monte le monde sous le mod : horloge et store en mémoire, contexte réglable, journal des envois.
function harness(on: any, store: Record<string, unknown> = {}) {
  const clock = mock.clock(on)
  mock.store(on, store)
  const ctx: { tokens: number; failClear: boolean; startedAt: number; usageGate?: Promise<void>; turnGate?: Promise<void>; clearGate?: Promise<void> } = {
    tokens: 0,
    failClear: false,
    startedAt: 0,
  }
  const sent: Sent[] = []
  const ran: string[] = []
  const toasts: string[] = []
  const registered: string[] = []
  on('session.usage', async () => {
    await ctx.usageGate
    return { value: { startedAt: ctx.startedAt, context: { tokens: ctx.tokens, window: 1_000_000 }, rateLimits: [] } }
  })
  on('turn.complete', async () => {
    await ctx.turnGate
    return { text: '' }
  })
  on('session.id', () => ({ value: 'sess-1' }))
  on('command.register', (_: any, e: any) => {
    registered.push(e.name)
    return { value: { command: e.name } }
  })
  on('command.run', async (_: any, e: any) => {
    ran.push(e.command)
    await ctx.clearGate
    if (ctx.failClear) throw new Error('boom')
    return {}
  })
  on('ui.toast', (_: any, e: any) => {
    toasts.push(e.text)
    return { value: undefined }
  })
  on('prompt.submit', (_: any, e: any) => {
    sent.push({ text: e.text, asUser: e.origin?.kind === 'plugin' && e.origin.asUser === true })
    return { text: e.text }
  })
  // Un tour normal porte reason: 'answer', comme un vrai événement.
  const turn = async ($: any, tokens: number, extra: Record<string, unknown> = {}) => {
    ctx.tokens = tokens
    await $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't', reason: 'answer', ...extra })
    await clock.advance(1)
  }
  const typed = async ($: any, text: string, extra: Record<string, unknown> = {}) =>
    $.prompt.submit({ text, origin: { kind: 'composer' }, ...extra })
  // Mène la session à l'état `ready` : état écrit, réponse affichée, /clear en attente du prochain message.
  const ready = async ($: any) => {
    await turn($, 30_000)
    await turn($, 200_000)
    await turn($, 205_000)
  }
  const count = (text: string) => sent.filter(s => s.text === text).length
  return { registered, ctx, sent, ran, toasts, turn, typed, ready, count, clock }
}

test('sous le seuil : rien', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 199_000)
  expect(h.count(HANDOVER)).toBe(0)
})

test('au seuil : demande l’écriture', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  expect(h.count(HANDOVER)).toBe(1)
})

test('écriture faite : pas de /clear tant que la personne n’écrit pas', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  expect(h.ran).toEqual([])
  expect(h.toasts.at(-1)).toBe('relay: state.md written, relay at your next typed message')
  await h.turn($, 206_000)
  expect(h.ran).toEqual([])
  expect(h.toasts.filter(t => t.includes('state.md written')).length).toBe(1)
})

test('message suivant : retenu, /clear, let’s resume, renvoi', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await h.typed($, 'merci, et ensuite ?')
  expect(r.drop).toContain('sent again')
  await h.clock.advance(1)
  expect(h.ran).toEqual(['clear'])
  expect(h.sent.at(-1)).toEqual({ text: "let's resume", asUser: true })
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'merci, et ensuite ?')).toEqual([{ text: 'merci, et ensuite ?', asUser: true }])
  expect(h.sent.at(-1)).toEqual({ text: 'merci, et ensuite ?', asUser: true })
})

test('/clear tapé à la main pendant ready : retour en armé sans relais', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  h.ctx.startedAt = 1
  h.ctx.tokens = undefined as any
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
  expect(h.toasts.at(-1)).toBe('relay cancelled: conversation was reset')
  await h.clock.advance(1)
  expect(h.ran).toEqual([])
  await h.turn($, 30_000)
  expect(h.toasts.at(-1)).toBe('relay: base 30000, relay from 200000')
  const r2: any = await h.typed($, 'suite')
  expect(r2.drop).toBeUndefined()
})

test('/clear tapé à la main, contexte resté haut : annulé quand même', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  h.ctx.startedAt = 1
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
  expect(h.toasts.at(-1)).toBe('relay cancelled: conversation was reset (context 205000)')
})

test('/compact tapé à la main : contexte sous le seuil, annulé', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  h.ctx.tokens = 20_000
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
  expect(h.ran).toEqual([])
})

test('deux messages simultanés depuis ready : un seul /clear, les deux renvoyés dans l’ordre', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const [r1, r2]: any[] = await Promise.all([h.typed($, 'un'), h.typed($, 'deux')])
  expect(r1.drop).toBeDefined()
  expect(r2.drop).toBeDefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual(['clear'])
  expect(h.count("let's resume")).toBe(1)
  await h.turn($, 40_000)
  const back = h.sent.filter(s => s.text === 'un' || s.text === 'deux').map(s => s.text)
  expect(back).toEqual(['un', 'deux'])
})

test('message tapé pendant le /clear : renvoyé après la reprise', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  await h.typed($, 'un')
  const r: any = await h.typed($, 'deux')
  expect(r.drop).toBeDefined()
  await h.clock.advance(1)
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'un' || s.text === 'deux').map(s => s.text)).toEqual(['un', 'deux'])
})

test('mention entre parenthèses ou après deux-points : passe telle quelle', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await h.typed($, 'voir (@notes.md)')
  expect(r.drop).toBeUndefined()
  const r2: any = await h.typed($, 'voir:@x')
  expect(r2.drop).toBeUndefined()
})

test('pièce jointe : passe telle quelle, le relais part au message suivant', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await h.typed($, 'regarde', { attachments: [{ type: 'image' }] })
  expect(r.drop).toBeUndefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual([])
  const r2: any = await h.typed($, 'et sinon')
  expect(r2.drop).toBeDefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual(['clear'])
})

test('mention @ : passe telle quelle, le relais part au message suivant', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await h.typed($, 'lis @notes.md')
  expect(r.drop).toBeUndefined()
  expect(h.ran).toEqual([])
  const r2: any = await h.typed($, 'merci')
  expect(r2.drop).toBeDefined()
})

test('une adresse e-mail n’est pas une mention', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await h.typed($, 'écris à a@b.fr')
  expect(r.drop).toBeDefined()
})

test('prompt du mod lui-même : passe sans relais', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await $.prompt.submit({ text: 'moi', origin: { kind: 'plugin', name: 'relais' } })
  expect(r.drop).toBeUndefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual([])
})

test('prompt d’un autre mod ou notification de tâche en ready : passent, le mod reste ready', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await $.prompt.submit({ text: 'autre', origin: { kind: 'plugin', name: 'autre-mod' } })
  expect(r.drop).toBeUndefined()
  const r2: any = await $.prompt.submit({ text: 'fini', origin: { kind: 'task-notification' } })
  expect(r2.drop).toBeUndefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual([])
  const r3: any = await h.typed($, 'moi')
  expect(r3.drop).toBeDefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual(['clear'])
})

test('seul un message non humain retenu pendant l’écriture : ready et renvoi, pas de /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await $.prompt.submit({ text: 'va voir la PR', origin: { kind: 'peer' } })
  await h.turn($, 205_000)
  expect(h.ran).toEqual([])
  expect(h.toasts.at(-1)).toBe('relay: state.md written, relay at your next typed message')
  const back = h.sent.filter(s => s.text.includes('va voir la PR'))
  expect(back.length).toBe(1)
  expect(back[0].asUser).toBe(false)
  const r: any = await h.typed($, 'moi')
  expect(r.drop).toBeDefined()
})

test('prompt du SDK : passe sans relais', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  const r: any = await $.prompt.submit({ text: 'sdk', origin: { kind: 'sdk' } })
  expect(r.drop).toBeUndefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual([])
})

test('base au-dessus du seuil : pas de boucle', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.turn($, 205_000)
  await h.typed($, 'suite')
  await h.clock.advance(1)
  await h.turn($, 210_000)
  await h.turn($, 240_000)
  expect(h.count(HANDOVER)).toBe(1)
  await h.turn($, 250_000)
  expect(h.count(HANDOVER)).toBe(2)
})

test('message tapé pendant l’écriture : gardé puis renvoyé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeDefined()
  await h.turn($, 205_000)
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'salut')).toEqual([{ text: 'salut', asUser: true }])
})

test('Échap pendant l’écriture : pas de /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.typed($, 'salut')
  await h.turn($, 200_000, { reason: 'aborted', isAborted: true })
  expect(h.ran).toEqual([])
  expect(h.sent.filter(s => s.text === 'salut')).toEqual([{ text: 'salut', asUser: true }])
  await h.turn($, 200_000)
  expect(h.count(HANDOVER)).toBe(2)
})

test('Échap puis relais complet : message renvoyé une seule fois', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.typed($, 'salut')
  await h.turn($, 200_000, { reason: 'aborted', isAborted: true })
  await h.turn($, 200_000)
  await h.turn($, 205_000)
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'salut').length).toBe(1)
})

test('erreur pendant l’écriture : pas de /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.typed($, 'salut')
  await h.turn($, 200_000, { reason: 'error' })
  expect(h.ran).toEqual([])
  expect(h.sent.filter(s => s.text === 'salut').length).toBe(1)
  await h.turn($, 200_000)
  expect(h.count(HANDOVER)).toBe(2)
})

test('refus pendant l’écriture : pas de /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.typed($, 'salut')
  await h.turn($, 200_000, { reason: 'refusal', refusal: { category: null, explanation: null } })
  expect(h.ran).toEqual([])
  expect(h.sent.filter(s => s.text === 'salut').length).toBe(1)
  await h.turn($, 200_000)
  expect(h.count(HANDOVER)).toBe(2)
})

test('/clear qui échoue : retour en armé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.typed($, 'salut')
  h.ctx.failClear = true
  await h.turn($, 205_000)
  await h.clock.advance(1)
  expect(h.sent.filter(s => s.text === "let's resume")).toEqual([])
  expect(h.sent.filter(s => s.text === 'salut')).toEqual([{ text: 'salut', asUser: true }])
  expect(h.toasts.some(t => t.startsWith('relay: /clear failed: '))).toBe(true)
  const r: any = await h.typed($, 'encore')
  expect(r.drop).toBeUndefined()
})

test('/clear qui échoue depuis ready : message renvoyé, retour en armé', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  h.ctx.failClear = true
  const r: any = await h.typed($, 'suite')
  expect(r.drop).toBeDefined()
  await h.clock.advance(1)
  expect(h.sent.filter(s => s.text === "let's resume")).toEqual([])
  expect(h.sent.filter(s => s.text === 'suite')).toEqual([{ text: 'suite', asUser: true }])
  expect(h.toasts.some(t => t.startsWith('relay: /clear failed: '))).toBe(true)
  const r2: any = await h.typed($, 'encore')
  expect(r2.drop).toBeUndefined()
})

// Laisse les hooks en attente atteindre leur `await` bloqué.
const settle = async (h: any) => {
  await h.clock.advance(1)
  await h.clock.advance(1)
}

test('message tapé pendant usage() au tour de l’écriture : /clear immédiat et renvoi', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  let release!: () => void
  h.ctx.usageGate = new Promise<void>(r => (release = r))
  h.ctx.tokens = 205_000
  const done = $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't', reason: 'answer' })
  await settle(h)
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeDefined()
  release()
  await done
  await settle(h)
  expect(h.ran).toEqual(['clear'])
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'salut')).toEqual([{ text: 'salut', asUser: true }])
})

test('message tapé pendant le /clear en cours : renvoyé après la reprise', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  let release!: () => void
  h.ctx.clearGate = new Promise<void>(r => (release = r))
  await h.typed($, 'un')
  await settle(h)
  expect(h.ran).toEqual(['clear'])
  const r: any = await h.typed($, 'deux')
  expect(r.drop).toBeDefined()
  release()
  await settle(h)
  expect(h.count("let's resume")).toBe(1)
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'un' || s.text === 'deux').map(s => s.text)).toEqual(['un', 'deux'])
})

test('message tapé pendant un /clear qui échoue : renvoyé après l’échec', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  let release!: () => void
  h.ctx.clearGate = new Promise<void>(r => (release = r))
  h.ctx.failClear = true
  await h.typed($, 'un')
  await settle(h)
  const r: any = await h.typed($, 'deux')
  expect(r.drop).toBeDefined()
  release()
  await settle(h)
  expect(h.sent.filter(s => s.text === "let's resume")).toEqual([])
  expect(h.sent.filter(s => s.text === 'un' || s.text === 'deux').map(s => s.text)).toEqual(['un', 'deux'])
})

test('seuil réglé à 100 000 : lu dans l’option', { options: { seuil: 100_000 } }, async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 99_000)
  expect(h.count(HANDOVER)).toBe(0)
  await h.turn($, 100_000)
  expect(h.count(HANDOVER)).toBe(1)
})

test('seuil sous base + marge : la marge l’emporte', { options: { seuil: 50_000 } }, async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 69_000)
  expect(h.count(HANDOVER)).toBe(0)
  await h.turn($, 70_000)
  expect(h.count(HANDOVER)).toBe(1)
})

// Une autre session du même dossier (ou une session tuée pendant l'écriture) laisse l'ancien état
// `writing` dans le store partagé, sous la clé de l'article : la session neuve ne doit pas en hériter.
const AUTRE_SESSION = { 'relay:/projet': { phase: 'writing', base: 30_000, held: ['autre'] } }

test('session neuve : n’hérite pas d’un état writing resté dans le store', async ($, on) => {
  const h = harness(on, AUTRE_SESSION)
  on('session.root', () => ({ value: '/projet' }))
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
  await h.turn($, 30_000)
  expect(h.sent.filter(s => s.text === 'autre')).toEqual([])
})

test('deux sessions dans le même dossier : ne se mélangent pas', async ($, on) => {
  const h = harness(on, AUTRE_SESSION)
  on('session.root', () => ({ value: '/projet' }))
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  expect(h.count(HANDOVER)).toBe(1)
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeDefined()
  await h.turn($, 205_000)
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'salut').length).toBe(1)
  expect(h.sent.filter(s => s.text === 'autre')).toEqual([])
})

test('tour de sous-agent ignoré', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 500_000, { agentId: 'x' })
  expect(h.count(HANDOVER)).toBe(0)
})

test('toasts : base, écriture demandée, reprise', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.turn($, 205_000)
  await h.typed($, 'suite')
  await h.clock.advance(1)
  await h.turn($, 40_000)
  expect(h.toasts).toEqual([
    'relay: base 30000, relay from 200000',
    'relay: writing state.md at 200000 (threshold 200000)',
    'relay: state.md written, relay at your next typed message',
    'relay: resumed, new base 40000, relay from 200000',
  ])
})

test('Échap pendant l’écriture : toast de retour en armé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.turn($, 200_000, { reason: 'aborted', isAborted: true })
  expect(h.toasts.at(-1)).toBe('relay: state.md not written (aborted), back to armed')
})

test('taille du contexte inconnue : toast, tour ignoré, base inchangée', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, undefined as any)
  expect(h.toasts.at(-1)).toBe('relay: context size unknown, turn skipped')
  expect(h.count(HANDOVER)).toBe(0)
  await h.turn($, 200_000)
  expect(h.count(HANDOVER)).toBe(1)
})

test('taille inconnue au tour de l’écriture : passe en ready quand même', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.turn($, undefined as any)
  expect(h.toasts.at(-1)).toBe('relay: state.md written, relay at your next typed message')
  h.ctx.tokens = 205_000
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeDefined()
  await h.clock.advance(1)
  expect(h.ran).toEqual(['clear'])
})

test('message tapé pendant l’écriture : le /clear part sans attendre le suivant', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.typed($, 'salut')
  await h.turn($, 205_000)
  expect(h.ran).toEqual(['clear'])
})

test('message d’un pair pendant l’écriture : renvoyé sous le nom du mod, jamais comme tapé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  const r: any = await $.prompt.submit({ text: 'va voir la PR', origin: { kind: 'peer' } })
  expect(r.drop).toBeDefined()
  await h.turn($, 205_000)
  await h.turn($, 40_000)
  const back = h.sent.filter(s => s.text.includes('va voir la PR'))
  expect(back.length).toBe(1)
  expect(back[0].asUser).toBe(false)
  expect(back[0].text).toContain('peer')
})

test('message du pont (téléphone) pendant l’écriture : renvoyé comme tapé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await $.prompt.submit({ text: 'depuis le téléphone', origin: { kind: 'bridge' } })
  await h.turn($, 205_000)
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'depuis le téléphone')).toEqual([{ text: 'depuis le téléphone', asUser: true }])
})

const relais = ($: any) =>
  $.command.run({ command: 'relais', args: '', origin: { kind: 'composer' }, presentation: { isFullscreen: false, columns: 80 } })
const isHard = (s: Sent) => s.text.includes('Pour Gabriel, non lu')

test('limite dure depuis ready : variante dure, /clear sans message de la personne', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  await h.turn($, 240_000)
  expect(h.sent.filter(isHard).length).toBe(1)
  const hard = h.sent.find(isHard)!
  expect(hard.text).toContain('sess-1')
  expect(h.toasts.at(-1)).toBe('relay: hard limit: relay without waiting for you at 240000 (limit 240000)')
  expect(h.ran).toEqual([])
  await h.turn($, 241_000)
  expect(h.ran).toEqual(['clear'])
  expect(h.sent.at(-1)?.asUser).toBe(true)
  expect(h.sent.at(-1)?.text).toBe(RESUME_HARD)
})

test('limite dure franchie d’un coup depuis armé : variante dure puis /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 245_000)
  expect(h.count(HANDOVER)).toBe(0)
  expect(h.sent.filter(isHard).length).toBe(1)
  await h.turn($, 246_000)
  expect(h.ran).toEqual(['clear'])
})

test('limite dure : un message tenu pendant l’écriture est renvoyé après la reprise', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  await h.turn($, 240_000)
  const r: any = await h.typed($, 'attends')
  expect(r.drop).toBeDefined()
  await h.turn($, 241_000)
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'attends')).toEqual([{ text: 'attends', asUser: true }])
})

test('tours non humains sous la limite dure : reste en ready', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  await h.turn($, 220_000)
  await h.turn($, 239_000)
  expect(h.sent.filter(isHard).length).toBe(0)
  expect(h.ran).toEqual([])
})

test('seuil seul atteint : pas de limite dure', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  expect(h.count(HANDOVER)).toBe(1)
  expect(h.sent.filter(isHard).length).toBe(0)
})

test('limite sous le seuil : relevée à seuil + marge', { options: { limite: 100_000 } }, async ($, on) => {
  const h = harness(on)
  await h.ready($)
  await h.turn($, 239_000)
  expect(h.sent.filter(isHard).length).toBe(0)
  await h.turn($, 240_000)
  expect(h.sent.filter(isHard).length).toBe(1)
})

test('/relais sous le seuil : écriture, puis /clear sans attendre', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  const r: any = await relais($)
  expect(r.text).toContain('Relay started')
  await h.clock.advance(1)
  expect(h.count(HANDOVER)).toBe(1)
  expect(h.ran).toEqual([])
  await h.turn($, 60_000)
  expect(h.ran).toEqual(['clear'])
  expect(h.sent.at(-1)).toEqual({ text: "let's resume", asUser: true })
})

test('/relais pendant un relais en cours : rien', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  const r: any = await relais($)
  expect(r.text).toContain('already in progress')
  await h.clock.advance(1)
  expect(h.count(HANDOVER)).toBe(1)
  expect(h.toasts.at(-1)).toBe('relay: already in progress')
})

test('Échap pendant l’écriture de /relais : retour en armé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await relais($)
  await h.clock.advance(1)
  await h.turn($, 60_000, { reason: 'aborted', isAborted: true })
  expect(h.toasts.at(-1)).toBe('relay: state.md not written (aborted), back to armed')
  expect(h.ran).toEqual([])
  await h.turn($, 70_000)
  expect(h.ran).toEqual([])
})

test('/relais et relais normal : reprise simple', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await relais($)
  await h.clock.advance(1)
  await h.turn($, 60_000)
  expect(h.sent.at(-1)).toEqual({ text: "let's resume", asUser: true })
})

test('relais normal : reprise simple', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  await h.typed($, 'suite')
  await h.clock.advance(1)
  expect(h.sent.filter(s => s.text.startsWith("let's resume")).map(s => s.text)).toEqual(["let's resume"])
})

test('limite dure après un /clear manuel en ready : part quand même', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  h.ctx.startedAt = 1
  await h.turn($, 241_000)
  expect(h.sent.filter(isHard).length).toBe(1)
})

test('/relais enregistré au démarrage de la session', async ($, on) => {
  const h = harness(on)
  on('session.start', () => ({ cwd: '/tmp' }))
  await $.session.start({ cwd: '/tmp' } as any)
  expect(h.registered).toEqual(['relais'])
})

test('/relais pendant le /clear : rien', async ($, on) => {
  const h = harness(on)
  await h.ready($)
  await h.typed($, 'go')
  const r: any = await relais($)
  await h.clock.advance(1)
  expect(r.text).toContain('already in progress')
  expect(h.count(HANDOVER)).toBe(1)
})

test('/relais pendant usage() d’un tour : ce tour ne vide pas avant l’écriture', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  let release!: () => void
  h.ctx.usageGate = new Promise<void>(r => (release = r))
  const pending = h.turn($, 60_000)
  await relais($)
  await h.clock.advance(1)
  release()
  h.ctx.usageGate = undefined
  await pending
  expect(h.ran).toEqual([])
  expect(h.count(HANDOVER)).toBe(1)
  await h.turn($, 61_000)
  expect(h.ran).toEqual(['clear'])
})

test('/relais pendant la fin d’un tour : ce tour ne vide pas avant l’écriture', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  let release!: () => void
  h.ctx.turnGate = new Promise<void>(r => (release = r))
  const pending = h.turn($, 60_000)
  await relais($)
  await h.clock.advance(1)
  release()
  await pending
  expect(h.ran).toEqual([])
  expect(h.count(HANDOVER)).toBe(1)
})
