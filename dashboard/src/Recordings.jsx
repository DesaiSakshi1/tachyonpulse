import { useState } from 'react'
import { isRunning, plural, severity, title } from './lib.js'

const day = (r) => new Date(r.created_at).toDateString()
const dayLabel = (r) => (day(r) === new Date().toDateString() ? 'Today' : new Date(r.created_at).toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'long' }))

function Outcome({ recording }) {
  if (recording.mode === 'async') return <span className="outcome">Async</span>
  if (!recording.blockers) return <span className="outcome">No blocks</span>
  return <span className={`outcome ${severity(recording.longest_ms)}`}>{plural(recording.blockers, 'block')}</span>
}

export default function Recordings({ recordings, processes, currentId, error, onRetry }) {
  const [query, setQuery] = useState('')
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)
  const shown = (recordings ?? []).filter((r) => {
    const text = `${title(r)} ${r.pid} ${r.mode} ${dayLabel(r)}`.toLowerCase()
    return words.every((word) => text.includes(word))
  })

  return (
    <nav className="recordings" aria-labelledby="recordings-title">
      <h2 id="recordings-title">Recordings</h2>
      {error && <div className="error" role="alert"><p>{error}</p><button onClick={onRetry}>Reload list</button></div>}
      {!recordings && !error && <div className="skeleton" role="status" aria-label="Loading recordings" />}
      {recordings?.length === 0 && <p className="muted">Nothing recorded yet.</p>}
      {recordings?.length > 0 && <input type="search" aria-label="Filter recordings" placeholder="Filter by name, PID or day" value={query} onChange={(e) => setQuery(e.target.value)} />}
      {recordings?.length > 0 && shown.length === 0 && <p className="muted">No recording matches “{query}”.</p>}
      <ul>
        {shown.map((r, n) => (
          <li key={r.id}>
            {(n === 0 || day(r) !== day(shown[n - 1])) && <h3>{dayLabel(r)}</h3>}
            <a href={`#/recording/${r.id}`} aria-current={r.id === currentId ? 'page' : undefined}>
              <span className="name">{title(r)}</span>
              <Outcome recording={r} />
              <span className="muted">{new Date(r.created_at).toLocaleTimeString([], { timeStyle: 'short' })}, {r.duration} s{r.name && `, PID ${r.pid}`}{processes && (isRunning(r, processes) ? ', running' : ', closed')}</span>
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}
