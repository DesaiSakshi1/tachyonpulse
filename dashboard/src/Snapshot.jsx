import { useEffect, useState } from 'react'
import DeleteButton from './DeleteButton.jsx'
import { api, baseName, stackTitle, title, when } from './lib.js'

function Stack({ stack, stuck, open }) {
  const [all, setAll] = useState(false)
  const own = stack.frames.filter((f) => f.kind === 'own')
  const frames = all || !own.length ? stack.frames : own
  const hidden = stack.frames.length - frames.length
  return (
    <details className="stack framed" open={open}>
      <summary><strong>{stackTitle(stack)}</strong> <span className="muted">{own.length ? `in ${own.at(-1).function}()` : 'not in your code'}</span></summary>
      <ol>
        {frames.map((f, n) => (
          <li key={n} data-tone={f.kind} data-hit={(stuck && f.file === stuck.file && f.line === stuck.line && f.function === stuck.function) || undefined}>
            <span className="func">{f.function}</span><span className="file" title={f.file}>{baseName(f.file)}{f.line > 0 && `:${f.line}`}</span>
            {f.code && <code>{f.code}</code>}
          </li>
        ))}
      </ol>
      {(hidden > 0 || all) && <button className="link" onClick={() => setAll(!all)}>{all ? 'Show only my code' : `Show ${hidden} library and Python calls`}</button>}
    </details>
  )
}

// What every thread and task was doing at one moment. The line the app is stuck at comes first.
export function SnapshotView({ snapshot }) {
  const stuck = snapshot.stuck_at
  const main = snapshot.threads.findIndex((t) => t.state.includes('main thread'))
  return (
    <>
      <p className="finding">
        {stuck ? <>The main thread was in <strong className="high">{stuck.function}()</strong> at {baseName(stuck.file)}:{stuck.line}</> : <strong>The main thread was not in your own code</strong>}
        {stuck?.code && <>: <code>{stuck.code}</code></>}
      </p>
      <section className="stacks">
        <h2>Threads</h2>
        {snapshot.threads.map((t, n) => <Stack key={t.thread} stack={t} stuck={stuck} open={n === main} />)}
      </section>
      {snapshot.tasks.length > 0 && (
        <section className="stacks">
          <h2>Asyncio tasks</h2>
          {snapshot.tasks.map((t, n) => <Stack key={n} stack={t} stuck={stuck} open={!!stuck && t.frames.some((f) => f.function === stuck.function && f.line === stuck.line)} />)}
        </section>
      )}
    </>
  )
}

// The page of one saved snapshot.
export default function Snapshot({ id, onDelete }) {
  const [snapshot, setSnapshot] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    let wanted = true
    api(`/snapshots/${id}`).then((s) => wanted && setSnapshot(s), (problem) => wanted && setError(problem.message))
    return () => { wanted = false }
  }, [id])

  if (error) return <div className="error" role="alert"><strong>Could not open this snapshot</strong><p>{error}</p></div>
  if (!snapshot) return <div className="skeleton tall" role="status" aria-label="Opening the snapshot" />
  return (
    <article>
      <header className="page-head">
        <div>
          <h1>{title(snapshot)}</h1>
          <p className="muted">Snapshot of PID {snapshot.pid}, {when(snapshot, 'long')}. {snapshot.reason}.</p>
        </div>
        <div className="head-actions"><DeleteButton what="snapshot" name={title(snapshot)} onDelete={() => onDelete(id)} /></div>
      </header>
      <SnapshotView snapshot={snapshot} />
    </article>
  )
}
