import { useCallback, useMemo, useRef, useState } from 'react'
import { BlockerList, FunctionDetails, FunctionName } from './Details.jsx'
import Flamegraph from './Flamegraph.jsx'
import { blockerName, KIND } from './lib.js'
import { functionStats, loopThread, onlyOwn, scope, threadLabel } from './profile.js'

const TABLE_LIMIT = 200
const COLUMNS = { self: 'In function', total: 'With calls' }

function FunctionTable({ stats, kinds, term, all, selected, onSelect }) {
  const [sort, setSort] = useState('self')
  const rows = [...stats.values()]
    .filter((r) => r.name.toLowerCase().includes(term.toLowerCase()))
    .sort((a, b) => b[sort] - a[sort] || b.total - a.total)
  if (!rows.length) return <p className="muted no-match">No function matches “{term}”.</p>
  return (
    <div className="scroll-x">
      <table className="functions">
        <thead>
          <tr>
            <th>Function</th>
            {Object.entries(COLUMNS).map(([key, label]) => (
              <th key={key} className="number" aria-sort={sort === key ? 'descending' : undefined}><button className="link" onClick={() => setSort(key)}>{label}</button></th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, TABLE_LIMIT).map((r) => (
            <tr key={r.name} data-selected={r.name === selected || undefined}>
              <td><button className="row-button" data-tone={kinds[r.name]} onClick={() => onSelect(r.name)}><FunctionName name={r.name} /></button></td>
              {Object.keys(COLUMNS).map((key) => (
                <td key={key} className="number mono"><span className="share" style={{ '--share': r[key] / all }}>{((100 * r[key]) / all).toFixed(1)}%</span></td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > TABLE_LIMIT && <p className="muted no-match">Showing the top {TABLE_LIMIT} of {rows.length}. Search to find the others.</p>}
    </div>
  )
}

// Flame graph or table on the left, details on the right. Used by a recording and by the live view.
export default function Workspace({ tree, kinds, rows, source, mode, block, onBlock }) {
  const [view, setView] = useState('flame')
  const [onlyMine, setOnlyMine] = useState(null) // null until the user picks
  const loop = useMemo(() => loopThread(tree), [tree])
  const [chosen, setChosen] = useState(null) // a thread name, "" for all, null until the user picks one
  const [hideWaiting, setHideWaiting] = useState(true)
  const [term, setTerm] = useState('')
  const [found, setFound] = useState(0) // share of the time the search matched
  const [selected, setSelected] = useState(null)
  const [focus, setFocus] = useState(null)
  const reset = useRef(null)
  const hasKinds = Object.keys(kinds).length > 0 // async and older recordings do not know the folders
  const thread = chosen ?? loop ?? ''
  const part = useMemo(() => scope(tree, thread, hideWaiting), [tree, thread, hideWaiting])
  // Framework code is many rows deep, so start with the user's own, unless a blocking line is outside it.
  const own = onlyMine ?? (Object.values(kinds).includes('own') && rows.every((b) => kinds[blockerName(b)] === 'own'))
  const shownTree = useMemo(() => (own ? onlyOwn(part, kinds) : part), [own, part, kinds])
  const stats = useMemo(() => functionStats(shownTree), [shownTree])
  const blocking = useMemo(() => new Set(rows.map(blockerName)), [rows])
  const toneOf = useCallback((d) => {
    if (blocking.has(d.data.name)) return 'blocked'
    return kinds[d.data.name] ?? (hasKinds ? 'thread' : 'plain')
  }, [blocking, kinds, hasKinds])
  const picked = rows.find((b) => b.key === block)

  // A line can be picked here or on the timeline. Both ways show it in the list and zoom to it.
  const [lastBlock, setLastBlock] = useState(block)
  if (block !== lastBlock) {
    setLastBlock(block)
    setSelected(null)
    setFocus(picked ? { name: blockerName(picked) } : null)
  }

  function pickBlock(b) {
    onBlock(b?.key ?? null)
    if (!b) reset.current?.()
  }

  return (
    <div className="workspace">
      <section className="stage" aria-label="Where the time went">
        <div className="toolbar">
          <div className="segments" role="group" aria-label="Show as">
            <button aria-pressed={view === 'flame'} onClick={() => setView('flame')}>Flame graph</button>
            <button aria-pressed={view === 'table'} onClick={() => setView('table')}>Functions</button>
          </div>
          <input type="search" aria-label="Find a function" placeholder="Find a function or file" value={term} onChange={(e) => setTerm(e.target.value.trimStart())} />
          {view === 'flame' && term && <span className="found" role="status">{found > 0 ? `${found.toFixed(1)}% of the time` : 'No match'}</span>}
          {view === 'flame' && <button className="push" onClick={() => reset.current?.()}>Reset view</button>}
        </div>
        {(loop || hasKinds || tree.children.length > 1) && <div className="toolbar filters">
          {tree.children.length > 1 && (
            <select aria-label="Thread" value={thread} onChange={(e) => setChosen(e.target.value)}>
              <option value="">All threads</option>
              {tree.children.map((t) => <option key={t.name} value={t.name}>{t.name === loop ? 'Event loop thread' : threadLabel(t)}</option>)}
            </select>
          )}
          {loop && <label className="check"><input type="checkbox" checked={hideWaiting} onChange={(e) => setHideWaiting(e.target.checked)} />Hide waiting</label>}
          {hasKinds && <label className="check"><input type="checkbox" checked={own} onChange={(e) => setOnlyMine(e.target.checked)} />Only my code</label>}
        </div>}
        {part.value === 0 && <p className="nothing">The event loop only waited for work here. Use the app while it records, or untick “Hide waiting”.</p>}
        {part.value > 0 && view === 'table' && <FunctionTable stats={stats} kinds={kinds} term={term} all={part.value} selected={selected} onSelect={setSelected} />}
        {part.value > 0 && view === 'flame' && (
          <>
            <Flamegraph
              tree={shownTree} toneOf={toneOf} term={term} onSearch={setFound} focus={focus} resetRef={reset}
              selected={selected ?? (picked && blockerName(picked))} onSelect={setSelected}
            />
            <ul className="legend" aria-label="Colours">
              {rows.length > 0 && <li data-tone="blocked">Blocked the event loop</li>}
              {hasKinds && Object.entries(KIND).filter(([kind]) => !own || kind === 'own').map(([kind, text]) => <li key={kind} data-tone={kind}>{text}</li>)}
              <li>Wider means more {loop && hideWaiting ? 'working time' : 'time'}. Click a bar to zoom in. Drag to turn the graph.</li>
            </ul>
          </>
        )}
      </section>
      <aside className="side" aria-label="Details">
        {selected
          ? <FunctionDetails name={selected} stats={stats} kind={kinds[selected]} all={part.value} blockers={rows} onSelect={setSelected} onBack={() => setSelected(null)} />
          : <BlockerList rows={rows} source={source} current={block} onPick={pickBlock} mode={mode} />}
      </aside>
    </div>
  )
}
