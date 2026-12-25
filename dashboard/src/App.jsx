import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import Compare from './Compare.jsx'
import Health from './Health.jsx'
import Home from './Home.jsx'
import { api, parseRoute } from './lib.js'
import Live from './Live.jsx'
import RecordBar from './RecordBar.jsx'
import Recording from './Recording.jsx'
import Recordings from './Recordings.jsx'
import Snapshot from './Snapshot.jsx'
import useProcesses from './useProcesses.js'
import '@fontsource-variable/ibm-plex-sans/wght.css'
import '@fontsource/chakra-petch/500.css'
import '@fontsource/chakra-petch/600.css'
import '@fontsource/ibm-plex-mono/400.css'
import '@fontsource/ibm-plex-mono/600.css'
import './App.css'

function onHashChange(changed) {
  addEventListener('hashchange', changed)
  return () => removeEventListener('hashchange', changed)
}

// Loads one recording. It is remounted for each id, so a slow old answer can never land on a new page.
function OpenRecording({ id, recordings, onDelete }) {
  const [recording, setRecording] = useState(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let wanted = true
    api(`/profiles/${id}`).then(
      (loaded) => { if (wanted) { setRecording(loaded); setError('') } },
      (problem) => { if (wanted) setError(problem.message) },
    )
    return () => { wanted = false }
  }, [id, attempt])

  if (error) return <div className="error" role="alert"><strong>Could not open this recording</strong><p>{error}</p><button onClick={() => setAttempt(attempt + 1)}>Try again</button></div>
  if (!recording) return <div className="skeleton tall" role="status" aria-label="Opening the recording" />
  return <Recording recording={recording} recordings={recordings} onDelete={onDelete} />
}

export default function App() {
  const hash = useSyncExternalStore(onHashChange, () => location.hash)
  const route = parseRoute(hash)
  const processes = useProcesses()
  const [recordings, setRecordings] = useState(null) // null = not loaded yet
  const [snapshots, setSnapshots] = useState([])
  const [listError, setListError] = useState('')
  const [target, setTarget] = useState({ pid: '', mode: 'threads', duration: 5 })
  const [recording, setRecording] = useState(null) // the request while one is running
  const [problem, setProblem] = useState(null) // { heading, text, hash }, shown only on the page where it happened
  const main = useRef(null)

  const loadList = useCallback(() => api('/profiles').then(
    (list) => { setRecordings(list); setListError('') },
    (error) => setListError(error.message),
  ), [])

  const loadSnapshots = useCallback(() => api('/snapshots').then(setSnapshots, () => {}), []) // the recordings list already reports a lost server

  useEffect(() => { loadList(); loadSnapshots() }, [loadList, loadSnapshots])
  useEffect(() => { main.current.scrollTop = 0; scrollTo(0, 0) }, [hash]) // on a phone the whole page scrolls

  async function record(request) {
    setTarget(request)
    setRecording(request)
    setProblem(null)
    try {
      const { id } = await api('/profiles', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(request) })
      await loadList()
      location.hash = `#/recording/${id}`
    } catch (error) {
      setProblem({ heading: 'Recording failed', text: error.message, hash: location.hash, hint: 'Check that the app is still running and uses the same Python version as TachyonPulse.' })
    } finally {
      setRecording(null)
    }
  }

  function watch(request) {
    setTarget(request)
    setProblem(null)
    location.hash = `#/live/${request.pid}/${request.mode === 'exact' ? 'threads' : request.mode}` // the live view does not enter the app
  }

  async function remove(what, id) {
    try {
      await api(`/${what}s/${id}`, { method: 'DELETE' })
      await (what === 'profile' ? loadList() : loadSnapshots())
      location.hash = '#/'
    } catch (error) {
      setProblem({ heading: `Could not delete the ${what === 'profile' ? 'recording' : 'snapshot'}`, text: error.message, hash: location.hash })
    }
  }

  return (
    <div className="layout" data-view={route.view}>
      <header className="top">
        <a className="brand" href="#/">
          <svg viewBox="0 0 28 20" width="25" height="18" aria-hidden="true"><path d="M1 13h6l3-10 5 15 4-9 2 4h6" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinejoin="round" strokeLinecap="round" /></svg>
          TachyonPulse
        </a>
        <RecordBar processes={processes} target={target} onTarget={(change) => setTarget((old) => ({ ...old, ...change }))} recording={recording} onRecord={record} onLive={watch} />
      </header>
      <Recordings recordings={recordings} currentId={route.view === 'recording' ? route.id : route.after} error={listError} onRetry={loadList} />
      <main ref={main}>
        {problem?.hash === hash && <div className="error" role="alert"><strong>{problem.heading}</strong><p>{problem.text}</p>{problem.hint && <p>{problem.hint}</p>}<button onClick={() => setProblem(null)}>Dismiss</button></div>}
        {route.view !== 'home' && <a className="all-link" href="#/">All recordings</a>}
        {route.view === 'home' && <Home latest={recordings?.find((r) => r.blockers > 0) ?? recordings?.find((r) => r.mode === 'threads')} snapshots={snapshots} processes={processes} busy={!!recording} target={target} onRecord={record} onLive={watch} />}
        {route.view === 'recording' && <OpenRecording key={hash} id={route.id} recordings={recordings} onDelete={(id) => remove('profile', id)} />}
        {route.view === 'health' && <Health key={hash} pid={route.id} app={processes?.find((p) => p.pid === route.id)} onSnapshot={loadSnapshots} />}
        {route.view === 'snapshot' && <Snapshot key={hash} id={route.id} onDelete={(id) => remove('snapshot', id)} />}
        {route.view === 'compare' && <Compare key={hash} before={route.before} after={route.after} />}
        {route.view === 'live' && <Live key={hash} pid={route.pid} name={processes?.find((p) => p.pid === route.pid)?.name} mode={route.mode} />}
      </main>
    </div>
  )
}
