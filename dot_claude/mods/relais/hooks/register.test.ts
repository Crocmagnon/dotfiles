import { expect, mock, test } from 'claude-code/testing'

const RESUME = "let's resume (previous conversation: sess-1)"
const HANDOVER_START = 'The relay is about to clear this conversation.'
const isHandover = (text: string) => text.startsWith(HANDOVER_START)

type Sent = { text: string; asUser: boolean }

// Monte le monde sous le mod : horloge et store en mémoire, contexte réglable, journal des envois.
function harness(on: any) {
  const clock = mock.clock(on)
  mock.store(on, {})
  const ctx: {
    tokens: number
    failClear: boolean
    failId: boolean
    failResume: boolean
    failHandover: boolean
    dropHandover: boolean
    clearGate?: Promise<void>
    // Dossier de lancement, où /clear ramène ; racine de la session ; dossier courant (suit un `cd` du shell).
    launch: string
    root: string
    cwd: string
    failCd: boolean
  } = {
    launch: '/repo',
    root: '/repo',
    cwd: '/repo',
    failCd: false,
    tokens: 0,
    failHandover: false,
    dropHandover: false,
    failClear: false,
    failId: false,
    failResume: false,
  }
  const sent: Sent[] = []
  const ran: string[] = []
  const toasts: string[] = []
  const registered: string[] = []
  // Journal commun des envois et des /clear, pour vérifier leur ordre.
  const order: string[] = []
  let cleared = false
  on('session.usage', async () => ({
    value: { startedAt: 0, context: { tokens: ctx.tokens, window: 1_000_000 }, rateLimits: [] },
  }))
  on('turn.complete', async () => ({ text: '' }))
  on('turn.start', (_: any, e: any) => ({ turnId: e.turnId }))
  on('session.id', () => {
    if (ctx.failId) throw new Error('boom')
    return { value: cleared ? 'sess-2' : 'sess-1' }
  })
  on('command.register', (_: any, e: any) => {
    registered.push(e.name)
    return { value: { command: e.name } }
  })
  on('session.cwd', () => ({ value: ctx.cwd }))
  on('session.root', () => ({ value: ctx.root }))
  on('command.run', async (_: any, e: any) => {
    ran.push(e.args ? `${e.command} ${e.args}` : e.command)
    order.push(`run:${e.command}`)
    if (e.command === 'cd') {
      if (ctx.failCd) throw new Error('boom')
      ctx.root = ctx.cwd = e.args
      return {}
    }
    await ctx.clearGate
    if (ctx.failClear) throw new Error('boom')
    if (e.command === 'clear') {
      cleared = true
      ctx.root = ctx.cwd = ctx.launch
    }
    return {}
  })
  on('ui.toast', (_: any, e: any) => {
    toasts.push(e.text)
    return { value: undefined }
  })
  on('prompt.submit', (_: any, e: any) => {
    if (ctx.failResume && e.text.startsWith("let's resume")) throw new Error('boom')
    if (ctx.failHandover && isHandover(e.text)) throw new Error('boom')
    if (ctx.dropHandover && isHandover(e.text)) return { drop: 'blocked' }
    sent.push({ text: e.text, asUser: e.origin?.kind === 'plugin' && e.origin.asUser === true })
    order.push(`send:${e.text}`)
    return { text: e.text }
  })
  // Un tour normal porte reason: 'answer', comme un vrai événement.
  const turn = async ($: any, tokens: number, extra: Record<string, unknown> = {}) => {
    ctx.tokens = tokens
    await $.turn.complete({ answer: '', durationMs: 1, isAborted: false, turnId: 't', reason: 'answer', ...extra })
    await clock.advance(1)
  }
  // Le tour qui répond à la demande d'écriture, lancé par le texte que le mod a envoyé.
  let w = 0
  const writing = async ($: any, tokens: number, extra: Record<string, unknown> = {}) => {
    const turnId = `w${++w}`
    await $.turn.start({ text: sent.filter(x => isHandover(x.text)).at(-1)!.text, turnId })
    await turn($, tokens, { turnId, ...extra })
  }
  // Relais complet : le tour qui atteint le seuil, puis le tour où le modèle écrit state.md.
  const relay = async ($: any, tokens: number, extra: Record<string, unknown> = {}) => {
    await turn($, tokens)
    await writing($, tokens, extra)
  }
  const typed = async ($: any, text: string, extra: Record<string, unknown> = {}) =>
    $.prompt.submit({ text, origin: { kind: 'composer' }, ...extra })
  const count = (text: string) => sent.filter(s => s.text === text).length
  // Envois hors demande d'écriture de state.md.
  const others = () => sent.filter(x => !isHandover(x.text))
  return { registered, ctx, sent, others, ran, toasts, order, turn, writing, relay, typed, count, clock }
}

