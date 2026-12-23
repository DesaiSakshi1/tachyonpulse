import { useMemo, useState } from 'react'
import { formatMs, groupBlockers, plural, title, when } from './lib.js'
import { loopBusy } from './profile.js'
import Timeline from './Timeline.jsx'
import Workspace from './Workspace.jsx'

// The answer first, in one sentence. The rest of the page is the evidence.
function Finding({ recording, rows }) {
  if (recording.mode === 'async') return <p className="finding">Tasks with their full await chains. Blocking lines are only found in the Threads view.</p>
  const busy = loopBusy(recording.tree)
  const working = busy !== null && ` It was working ${busy.toFixed(0)}% of the time and waiting for the rest.`
  if (!rows.length) return <p className="finding"><strong>Nothing blocked the event loop</strong> for more than 20 ms.{working}</p>
  const total = rows.reduce((sum, b) => sum + b.total, 0)
  return (
    <p className="finding">
      <strong>The event loop was blocked for {formatMs(total)} of {recording.duration} s</strong>, {plural(recording.blockers.length, 'time')}, by {plural(rows.length, 'line')} of code.{working}
    </p>
  )
}

function Delete({ name, onDelete }) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  if (!asking) return <button onClick={() => setAsking(true)}>Delete</button>

  async function remove() {
    setBusy(true)
    await onDelete()
    setBusy(false) // only matters when the delete failed and this page is still here
    setAsking(false)
  }
  return (
    <div className="ask" role="group" aria-label="Confirm delete">
      <span>Delete this recording of {name} for good?</span>
      <button className="danger" disabled={busy} onClick={remove}>Delete recording</button>
      <button autoFocus disabled={busy} onClick={() => setAsking(false)}>Keep</button>
    </div>
  )
}

export default function Recording({ recording, recordings, onDelete }) {
  const rows = useMemo(() => groupBlockers(recording.blockers), [recording])
  const [block, setBlock] = useState(null) // key of the blocking line being looked at
  const older = (recordings ?? []).filter((r) => r.mode === recording.mode && r.id < recording.id)

  return (
    <article className="page-in">
      <header className="page-head">
        <div>
          <h1>{title(recording)}</h1>
          <p className="muted">
            {recording.name && `PID ${recording.pid}. `}{recording.mode === 'async' ? 'Async' : 'Threads'} view, {recording.duration} s, {when(recording, 'long')}. {plural(recording.tree.value, 'sample')} from {plural(recording.tree.children.length, 'thread')}.
          </p>
        </div>
        <div className="head-actions">
          {older.length > 0 && (
            <select aria-label="Compare with an older recording" value="" onChange={(e) => { location.hash = `#/compare/${e.target.value}/${recording.id}` }}>
              <option value="" disabled>Compare with…</option>
              {older.map((r) => <option key={r.id} value={r.id}>{title(r)}, {when(r)}</option>)}
            </select>
          )}
          <a className="button" href={`/api/profiles/${recording.id}/report`} download>Download report</a>
          <Delete name={title(recording)} onDelete={() => onDelete(recording.id)} />
        </div>
      </header>
      <Finding recording={recording} rows={rows} />
      {rows.length > 0 && <Timeline blockers={recording.blockers} seconds={recording.duration} current={block} onPick={(key) => setBlock(key === block ? null : key)} />}
      <Workspace tree={recording.tree} kinds={recording.kinds} rows={rows} source={recording.source} mode={recording.mode} block={block} onBlock={setBlock} />
    </article>
  )
}
