import { useCallback, useMemo, useState } from 'react'
import Flamegraph from './Flamegraph.jsx'
import { baseName, formatMs, groupBlockers, plural, SEVERITY, severity } from './lib.js'
import Pulse from './Pulse.jsx'

export function Stat({ label, value, detail, tone = '' }) {
  return (
    <div className="panel stat">
      <dt>{label}</dt>
      <dd className={`value ${tone}`}>{value}</dd>
      <dd className="detail">{detail}</dd>
    </div>
  )
}

function Stats({ profile, rows }) {
  const { blockers, duration, mode, tree } = profile
  const samples = plural(tree.value, 'sample')
  if (mode === 'async') {
    const unchecked = { value: 'Not checked', tone: 'none', detail: 'Record in Threads mode to check' }
    return (
      <dl className="stats">
        <Stat label="Total time" value={`${duration} s`} detail={samples} />
        <Stat label="Event-loop blocks" {...unchecked} />
        <Stat label="Longest block" {...unchecked} />
      </dl>
    )
  }
  const worst = rows[0]
  const held = blockers.reduce((sum, b) => sum + b.duration_ms, 0)
  return (
    <dl className="stats">
      <Stat label="Total time" value={`${duration} s`} detail={`${samples} from ${plural(tree.children.length, 'thread')}`} />
      <Stat
        label="Event-loop blocks" value={blockers.length}
        detail={worst ? `${formatMs(held)} in total, on ${plural(rows.length, 'line')} of code` : 'The event loop stayed free'}
      />
      {worst ? (
        <Stat
          label="Longest block" value={formatMs(worst.longest)} tone={severity(worst.longest)}
          detail={<span className="mono">{worst.coroutine}() at {baseName(worst.file)}:{worst.line}</span>}
        />
      ) : <Stat label="Longest block" value="None" tone="low" detail="Nothing to fix here" />}
    </dl>
  )
}

function Legend() {
  return (
    <ul className="legend" aria-label="Severity colours">
      <li className="high">High, 100 ms or more</li>
      <li className="medium">Medium, 40 to 100 ms</li>
      <li className="low">Low, under 40 ms</li>
    </ul>
  )
}

function BlockerTable({ rows, selected }) {
  return (
    <div className="scroll-x">
      <table>
        <thead>
          <tr>
            <th>Severity</th><th>Blocking line</th><th>Coroutine</th>
            <th className="number">Times</th><th className="number">Longest</th><th className="number">Total</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((b) => (
            <tr key={b.key} data-selected={b.key === selected}>
              <td><span className={`badge ${severity(b.longest)}`}>{SEVERITY[severity(b.longest)]}</span></td>
              <td><code>{b.code || b.function}</code><small className="mono" title={b.file}>{baseName(b.file)}:{b.line}</small></td>
              <td className="mono">{b.coroutine}()</td>
              <td className="number mono">{b.count}</td>
              <td className="number mono">{formatMs(b.longest)}</td>
              <td className="number mono">{formatMs(b.total)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Blockers({ profile, rows }) {
  const [selected, setSelected] = useState(null)
  if (!rows.length) {
    return (
      <section className="panel">
        <h2>No blocks found</h2>
        <p className="hint">Nothing held the event loop for more than 20 ms. If you expected a block, record again while the slow request is running.</p>
      </section>
    )
  }
  return (
    <>
      <section className="panel">
        <div className="panel-head"><h2>When the event loop was blocked</h2><Legend /></div>
        <Pulse blockers={profile.blockers} seconds={profile.duration} onSelect={setSelected} />
      </section>
      <section className="panel">
        <h2>Blockers, worst first</h2>
        <BlockerTable rows={rows} selected={selected} />
      </section>
    </>
  )
}

export function TopFunctions({ rows }) {
  return (
    <div className="scroll-x">
      <table>
        <thead>
          <tr>
            <th>Function</th><th className="number">Self %</th>
            <th className="number">Self samples</th><th className="number">Total samples</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.function}>
              <td><code>{row.function}</code></td>
              <td className="number mono">{row.self_pct.toFixed(1)}</td>
              <td className="number mono">{row.self.toLocaleString()}</td>
              <td className="number mono">{row.total.toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function Results({ profile, profiles, onCompare }) {
  const rows = useMemo(() => groupBlockers(profile.blockers), [profile])
  const blocked = useMemo(
    // Rows are worst first. Reversed, the worst colour of a function is written last and wins.
    () => new Map([...rows].reverse().map((b) => [`${baseName(b.file)}:${b.function}`, severity(b.longest)])),
    [rows],
  )
  // A blocker has the same hue in the flame chart as in the table.
  const colorOf = useCallback((d) => `var(--flame-${blocked.get(d.data.name) ?? 'other'})`, [blocked])
  const older = (profiles ?? []).filter((p) => p.mode === profile.mode && p.id < profile.id)
  const recorded = new Date(profile.created_at).toLocaleString([], { dateStyle: 'long', timeStyle: 'short' })

  return (
    <article className="results">
      <header>
        <h1>PID <span className="mono">{profile.pid}</span></h1>
        <p className="hint">{profile.mode === 'threads' ? 'Threads' : 'Async'} recording, {recorded}</p>
        {older.length > 0 && (
          <label className="compare-pick">
            <span>Compare with an older recording</span>
            <select value="" onChange={(e) => onCompare(Number(e.target.value))}>
              <option value="" disabled>Choose one</option>
              {older.map((p) => (
                <option key={p.id} value={p.id}>
                  PID {p.pid}, {new Date(p.created_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}
                </option>
              ))}
            </select>
          </label>
        )}
      </header>
      <Stats profile={profile} rows={rows} />
      {profile.mode === 'threads' && <Blockers profile={profile} rows={rows} />}
      <section className="panel">
        <h2>Where the time went</h2>
        <Flamegraph tree={profile.tree} colorOf={colorOf} />
      </section>
      <section className="panel">
        <h2>Busiest functions</h2>
        <TopFunctions rows={profile.top} />
      </section>
    </article>
  )
}

export function ResultsSkeleton() {
  return (
    <div className="results" role="status" aria-label="Opening profile">
      <div className="skeleton title-size" />
      <div className="stats">{[1, 2, 3].map((n) => <div key={n} className="skeleton stat-size" />)}</div>
      <div className="skeleton chart-size" />
      <div className="skeleton chart-size" />
    </div>
  )
}
