// Questions about one flamegraph tree: {name, value, children}. No React and no DOM, so node can test it.

export const isThread = (name) => name.startsWith('tid:')
export const isFunction = (name) => name !== 'all' && !isThread(name) && !name.startsWith('<task>')

// Functions in which an event loop does nothing but wait for work.
const WAITING = /^(windows_events\.py:IocpProactor\.(_poll|select)|selectors\.py:\w+\.select)$/
export const isWaiting = (name) => WAITING.test(name)
const LOOP = /^base_events\.py:BaseEventLoop\.run_forever$/

export const selfValue = (node) => node.value - node.children.reduce((sum, child) => sum + child.value, 0)

// Map of every function: {name, self, total, callers: Map, callees: Map}, in samples.
export function functionStats(tree) {
  const stats = new Map()
  const get = (name) => {
    if (!stats.has(name)) stats.set(name, { name, self: 0, total: 0, callers: new Map(), callees: new Map() })
    return stats.get(name)
  }
  const add = (map, name, value) => map.set(name, (map.get(name) ?? 0) + value)
  const pending = [{ node: tree, above: [] }] // a loop, not recursion: profiled stacks can be very deep
  while (pending.length) {
    const { node, above } = pending.pop()
    const known = isFunction(node.name)
    if (known) {
      const row = get(node.name)
      row.self += selfValue(node)
      if (!above.includes(node.name)) row.total += node.value // a recursive function counts once
      const caller = above.at(-1)
      if (caller) {
        add(row.callers, caller, node.value)
        add(get(caller).callees, node.name, node.value)
      }
    }
    const next = known ? [...above, node.name] : above
    for (const child of node.children) pending.push({ node: child, above: next })
  }
  return stats
}

// The same tree with library and Python frames left out. Their time goes to your function that called them.
export function onlyOwn(tree, kinds) {
  function copy(node) {
    const children = new Map()
    for (const child of node.children.flatMap(visible)) {
      const same = children.get(child.name)
      children.set(child.name, same ? merge(same, child) : child)
    }
    return { ...node, children: [...children.values()] }
  }
  const visible = (node) => {
    const small = copy(node)
    return !isFunction(node.name) || kinds[node.name] === 'own' ? [small] : small.children
  }
  return copy(tree)
}

function merge(a, b) {
  const children = new Map(a.children.map((child) => [child.name, child]))
  for (const child of b.children) children.set(child.name, children.has(child.name) ? merge(children.get(child.name), child) : child)
  const merged = { ...a, value: a.value + b.value, children: [...children.values()] }
  if ('change_pct' in a) merged.change_pct = a.change_pct + b.change_pct // shares of the same total, so they add up
  return merged
}

// How much of its time the event loop was working, 0 to 100. null when the recording shows no event loop.
export function loopBusy(tree) {
  let total = 0
  let waiting = 0
  const pending = [{ node: tree, inLoop: false }]
  while (pending.length) {
    const { node, inLoop } = pending.pop()
    const starts = !inLoop && LOOP.test(node.name)
    if (starts) total += node.value
    if (inLoop && isWaiting(node.name)) {
      waiting += node.value
      continue
    }
    for (const child of node.children) pending.push({ node: child, inLoop: inLoop || starts })
  }
  return total ? (100 * (total - waiting)) / total : null
}

const runsLoop = (node) => LOOP.test(node.name) || node.children.some(runsLoop)

// Name of the thread that runs the event loop ("tid:720"), or undefined.
export const loopThread = (tree) => tree.children.find(runsLoop)?.name

// One thread (or "" for all), with or without the time the event loop only waited for work.
// That time also leaves the bars above it, so widths stay correct.
export function scope(tree, thread, hideWaiting) {
  function copy(node) {
    if (hideWaiting && isWaiting(node.name)) return { ...node, value: 0, children: [] }
    const children = node.children.map(copy).filter((child) => child.value > 0)
    const gone = node.children.reduce((sum, child) => sum + child.value, 0) - children.reduce((sum, child) => sum + child.value, 0)
    return { ...node, value: node.value - gone, children }
  }
  const threads = tree.children.filter((child) => !thread || child.name === thread)
  const small = threads.map(copy).filter((child) => child.value > 0)
  return { ...tree, value: small.reduce((sum, child) => sum + child.value, 0), children: small }
}

// The tree as rings for a round chart: one list per level of calls, each part as a share of the full circle.
export function rings(tree) {
  const levels = []
  function add(nodes, start, depth) {
    let from = start
    for (const node of nodes) {
      const to = from + node.value / tree.value
      ;(levels[depth] ??= []).push({ name: node.name, from, to })
      add(node.children, from, depth + 1)
      from = to
    }
  }
  if (tree.value) add(tree.children, 0, 0)
  return levels
}

// "tid:720" says little. The thread that does not start in threading.py is the main one.
export function threadLabel(node) {
  const started = node.children[0]?.name.startsWith('threading.py:Thread._bootstrap')
  return `${started ? 'Worker' : 'Main'} thread ${node.name.slice(4)}`
}

// "app.py:burn_cpu" -> {file: "app.py", func: "burn_cpu"}
export function splitName(name) {
  const at = name.indexOf(':')
  return at < 1 ? { file: '', func: name.replace(/^:/, '') } : { file: name.slice(0, at), func: name.slice(at + 1) }
}
