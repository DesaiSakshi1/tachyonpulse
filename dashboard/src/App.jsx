import { useEffect, useState } from 'react'
import Flamegraph from './Flamegraph.jsx'
import './App.css'

async function api(path, options) {
  const response = await fetch(`/api${path}`, options)
  const body = await response.json().catch(() => null)
  if (response.ok) return body
  const detail = body?.detail
  throw new Error(typeof detail === 'string' ? detail : detail?.[0]?.msg ?? 'The TachyonPulse server is not answering.')
}

function RecordForm({ onSaved, onError }) {
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.target)
    setBusy(true)
    onError('')
    try {
      const { id } = await api('/profiles', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          pid: Number(form.get('pid')),
          duration: Number(form.get('duration')),
          mode: form.get('mode'),
        }),
      })
      await onSaved(id)
    } catch (error) {
      onError(error.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <label>Process ID (PID)<input name="pid" type="number" min="1" required /></label>
      <label>Seconds<input name="duration" type="number" min="1" max="60" defaultValue="5" required /></label>
      <label>
        View
        <select name="mode">
          <option value="threads">Threads and blockers</option>
          <option value="async">Async tasks</option>
        </select>
      </label>
      <button disabled={busy}>{busy ? 'Recording…' : 'Record profile'}</button>
    </form>
  )
}

// 9 blocks on the same line are one problem, so show one row with a count.
function groupBlockers(blockers) {
  const groups = new Map()
  for (const b of blockers) {
    const key = `${b.coroutine} ${b.file}:${b.line}`
    const group = groups.get(key) ?? { ...b, key, count: 0, longest: 0 }
    group.count += 1
    group.longest = Math.max(group.longest, b.duration_ms)
    groups.set(key, group)
  }
  return [...groups.values()]
}

function Blockers({ blockers }) {
  if (!blockers.length) return <p className="ok">No event-loop blockers found.</p>
  return (
    <table>
      <thead><tr><th>Coroutine</th><th>Blocking line</th><th>Times</th><th>Longest</th></tr></thead>
      <tbody>
        {groupBlockers(blockers).map((b) => (
          <tr key={b.key}>
            <td>{b.coroutine}()</td>
            <td><code>{b.code || b.function}</code><small>{b.file}:{b.line}</small></td>
            <td className="number">{b.count}</td>
            <td className="number">{b.longest} ms</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Profile({ profile }) {
  return (
    <>
      <h2>Profile {profile.id}: PID {profile.pid}, {profile.duration} s, {profile.mode} view</h2>
      {profile.mode === 'threads' && (
        <section><h3>Event-loop blockers</h3><Blockers blockers={profile.blockers} /></section>
      )}
      <section>
        <h3>Flamegraph</h3>
        <p className="hint">Wider bar = more time, including time spent waiting. Click a bar to zoom, click the top bar to go back.</p>
        <Flamegraph tree={profile.tree} />
      </section>
      <section>
        <h3>Busiest functions</h3>
        <table>
          <thead><tr><th>Function</th><th>Self %</th><th>Self samples</th><th>Total samples</th></tr></thead>
          <tbody>
            {profile.top.map((row) => (
              <tr key={row.function}>
                <td><code>{row.function}</code></td>
                <td className="number">{row.self_pct}</td>
                <td className="number">{row.self}</td>
                <td className="number">{row.total}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  )
}

export default function App() {
  const [profiles, setProfiles] = useState([])
  const [profile, setProfile] = useState(null)
  const [error, setError] = useState('')

  async function open(id) {
    setError('')
    try {
      setProfile(await api(`/profiles/${id}`))
    } catch (problem) {
      setError(problem.message)
    }
  }

  async function saved(id) {
    setProfiles(await api('/profiles'))
    await open(id)
  }

  useEffect(() => {
    api('/profiles').then(setProfiles, (problem) => setError(problem.message))
  }, [])

  return (
    <div className="layout">
      <aside>
        <h1>TachyonPulse</h1>
        <RecordForm onSaved={saved} onError={setError} />
        <h3>Saved profiles</h3>
        {!profiles.length && <p className="hint">None yet. Enter a PID and record one.</p>}
        <ul>
          {profiles.map((p) => (
            <li key={p.id}>
              <button className="profile" aria-current={p.id === profile?.id} onClick={() => open(p.id)}>
                <span>#{p.id} PID {p.pid} ({p.mode})</span>
                <small>{new Date(p.created_at).toLocaleString()}{p.blockers > 0 && `, ${p.blockers} blocks`}</small>
              </button>
            </li>
          ))}
        </ul>
      </aside>
      <main>
        {error && <p className="error" role="alert">{error}</p>}
        {profile ? <Profile profile={profile} /> : <p className="hint">Record a running Python app, or open a saved profile.</p>}
      </main>
    </div>
  )
}
