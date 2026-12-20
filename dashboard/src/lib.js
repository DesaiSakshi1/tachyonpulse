export async function api(path, options) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch {
    throw new Error("Can't reach the TachyonPulse server. Check that “python -m tachyonpulse serve” is still running, then try again.")
  }
  const body = await response.json().catch(() => null)
  if (response.ok) return body
  const detail = body?.detail
  throw new Error(
    typeof detail === 'string' ? detail : detail?.[0]?.msg ?? `The server answered with error ${response.status}. Its terminal window shows the reason.`,
  )
}

// 100 ms is the limit asyncio's own debug mode uses for a "slow" callback.
export function severity(ms) {
  if (ms >= 100) return 'high'
  return ms >= 40 ? 'medium' : 'low'
}

export const SEVERITY = { high: 'High', medium: 'Medium', low: 'Low' }

export const baseName = (path) => path.split(/[\\/]/).pop()

export const plural = (count, word) => `${count.toLocaleString()} ${word}${count === 1 ? '' : 's'}`

// 49.04 -> "49 ms", 4012 -> "4.01 s"
export const formatMs = (ms) => (ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${Math.round(ms * 10) / 10} ms`)

// A change in share of the time, in percentage points: +40.0 means 40 points more than before.
export const formatChange = (pct) => `${pct > 0 ? '+' : ''}${pct.toFixed(1)} pts`

// Under 1 point is treated as noise between two recordings.
export function changeTone(pct) {
  if (pct >= 1) return 'worse'
  return pct <= -1 ? 'better' : 'other'
}

export const blockerKey = (b) => `${b.coroutine} ${b.file}:${b.line}`

// 9 blocks on the same line are one problem, so show one row with a count. Worst first.
export function groupBlockers(blockers) {
  const groups = new Map()
  for (const b of blockers) {
    const key = blockerKey(b)
    const group = groups.get(key) ?? { ...b, key, count: 0, longest: 0, total: 0 }
    group.count += 1
    group.longest = Math.max(group.longest, b.duration_ms)
    group.total += b.duration_ms
    groups.set(key, group)
  }
  return [...groups.values()].sort((a, b) => b.longest - a.longest)
}

// What is wrong with a field, in words the user can act on. Empty string = nothing wrong.
export function fieldProblem(name, value) {
  const number = Number(value)
  if (name === 'pid') {
    if (value === '') return 'Enter the process ID of the app to record.'
    if (!Number.isInteger(number) || number < 1) return 'A process ID is a whole number above 0.'
  }
  if (name === 'duration' && (value === '' || !Number.isInteger(number) || number < 1 || number > 60)) {
    return 'Record for 1 to 60 seconds.'
  }
  return ''
}

// The live stream lives on the same server as the page, over ws:// (or wss:// when the page is https).
export function liveUrl(page, pid, mode) {
  const scheme = page.protocol === 'https:' ? 'wss' : 'ws'
  return `${scheme}://${page.host}/api/live?pid=${pid}&mode=${mode}`
}
