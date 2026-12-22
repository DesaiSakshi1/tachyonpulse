import { baseName, blockerName, formatMs, KIND, plural, severity, SEVERITY } from './lib.js'
import { splitName } from './profile.js'

export function FunctionName({ name }) {
  const { file, func } = splitName(name)
  return <><span className="func">{func}</span>{file && <span className="file">{file}</span>}</>
}

// The lines around a blocker, with the blocking one marked.
function Source({ lines, at }) {
  if (!lines?.length) return null
  const indent = Math.min(...lines.filter((l) => l.code.trim()).map((l) => l.code.search(/\S/)))
  return (
    <pre className="source" tabIndex="0" aria-label="Source code around the blocking line">
      {lines.map((l) => <code key={l.line} data-hit={l.line === at || undefined}><span>{l.line}</span>{l.code.slice(indent) || ' '}</code>)}
    </pre>
  )
}

export function BlockerList({ rows, source, current, onPick, mode }) {
  if (!rows.length) {
    return (
      <div className="side-empty">
        <h2>{mode === 'async' ? 'Function details' : 'Blocking lines'}</h2>
        <p>{mode === 'async' ? 'Blocking lines are found by a recording in the Threads view.' : 'None. Nothing held the event loop for more than 20 ms.'}</p>
        <p>Click a bar to see who calls a function and what it calls.</p>
      </div>
    )
  }
  return (
    <>
      <h2>Blocking lines, worst first</h2>
      <ol className="blockers">
        {rows.map((b) => {
          const open = b.key === current
          return (
            <li key={b.key} className={severity(b.longest)}>
              <button aria-expanded={open} onClick={() => onPick(open ? null : b)}>
                <code>{b.code || `${b.function}()`}</code>
                <span className="where">{b.coroutine}() at {baseName(b.file)}:{b.line}</span>
                <span className="cost"><strong>{formatMs(b.longest)}</strong> longest, {plural(b.count, 'time')}, {formatMs(b.total)} in total</span>
                <span className="sr-only">{SEVERITY[severity(b.longest)]} severity</span>
              </button>
              {open && <Source lines={source?.[`${b.file}:${b.line}`]} at={b.line} />}
            </li>
          )
        })}
      </ol>
    </>
  )
}

function Relations({ heading, map, all, onSelect }) {
  const rows = [...map].sort((a, b) => b[1] - a[1]).slice(0, 6)
  if (!rows.length) return null
  return (
    <section>
      <h3>{heading}</h3>
      <ul className="relations">
        {rows.map(([name, value]) => (
          <li key={name}>
            <button onClick={() => onSelect(name)}><span><FunctionName name={name} /></span><span className="mono">{((100 * value) / all).toFixed(1)}%</span></button>
          </li>
        ))}
      </ul>
    </section>
  )
}

export function FunctionDetails({ name, stats, kind, all, blockers, onSelect, onBack }) {
  const row = stats.get(name)
  const { file, func } = splitName(name)
  const shares = row && [['In this function', row.self], ['With everything it calls', row.total]]
  return (
    <>
      <button className="link back" onClick={onBack}>{blockers.length > 0 ? 'Back to blocking lines' : 'Close details'}</button>
      <h2 className="detail-title">{func}</h2>
      <p className="muted">{[KIND[kind], file].filter(Boolean).join(', ')}</p>
      {!row && <p className="muted">Not part of this view. Change the filters above the graph to see it.</p>}
      {row && (
        <>
          <dl className="shares">
            {shares.map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd className="mono">{((100 * value) / all).toFixed(1)}%</dd>
                <dd className="meter" aria-hidden="true"><span style={{ transform: `scaleX(${value / all})` }} /></dd>
              </div>
            ))}
          </dl>
          {blockers.filter((b) => blockerName(b) === name).map((b) => (
            <p key={b.key} className={`blocked-note ${severity(b.longest)}`}>Blocked the event loop {plural(b.count, 'time')} at line {b.line}, for up to {formatMs(b.longest)}.</p>
          ))}
          <Relations heading="Called by" map={row.callers} all={all} onSelect={onSelect} />
          <Relations heading="Calls" map={row.callees} all={all} onSelect={onSelect} />
        </>
      )}
    </>
  )
}
