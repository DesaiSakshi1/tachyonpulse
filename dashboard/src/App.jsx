import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './lib.js'
import ProfileList from './ProfileList.jsx'
import RecordCard from './RecordCard.jsx'
import Compare from './Compare.jsx'
import Live from './Live.jsx'
import Results, { ResultsSkeleton } from './Results.jsx'
import '@fontsource-variable/recursive/mono.css'
import './App.css'

function Welcome({ onStart }) {
  return (
    <div className="welcome">
      <h1>See what is slowing down a running Python app</h1>
      <p className="hint">Your app keeps running and needs no code changes.</p>
      <ol>
        <li>
          <h2>Find the process ID</h2>
          <p>In PowerShell, run <code>Get-Process python</code> and copy the number under Id. Inside your app, <code>os.getpid()</code> gives the same number.</p>
        </li>
        <li>
          <h2>Record for a few seconds</h2>
          <p>Enter the PID and press Record profile. Use your app while it records, so the slow part really happens.</p>
        </li>
        <li>
          <h2>Read the result</h2>
          <p>Start with the red blocks. Each one names the line that held everything else up.</p>
        </li>
      </ol>
      <button className="primary" onClick={onStart}>Start a recording</button>
    </div>
  )
}

export default function App() {
  const [profiles, setProfiles] = useState(null) // null = not loaded yet
  const [listError, setListError] = useState('')
  const [currentId, setCurrentId] = useState(null)
  const [profile, setProfile] = useState(null)
  const [error, setError] = useState('')
  const [compareWith, setCompareWith] = useState(null) // id of an older recording, or null
  const [live, setLive] = useState(null) // { pid, mode } while the live view is open
  const wanted = useRef(null) // the last profile asked for, so a slow older answer is ignored
  const pid = useRef(null)
  const main = useRef(null)

  const loadList = useCallback(() => api('/profiles').then(
    (list) => { setProfiles(list); setListError('') },
    (problem) => setListError(problem.message),
  ), [])

  useEffect(() => { loadList() }, [loadList])

  function show(id) {
    wanted.current = id
    setCurrentId(id)
    setProfile(null)
    setError('')
    setCompareWith(null)
    setLive(null)
  }

  async function open(id) {
    show(id)
    main.current.scrollTop = 0
    // On a small window the results are below the list, so bring them into view.
    if (matchMedia('(max-width: 900px)').matches) main.current.scrollIntoView()
    try {
      const loaded = await api(`/profiles/${id}`)
      if (wanted.current === id) setProfile(loaded)
    } catch (problem) {
      if (wanted.current === id) setError(problem.message)
    }
  }

  async function saved(id) {
    await loadList()
    await open(id)
  }

  async function remove(id) {
    try {
      await api(`/profiles/${id}`, { method: 'DELETE' })
    } catch (problem) {
      setListError(`Could not delete the recording. ${problem.message}`)
      return
    }
    if (wanted.current === id) show(null)
    await loadList()
  }

  function startRecording() {
    pid.current.scrollIntoView({ block: 'center' })
    pid.current.focus()
  }

  function watchLive(target) {
    show(null)
    setLive(target)
    if (matchMedia('(max-width: 900px)').matches) main.current.scrollIntoView()
  }

  let content = <Welcome onStart={startRecording} />
  if (live) {
    content = <Live key={`${live.pid}-${live.mode}`} pid={live.pid} mode={live.mode} onStop={() => setLive(null)} />
  } else if (error) {
    content = (
      <div className="error" role="alert">
        <strong>Could not open this profile</strong>
        <p>{error}</p>
        <button className="quiet" onClick={() => open(currentId)}>Try again</button>
      </div>
    )
  } else if (profile && compareWith) {
    content = <Compare key={`${compareWith}-${profile.id}`} before={compareWith} after={profile.id} onClose={() => setCompareWith(null)} />
  } else if (profile) {
    content = <Results key={profile.id} profile={profile} profiles={profiles} onCompare={setCompareWith} />
  } else if (currentId) {
    content = <ResultsSkeleton />
  }

  return (
    <div className="layout">
      <aside>
        <button className="brand" onClick={() => show(null)} title="Back to the start page">
          <svg viewBox="0 0 28 20" width="28" height="20" aria-hidden="true">
            <path d="M1 13h6l3-10 5 15 4-9 2 4h6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
          </svg>
          <span>TachyonPulse</span>
        </button>
        <RecordCard pidRef={pid} onSaved={saved} onLive={watchLive} />
        <ProfileList profiles={profiles} currentId={currentId} error={listError} onRetry={loadList} onOpen={open} onDelete={remove} />
      </aside>
      <main ref={main}>{content}</main>
    </div>
  )
}