// Laisse les hooks en attente atteindre leur `await` bloqué.
const settle = async (h: any) => {
  await h.clock.advance(1)
  await h.clock.advance(1)
}

test('sous le seuil : rien', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 199_000)
  expect(h.ran).toEqual([])
})

test('au seuil : demande d’écrire state.md, sans /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  expect(h.ran).toEqual([])
  expect(h.sent.map(s => ({ ...s, text: isHandover(s.text) }))).toEqual([{ text: true, asUser: false }])
})

test('state.md écrit : /clear puis reprise, sans attendre', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  expect(h.ran).toEqual(['clear'])
  expect(h.sent.filter(s => s.text === RESUME)).toEqual([{ text: RESUME, asUser: true }])
  expect(h.order.findIndex(o => isHandover(o.slice(5)))).toBeLessThan(h.order.indexOf('run:clear'))
  expect(h.order.indexOf('run:clear')).toBeLessThan(h.order.indexOf(`send:${RESUME}`))
})

test('message tapé pendant l’écriture de state.md : retenu, renvoyé après la reprise', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  const r: any = await h.typed($, 'hello')
  expect(r.drop).toBeDefined()
  await h.writing($, 200_000)
  await h.turn($, 40_000)
  expect(h.others().map(s => s.text)).toEqual([RESUME, 'hello'])
})

for (const reason of ['aborted', 'error', 'refusal'] as const) {
  test(`écriture de state.md interrompue : pas de /clear, retour en armé (${reason})`, async ($, on) => {
    const h = harness(on)
    await h.turn($, 30_000)
    await h.turn($, 200_000)
    await h.typed($, 'salut')
    await h.writing($, 200_000, { reason, isAborted: reason === 'aborted' })
    expect(h.ran).toEqual([])
    expect(h.toasts.at(-1)).toBe(`relay: state.md not written (${reason}), back to armed`)
    expect(h.others()).toEqual([{ text: 'salut', asUser: true }])
    await h.relay($, 205_000)
    expect(h.ran).toEqual(['clear'])
  })
}

test('écriture de state.md sans taille de contexte : le relais part quand même', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.writing($, undefined as any)
  expect(h.ran).toEqual(['clear'])
})

test('tour déjà en file avant la demande d’écriture : ne lance pas le /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 200_000)
  await h.turn($, 205_000, { turnId: 'queued' })
  expect(h.ran).toEqual([])
  await h.writing($, 206_000)
  expect(h.ran).toEqual(['clear'])
})

test('demande d’écriture écartée par un hook : toast, retour en armé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  h.ctx.dropHandover = true
  await h.turn($, 200_000)
  expect(h.toasts.at(-1)).toBe('relay: state.md request failed, back to armed: blocked')
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
})

test('demande d’écriture refusée : toast, retour en armé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  h.ctx.failHandover = true
  await h.turn($, 200_000)
  expect(h.toasts.at(-1)?.startsWith('relay: state.md request failed, back to armed: ')).toBe(true)
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
  h.ctx.failHandover = false
  await h.relay($, 205_000)
  expect(h.ran).toEqual(['clear'])
})

test('reprise : id d’avant le /clear', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  const resume = h.sent.find(s => s.text.startsWith("let's resume"))!
  expect(resume.text).toContain('sess-1')
  expect(resume.text).not.toContain('sess-2')
})

