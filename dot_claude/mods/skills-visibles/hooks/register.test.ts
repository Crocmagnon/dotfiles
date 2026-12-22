import { expect, test } from 'claude-code/testing'

const run = async ($: any, on: any, input: object, answer: object) => {
  const lines: string[] = []
  on('ui.log', (_: any, e: any) => {
    lines.push(e.text)
    return { value: undefined }
  })
  on('tool.call', () => answer)
  await $.tool.call({ tool: 'Skill', ...input })
  return lines
}

test('a skill call logs its name', async ($, on) => {
  expect(await run($, on, { skill: 'retro' }, { result: {} })).toEqual(['skill retro'])
})

test('a refused skill call says so', async ($, on) => {
  expect(await run($, on, { skill: 'retro' }, { deny: 'no' })).toEqual(['skill retro: failed'])
})
