import { useCallback, useEffect, useState } from 'react'
import Flamegraph from './Flamegraph.jsx'
import { api, changeTone, formatChange } from './lib.js'

const when = (p) => new Date(p.created_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })

function ChangeTable({ rows }) {
  if (!rows.length) return <p className="hint">No function changed its share of the time by 0.1 points or more.</p>
  return (
    <div className="scroll-x">
      <table>
        <thead>
          <tr><th>Function</th><th className="number">Before</th><th className="number">After</th><th className="number">Change</th></tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.function}>
              <td><code>{row.function}</code></td>
              <td className="number mono">{row.before_pct.toFixed(1)}%</td>
              <td className="number mono">{row.after_pct.toFixed(1)}%</td>
              <td className="number mono"><span className={`badge ${changeTone(row.change_pct)}`}>{formatChange(row.change_pct)}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// `after` is the recording that is open; `before` is the older one picked to compare with.
// App gives each pair its own key, so a new pair starts with empty state.
export default function Compare({ before, after, onClose }) {
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let current = true // ignore an answer that arrives after the view is closed
    api(`/diff?before=${before}&after=${after}`).then(
      (loaded) => current && setResult(loaded),
      (problem) => current && setError(problem.message),
    )
    return () => { current = false }
  }, [before, after])

  const colorOf = useCallback((d) => `var(--flame-${changeTone(d.data.change_pct)})`, [])
  const label = useCallback((d) => `${d.data.name}: ${formatChange(d.data.change_pct)} of the time`, [])

  if (error) {
    return (
      <div className="error" role="alert">
        <strong>Could not compare these recordings</strong>
        <p>{error}</p>
        <button className="quiet" onClick={onClose}>Back to the recording</button>
      </div>
    )
  }
  if (!result) return <div className="skeleton chart-size" role="status" aria-label="Comparing recordings" />

  const worse = result.functions.filter((row) => row.change_pct >= 1)
  const better = result.functions.filter((row) => row.change_pct <= -1)
  return (
    <article className="results">
      <header className="compare-head">
        <div>
          <h1>Compared with PID <span className="mono">{result.before.pid}</span></h1>
          <p className="hint">Before: {when(result.before)}. After: {when(result.after)}.</p>
        </div>
        <button className="quiet" onClick={onClose}>Back to the recording</button>
      </header>
      <dl className="stats">
        <div className="panel stat"><dt>Takes more time</dt><dd className={`value ${worse.length ? 'high' : 'low'}`}>{worse.length}</dd><dd className="detail">functions, by 1 point or more</dd></div>
        <div className="panel stat"><dt>Takes less time</dt><dd className="value">{better.length}</dd><dd className="detail">functions, by 1 point or more</dd></div>
        <div className="panel stat"><dt>Biggest change</dt><dd className={`value ${changeTone(result.functions[0]?.change_pct ?? 0)}`}>{result.functions[0] ? formatChange(result.functions[0].change_pct) : 'None'}</dd><dd className="detail mono">{result.functions[0]?.function ?? 'Same as before'}</dd></div>
      </dl>
      <section className="panel">
        <div className="panel-head">
          <h2>Share of the time, biggest increase first</h2>
          <p className="hint">Shares, not seconds, so recordings of different lengths compare fairly. Waiting counts too: when a blocker is fixed, the event loop waits more, so its waiting function grows.</p>
        </div>
        <ChangeTable rows={result.functions} />
      </section>
      <section className="panel">
        <div className="panel-head">
          <h2>Where it changed</h2>
          <ul className="legend" aria-label="Colours">
            <li className="worse">Takes more of the time</li>
            <li className="better">Takes less of the time</li>
          </ul>
        </div>
        <Flamegraph tree={result.tree} colorOf={colorOf} label={label} />
      </section>
    </article>
  )
}