test('message tapé pendant le /clear : renvoyé une fois après la reprise', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  let release!: () => void
  h.ctx.clearGate = new Promise<void>(r => (release = r))
  await h.relay($, 200_000)
  await settle(h)
  const r: any = await h.typed($, 'hello')
  expect(r.drop).toBeDefined()
  release()
  await settle(h)
  await h.turn($, 40_000)
  expect(h.others().map(s => s.text)).toEqual([RESUME, 'hello'])
  expect(h.others()[1].asUser).toBe(true)
})

test('message d’un pair pendant le /clear : renvoyé sous le nom du mod', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  let release!: () => void
  h.ctx.clearGate = new Promise<void>(r => (release = r))
  await h.relay($, 200_000)
  await settle(h)
  const r: any = await $.prompt.submit({ text: 'va voir la PR', origin: { kind: 'peer' } })
  expect(r.drop).toBeDefined()
  release()
  await settle(h)
  await h.turn($, 40_000)
  const back = h.sent.filter(s => s.text.includes('va voir la PR'))
  expect(back).toEqual([{ text: '(held during the relay, sent by peer) va voir la PR', asUser: false }])
})

test('prompt du mod, du SDK ou commande pendant le /clear : passent', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  let release!: () => void
  h.ctx.clearGate = new Promise<void>(r => (release = r))
  await h.relay($, 200_000)
  await settle(h)
  const mod: any = await $.prompt.submit({ text: 'moi', origin: { kind: 'plugin', name: 'relais' } })
  const sdk: any = await $.prompt.submit({ text: 'sdk', origin: { kind: 'sdk' } })
  const cmd: any = await $.prompt.submit({ text: '/help', origin: { kind: 'composer' }, command: 'help' })
  expect(mod.drop).toBeUndefined()
  expect(sdk.drop).toBeUndefined()
  expect(cmd.drop).toBeUndefined()
  release()
  await settle(h)
})

test('/clear qui échoue : retour en armé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  let release!: () => void
  h.ctx.clearGate = new Promise<void>(r => (release = r))
  h.ctx.failClear = true
  await h.relay($, 200_000)
  await settle(h)
  await h.typed($, 'salut')
  release()
  await settle(h)
  expect(h.toasts.some(t => t.startsWith('relay: /clear failed: '))).toBe(true)
  expect(h.sent.filter(s => s.text.startsWith("let's resume"))).toEqual([])
  expect(h.sent.filter(s => s.text === 'salut')).toEqual([{ text: 'salut', asUser: true }])
  h.ctx.failClear = false
  h.ctx.clearGate = undefined
  await h.relay($, 205_000)
  expect(h.ran).toEqual(['clear', 'clear'])
})

for (const reason of ['aborted', 'error', 'refusal'] as const) {
  test(`tour interrompu au-dessus du seuil : pas de /clear (${reason})`, async ($, on) => {
    const h = harness(on)
    await h.turn($, 30_000)
    await h.turn($, 250_000, { reason, isAborted: reason === 'aborted' })
    expect(h.ran).toEqual([])
  })
}

test('tour de sous-agent ignoré', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 500_000, { agentId: 'x' })
  expect(h.ran).toEqual([])
  await h.turn($, 199_000)
  expect(h.toasts).toEqual(['relay: base 30000, relay from 200000'])
})

test('base au-dessus du seuil : pas de boucle', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  await h.turn($, 230_000)
  expect(h.toasts.at(-1)).toBe('relay: resumed, new base 230000, relay from 270000')
  expect(h.ran).toEqual(['clear'])
  await h.turn($, 269_000)
  expect(h.ran).toEqual(['clear'])
  await h.relay($, 270_000)
  expect(h.ran).toEqual(['clear', 'clear'])
})

test('seuil réglé à 100 000 : lu dans l’option', { options: { seuil: 100_000 } }, async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 99_000)
  expect(h.ran).toEqual([])
  await h.relay($, 100_000)
  expect(h.ran).toEqual(['clear'])
})

