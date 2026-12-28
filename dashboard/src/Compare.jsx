import { useCallback, useEffect, useMemo, useState } from 'react'
import { FunctionName } from './Details.jsx'
import Flamegraph from './Flamegraph.jsx'
import { api, changeTone, formatChange, title, when } from './lib.js'
import { isWaiting, loopThread, onlyOwn, scope, splitName } from './profile.js'

function ChangeTable({ rows }) {
  if (!rows.length) return <p className="muted no-match">No function changed its share of the time by 0.1 points or more.</p>
  return (
    <div className="scroll-x">
      <table>
        <thead><tr><th>Function</th><th className="number">Before</th><th className="number">After</th><th className="number">Change</th></tr></thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.function}>
              <td><FunctionName name={row.function} /></td>
              <td className="number mono">{row.before_pct.toFixed(1)}%</td>
              <td className="number mono">{row.after_pct.toFixed(1)}%</td>
              <td className={`number mono change ${isWaiting(row.function) ? '' : changeTone(row.change_pct)}`}>{formatChange(row.change_pct)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Side({ label, recording }) {
  return (
    <a href={`#/recording/${recording.id}`}>
      <span className="muted">{label}</span><strong>{title(recording)}</strong><span className="muted">{when(recording)}, {recording.duration} s</span>
    </a>
  )
}

export default function Compare({ before, after }) {
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [own, setOwn] = useState(true)
  const hasKinds = Object.keys(result?.kinds ?? {}).length > 0
  const tree = useMemo(() => {
    if (!result) return null
    const work = scope(result.tree, loopThread(result.tree), true)
    return own && hasKinds ? onlyOwn(work, result.kinds) : work
  }, [result, own, hasKinds])

  useEffect(() => {
    let wanted = true
    api(`/diff?before=${before}&after=${after}`).then((r) => wanted && setResult(r), (problem) => wanted && setError(problem.message))
    return () => { wanted = false }
  }, [before, after])

  const toneOf = useCallback((d) => (isWaiting(d.data.name) ? 'other' : changeTone(d.data.change_pct ?? 0)), [])
  const label = useCallback((d) => `${d.data.name}\nChanged by ${formatChange(d.data.change_pct ?? 0)}`, [])
  const back = <a className="button" href={`#/recording/${after}`}>Back to the recording</a>

  if (error) return <div className="error" role="alert"><strong>Could not compare these recordings</strong><p>{error}</p>{back}</div>
  if (!result) return <div className="skeleton tall" role="status" aria-label="Comparing" />

  // Rows come sorted from the biggest increase to the biggest decrease.
  const work = result.functions.filter((f) => !isWaiting(f.function))
  const waiting = result.functions.filter((f) => isWaiting(f.function)).reduce((sum, f) => sum + f.change_pct, 0)
  const worst = work.find((f) => changeTone(f.change_pct) === 'worse')
  const best = work.findLast((f) => changeTone(f.change_pct) === 'better')
  const name = (f) => <code>{splitName(f.function).func}</code>
  return (
    <article>
      <header className="page-head"><h1>What changed</h1><div className="head-actions">{back}</div></header>
      <div className="versus"><Side label="Before" recording={result.before} /><Side label="After" recording={result.after} /></div>
      <p className="finding">
        {!worst && !best && <strong>No function that does work changed by a full point or more. </strong>}
        {best && <>{name(best)} went down the most, {formatChange(best.change_pct)}. </>}
        {worst && <>{name(worst)} went up the most, {formatChange(worst.change_pct)}. </>}
        {changeTone(waiting) !== 'other' && <>The event loop spent {waiting > 0 ? 'more' : 'less'} of its time free, {formatChange(waiting)}.</>}
      </p>
      {[['Before', result.before], ['After', result.after]].map(([part, side]) => side.warning && (
        <p key={part} className="caution"><strong>{part}: read the times with care.</strong> {side.warning}</p>
      ))}
      <div className="workspace compare">
        <section className="stage" aria-label="Where it changed">
          <div className="toolbar">
            <h2>Where the event loop worked, after</h2>
            {hasKinds && <label className="check push"><input type="checkbox" checked={own} onChange={(e) => setOwn(e.target.checked)} />Only my code</label>}
          </div>
          {tree.value === 0 && <p className="nothing">The event loop only waited for work in the second recording.</p>}
          {tree.value > 0 && <Flamegraph tree={tree} toneOf={toneOf} label={label} />}
          <ul className="legend" aria-label="Colours">
            <li data-tone="worse">Takes more of the time</li><li data-tone="better">Takes less</li><li data-tone="other">Changed by under 1 point</li>
          </ul>
        </section>
        <aside className="side" aria-label="Changed functions">
          <h2>Share of the time</h2>
          <p className="muted">Shares, not seconds, so recordings of different lengths compare fairly. More waiting is good: the event loop is free.</p>
          <ChangeTable rows={result.functions} />
        </aside>
      </div>
    </article>
  )
}
