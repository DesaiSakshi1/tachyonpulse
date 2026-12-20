import { useEffect, useState } from 'react'
import Flamegraph from './Flamegraph.jsx'
import { liveUrl, plural } from './lib.js'
import { Stat, TopFunctions } from './Results.jsx'

const plain = () => 'var(--flame-other)' // a live window has no blocker check, so every bar is one colour

// Shows the newest 2-second window from the server until Stop is pressed or the app exits.
export default function Live({ pid, mode, onStop }) {
  const [latest, setLatest] = useState(null) // the newest message from the server
  const [ended, setEnded] = useState('') // why the stream stopped, if it did

  useEffect(() => {
    const socket = new WebSocket(liveUrl(location, pid, mode))
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data)
      if (message.error) setEnded(message.error)
      else setLatest(message)
    }
    socket.onclose = (event) => {
      if (event.code !== 1000) setEnded((old) => old || "Lost the connection to the TachyonPulse server. Check that it is still running.")
    }
    return () => socket.close()
  }, [pid, mode])

  const busiest = latest?.top[0]
  return (
    <article className="results">
      <header className="live-head">
        <div>
          <h1>Live: PID <span className="mono">{pid}</span></h1>
          <p className="hint" role="status">
            {ended ? 'Stopped.' : latest ? `${mode === 'threads' ? 'Threads' : 'Async'} view, updated every 2 s. Window ${latest.window}.` : 'Recording the first 2 seconds…'}
          </p>
        </div>
        <button className="quiet" onClick={onStop}>{ended ? 'Close' : 'Stop watching'}</button>
      </header>
      {ended && (
        <div className="error" role="alert">
          <strong>The live view stopped</strong>
          <p>{ended}</p>
        </div>
      )}
      {latest && (
        <>
          <dl className="stats">
            <Stat label="Samples, last 2 seconds" value={latest.samples.toLocaleString()} detail="About 1,000 a second from each busy thread" />
            <Stat label="Since you started" value={latest.total_samples.toLocaleString()} detail={`over ${plural(latest.window, 'window')}`} />
            <Stat label="Busiest now" value={busiest ? `${busiest.self_pct.toFixed(0)}%` : '0%'} detail={busiest?.function ?? 'The app was idle'} />
          </dl>
          <section className="panel">
            <h2>Where the time went, last 2 seconds</h2>
            <Flamegraph tree={latest.tree} colorOf={plain} />
          </section>
          <section className="panel">
            <h2>Busiest functions now</h2>
            <TopFunctions rows={latest.top} />
          </section>
        </>
      )}
      {!latest && !ended && <div className="skeleton chart-size" aria-hidden="true" />}
    </article>
  )
}