test('seuil sous base + marge : la marge l’emporte', { options: { seuil: 50_000 } }, async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, 69_000)
  expect(h.ran).toEqual([])
  await h.relay($, 70_000)
  expect(h.ran).toEqual(['clear'])
})

test('message tapé après la reprise : passe une fois, sans relais', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
  await h.turn($, 40_000)
  expect(h.sent.filter(s => s.text === 'salut').length).toBe(1)
  expect(h.ran).toEqual(['clear'])
})

test('taille du contexte inconnue : toast, tour ignoré, base inchangée', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.turn($, undefined as any)
  expect(h.toasts.at(-1)).toBe('relay: context size unknown, turn skipped')
  expect(h.ran).toEqual([])
  await h.relay($, 200_000)
  expect(h.ran).toEqual(['clear'])
})

test('toasts : base, relais, reprise', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  await h.turn($, 40_000)
  expect(h.toasts).toEqual([
    'relay: base 30000, relay from 200000',
    'relay: writing state.md at 200000 (threshold 200000)',
    'relay: state.md written, clearing',
    'relay: resumed, new base 40000, relay from 200000',
  ])
})

test('pas de commande /relais', async ($, on) => {
  const h = harness(on)
  on('session.start', () => ({ cwd: '/tmp' }))
  await $.session.start({ cwd: '/tmp' } as any)
  expect(h.registered).toEqual([])
})

test('id de session indisponible : pas de /clear, retour en armé', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  h.ctx.failId = true
  await h.relay($, 200_000)
  expect(h.ran).toEqual([])
  expect(h.toasts.at(-1)?.startsWith('relay: session id unavailable, relay skipped: ')).toBe(true)
  const r: any = await h.typed($, 'salut')
  expect(r.drop).toBeUndefined()
})

test('reprise refusée après le /clear : toast dédié, messages renvoyés', async ($, on) => {
  const h = harness(on)
  await h.turn($, 30_000)
  h.ctx.failResume = true
  await h.relay($, 200_000)
  expect(h.ran).toEqual(['clear'])
  expect(h.toasts.some(t => t.startsWith('relay: resume prompt failed after /clear: '))).toBe(true)
  expect(h.toasts.some(t => t.startsWith('relay: /clear failed'))).toBe(false)
})

test('relais dans un worktree : /cd vers le worktree après le /clear, avant la reprise', async ($, on) => {
  const h = harness(on)
  h.ctx.root = h.ctx.cwd = '/wt'
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  expect(h.ran).toEqual(['clear', 'cd /wt'])
  expect(h.ctx.cwd).toBe('/wt')
  expect(h.order.indexOf('run:cd')).toBeLessThan(h.order.indexOf(`send:${RESUME}`))
})

test('/clear tapé dans un worktree : /cd vers le worktree', async ($, on) => {
  const h = harness(on)
  h.ctx.root = h.ctx.cwd = '/wt'
  await $.command.run({ command: 'clear', args: '' })
  await h.clock.advance(1)
  expect(h.ran).toEqual(['clear', 'cd /wt'])
})

test('/clear au dossier de lancement : pas de /cd', async ($, on) => {
  const h = harness(on)
  await $.command.run({ command: 'clear', args: '' })
  await h.clock.advance(1)
  expect(h.ran).toEqual(['clear'])
})

test('/cd refusé après le /clear : toast, la reprise part quand même', async ($, on) => {
  const h = harness(on)
  h.ctx.root = h.ctx.cwd = '/wt'
  h.ctx.failCd = true
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  expect(h.toasts.some(t => t.startsWith('relay: /cd /wt failed after /clear: '))).toBe(true)
  expect(h.sent.filter(s => s.text === RESUME)).toEqual([{ text: RESUME, asUser: true }])
})

test('cd du shell dans un sous-dossier, puis /clear : pas de /cd', async ($, on) => {
  const h = harness(on)
  h.ctx.cwd = '/repo/sub'
  await $.command.run({ command: 'clear', args: '' })
  await h.clock.advance(1)
  await h.turn($, 30_000)
  await h.relay($, 200_000)
  expect(h.ran).toEqual(['clear', 'clear'])
})
