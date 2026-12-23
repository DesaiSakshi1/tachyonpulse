import Core from './Core.jsx'
import { title, when } from './lib.js'

function started(p) {
  const minutes = Math.floor((Date.now() - new Date(p.started_at)) / 60000)
  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes} min ago`
  return minutes < 1440 ? `${Math.floor(minutes / 60)} h ago` : `${Math.floor(minutes / 1440)} d ago`
}

// The start page: pick one of the running apps. No PID hunting.
export default function Home({ latest, snapshots, processes, busy, target, onRecord, onLive }) {
  return (
    <div className="home">
      <div>
      <h1>Which app is slow?</h1>
      <p className="muted">These Python apps are running on this computer. Recording needs no restart and no code changes.</p>
      {!processes && <div className="skeleton tall" role="status" aria-label="Looking for running apps" />}
      {processes?.length === 0 && (
        <div className="empty">
          <h2>No Python app is running</h2>
          <p>Start yours, and it appears here within 5 seconds. To try the demo app, run this in the project folder:</p>
          <pre><code>python -m target_app.app</code></pre>
        </div>
      )}
      {processes?.length > 0 && (
        <div className="scroll-x framed">
          <table className="apps">
            <thead><tr><th>App</th><th className="number">PID</th><th className="number">Memory</th><th>Started</th><th><span className="sr-only">Actions</span></th></tr></thead>
            <tbody>
              {processes.map((p) => (
                <tr key={p.pid}>
                  <td className="strong">{p.name}</td>
                  <td className="number mono">{p.pid}</td>
                  <td className="number mono">{Math.round(p.memory_mb)} MB</td>
                  <td className="muted">{started(p)}</td>
                  <td className="row-actions">
                    <button disabled={busy} aria-label={`Record ${p.name}, PID ${p.pid}`} onClick={() => onRecord({ ...target, pid: p.pid })}>Record {target.duration} s</button>
                    <button disabled={busy} aria-label={`Watch ${p.name} live, PID ${p.pid}`} onClick={() => onLive({ ...target, pid: p.pid })}>Live</button>
                    <a className="button" aria-label={`Watch the health of ${p.name}, PID ${p.pid}`} href={`#/health/${p.pid}`}>Health</a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {processes?.length > 0 && <p className="muted note">Use your app while it records, so the slow part really happens.</p>}
      {snapshots.length > 0 && (
        <section className="snapshots">
          <h2>Snapshots of frozen apps</h2>
          <ul className="framed">
            {snapshots.map((s) => <li key={s.id}><a href={`#/snapshot/${s.id}`}><span className="strong">{title(s)}</span><span className="muted">{when(s)}</span><span className="muted">{s.reason}</span></a></li>)}
          </ul>
        </section>
      )}
      </div>
      {latest && <Core key={latest.id} latest={latest} />}
    </div>
  )
}
