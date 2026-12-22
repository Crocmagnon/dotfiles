import type { Register } from 'claude-code'

export const register: Register = on => {
  // Le mode focus masque les appels d'outils, mais pas les lignes de `$.ui.log`.
  on('tool.call', { tool: 'Skill' }, async ($, e, next) => {
    const ran = await next(e)
    const failed = ran.deny !== undefined || ran.isError === true
    $.ui.log(`skill ${e.skill}${e.agentId ? ' (subagent)' : ''}${failed ? ': failed' : ''}`)
    return ran
  })
}
