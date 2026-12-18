import { useRef, useState } from 'react'
import { plural, severity } from './lib.js'

const MODE = { threads: 'Threads', async: 'Async' }
const when = (p) => new Date(p.created_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })

function Badge({ profile }) {
  if (profile.mode === 'async') return <span className="badge">Not checked</span>
  if (!profile.blockers) return <span className="badge low">No blocks</span>
  return <span className={`badge ${severity(profile.longest_ms)}`}>{plural(profile.blockers, 'block')}</span>
}

function ProfileCard({ profile, current, onOpen, onDelete }) {
  const [asking, setAsking] = useState(false)
  const [kept, setKept] = useState(false) // after "Keep", keyboard focus goes back to the bin button
  const [busy, setBusy] = useState(false)

  async function remove() {
    setBusy(true)
    await onDelete(profile.id)
    setBusy(false) // only matters when the delete failed and the card is still here
    setAsking(false)
  }

  if (asking) {
    return (
      <li className="card asking">
        <p>Delete the recording of PID <span className="mono">{profile.pid}</span>? This can't be undone.</p>
        <div className="actions">
          <button className="danger" disabled={busy} onClick={remove}>Delete recording</button>
          <button className="quiet" autoFocus disabled={busy} onClick={() => { setAsking(false); setKept(true) }}>Keep</button>
        </div>
      </li>
    )
  }
  return (
    <li className="card">
      <button className="open" aria-current={current} onClick={() => onOpen(profile.id)}>
        <span className="line"><strong className="mono">PID {profile.pid}</strong><Badge profile={profile} /></span>
        <span className="line meta">
          <span>{MODE[profile.mode]}, <span className="mono">{profile.duration} s</span></span>
          <time dateTime={profile.created_at}>{when(profile)}</time>
        </span>
      </button>
      <button className="delete" autoFocus={kept} aria-label={`Delete recording ${profile.id} of PID ${profile.pid}`} title="Delete" onClick={() => setAsking(true)}>
        <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
          <path d="M3 4.5h10M6.5 4.5v-2h3v2M4.5 4.5l.5 9h6l.5-9" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    </li>
  )
}

export default function ProfileList({ profiles, currentId, error, onRetry, onOpen, onDelete }) {
  const [query, setQuery] = useState('')
  const heading = useRef(null)

  async function remove(id) {
    await onDelete(id)
    heading.current.focus() // the card that had the focus is gone
  }

  const words = query.toLowerCase().split(/\s+/).filter(Boolean)
  const shown = profiles?.filter((p) => {
    const text = `pid ${p.pid} ${p.mode} ${when(p)}`.toLowerCase()
    return words.every((word) => text.includes(word))
  })

  return (
    <section className="saved" aria-labelledby="saved-title">
      <h2 id="saved-title" ref={heading} tabIndex="-1">Saved profiles {profiles?.length > 0 && <span className="count">{profiles.length}</span>}</h2>
      {error && (
        <div className="error" role="alert">
          <p>{error}</p>
          <button className="quiet" onClick={onRetry}>Reload list</button>
        </div>
      )}
      {!profiles && !error && (
        <div className="skeletons" role="status" aria-label="Loading saved profiles">
          {[1, 2, 3].map((n) => <div key={n} className="skeleton card-size" />)}
        </div>
      )}
      {profiles?.length === 0 && <p className="hint">Your recordings will be kept here.</p>}
      {profiles?.length > 0 && (
        <>
          <input type="search" aria-label="Search saved profiles" placeholder="Search PID, mode or date" value={query} onChange={(e) => setQuery(e.target.value)} />
          {shown.length === 0 && <p className="hint">No profile matches “{query}”.</p>}
          <ul>
            {shown.map((p) => <ProfileCard key={p.id} profile={p} current={p.id === currentId} onOpen={onOpen} onDelete={remove} />)}
          </ul>
        </>
      )}
    </section>
  )
}
