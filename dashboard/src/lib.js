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

// Round values for the scale of a graph, from 0 to just above the largest value: 87 -> [0, 20, 40, 60, 80, 100]
export function scale(largest) {
  const size = 10 ** Math.floor(Math.log10(largest / 5))
  const step = size * [1, 2, 5, 10].find((n) => largest / (n * size) <= 5)
  return Array.from({ length: Math.ceil(largest / step) + 1 }, (_, n) => n * step)
}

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

// The streams live on the same server as the page, over ws:// (or wss:// when the page is https).
export function socketUrl(page, path, options) {
  const scheme = page.protocol === 'https:' ? 'wss' : 'ws'
  return `${scheme}://${page.host}/api/${path}?${new URLSearchParams(options)}`
}

// What to call a recording. Recordings made before names were saved only have a PID.
export const title = (recording) => recording.name || `PID ${recording.pid}`

// The name must match too, because the system gives the PID of a closed app to another program.
export const isRunning = (recording, processes) =>
  processes.some((p) => p.pid === recording.pid && (!recording.name || p.name === recording.name))

export const when = (recording, dateStyle = 'medium') =>
  new Date(recording.created_at).toLocaleString([], { dateStyle, timeStyle: 'short' })

// The address after # decides what is open, so Back, reload and bookmarks work.
export function parseRoute(hash) {
  const [view, ...rest] = hash.replace(/^#\/?/, '').split('/')
  const ids = rest.map(Number)
  const valid = (count) => ids.length >= count && ids.slice(0, count).every((id) => Number.isInteger(id) && id > 0)
  if (view === 'recording' && valid(1)) return { view, id: ids[0] }
  if (view === 'compare' && valid(2)) return { view, before: ids[0], after: ids[1] }
  if (view === 'live' && valid(1)) return { view, pid: ids[0], mode: ['async', 'light'].includes(rest[1]) ? rest[1] : 'threads' }
  if ((view === 'health' || view === 'snapshot') && valid(1)) return { view, id: ids[0] }
  return { view: 'home' }
}

// The flame graph's name for the function that holds a blocking line.
export const blockerName = (blocker) => `${baseName(blocker.file)}:${blocker.function}`

// "thread 5108, main thread" or the name asyncio gave a task.
export function stackTitle(stack) {
  const task = stack.frames[0]?.file === '<task>' && stack.frames[0].function
  if (task) return task
  return stack.state.includes('main thread') ? `Main thread ${stack.thread}` : `Worker thread ${stack.thread}`
}

// Whose code a function is, as the server's `kinds` name it.
export const KIND = { own: 'Your code', library: 'Library', python: 'Python' }
