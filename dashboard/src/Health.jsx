import { useEffect, useState } from 'react'
import { api, formatMs, socketUrl } from './lib.js'
import { SnapshotView } from './Snapshot.jsx'

const KEEP = 60 // checks, about 2 minutes
const STATE = { ok: 'Answering', hung: 'Not answering', down: 'Nothing listens at this address' }

// Runs while `watched` is set. A hang brings its snapshot along in the same message.
function Checks({ pid, watched, onSnapshot }) {
  const [checks, setChecks] = useState([])
  const [snapshot, setSnapshot] = useState(null)
  const [ended, setEnded] = useState('')

  useEffect(() => {
    const socket = new WebSocket(socketUrl(location, 'watch', { pid, url: watched.url, timeout: watched.timeout }))
    let count = 0
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data)
      if (message.error) {
        setEnded(message.error)
        return
      }
      count += 1
      setChecks((old) => [...old, { ...message, number: count }].slice(-KEEP))
      if (message.snapshot) {
        setSnapshot(message.snapshot)
        onSnapshot()
      }
    }
    socket.onclose = (event) => {
      if (event.code !== 1000) setEnded((old) => old || 'Lost the connection to the TachyonPulse server. Check that it is still running.')
    }
    return () => socket.close()
  }, [pid, watched, onSnapshot])

  const last = checks.at(-1)
  return (
    <>
      {ended && <div className="error spaced" role="alert"><strong>Watching stopped</strong><p>{ended}</p></div>}
      {!last && !ended && <div className="skeleton" role="status">Asking for the first answer…</div>}
      {last && (
        <section className="timeline" aria-labelledby="checks-title">
          <div className="timeline-head">
            <h2 id="checks-title">Answer time</h2>
            <p role="status"><strong className={`state ${last.state === 'ok' ? 'low' : 'high'}`}>{STATE[last.state]}</strong>{last.state === 'ok' && <span className="mono"> in {formatMs(last.ms)}</span>}</p>
          </div>
          <div className="beats" aria-hidden="true">
            {checks.map((c) => <span key={c.number} className={c.state === 'ok' ? 'low' : 'high'} style={{ height: `${c.state === 'ok' ? Math.max(2, (100 * c.ms) / (1000 * watched.timeout)) : 100}%` }} />)}
          </div>
          <p className="muted strip-note">One check every 2 seconds. The top line is your limit of {watched.timeout} s. If the app reaches it, a snapshot is saved.</p>
        </section>
      )}
      {snapshot && <section className="caught" aria-label="Newest snapshot"><p className="muted">{snapshot.reason}. <a href={`#/snapshot/${snapshot.id}`}>Open the saved snapshot</a></p><SnapshotView snapshot={snapshot} /></section>}
    </>
  )
}

// Watches one app's health check, and saves what the app was doing the moment it stops answering.
export default function Health({ pid, app, onSnapshot }) {
  const [typed, setTyped] = useState(null) // null until the user changes the suggested address
  const [timeout, setTimeoutSeconds] = useState(2)
  const [watched, setWatched] = useState(null) // { url, timeout } while watching
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const url = typed ?? (app?.port ? `http://127.0.0.1:${app.port}/health` : '')

  async function snapshotNow() {
    setBusy(true)
    setError('')
    try {
      const { id } = await api('/snapshots', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pid }) })
      await onSnapshot()
      location.hash = `#/snapshot/${id}`
    } catch (problem) {
      setError(problem.message)
      setBusy(false)
    }
  }

  return (
    <article>
      <header className="page-head">
        <div>
          <h1>{app?.name || `PID ${pid}`}</h1>
          <p className="muted">When this app freezes, TachyonPulse saves the exact line every thread and task is at.</p>
        </div>
        <div className="head-actions"><button disabled={busy} onClick={snapshotNow}>{busy ? 'Reading the app…' : 'Take a snapshot now'}</button></div>
      </header>
      {error && <div className="error spaced" role="alert"><strong>Could not take a snapshot</strong><p>{error}</p></div>}
      <form className="health-form" onSubmit={(e) => { e.preventDefault(); setWatched(watched ? null : { url, timeout }) }}>
        <label><span>Health check address</span><input className="mono" type="url" required disabled={!!watched} placeholder="http://127.0.0.1:8000/health" value={url} onChange={(e) => setTyped(e.target.value)} /></label>
        <label><span>Frozen after</span>
          <select disabled={!!watched} value={timeout} onChange={(e) => setTimeoutSeconds(Number(e.target.value))}>{[1, 2, 5, 10].map((s) => <option key={s} value={s}>{s} s</option>)}</select>
        </label>
        <button className={watched ? '' : 'primary'}>{watched ? 'Stop watching' : 'Start watching'}</button>
      </form>
      {watched && <Checks pid={pid} watched={watched} onSnapshot={onSnapshot} />}
    </article>
  )
}
