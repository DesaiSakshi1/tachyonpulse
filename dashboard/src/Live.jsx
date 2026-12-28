import { useEffect, useMemo, useState } from 'react'
import ChartSwitch from './ChartSwitch.jsx'
import FullScreenButton from './FullScreenButton.jsx'
import { formatMs, groupBlockers, severity, socketUrl } from './lib.js'
import { loopBusy } from './profile.js'
import { useChart } from './useChart.js'
import Workspace from './Workspace.jsx'

const KEEP = 60 // windows, about 2 minutes

// Shows 2-second windows as the server sends them. Picking an older window pauses on it.
export default function Live({ pid, name, mode }) {
  const [windows, setWindows] = useState([])
  const [paused, setPaused] = useState(null) // the window to stay on, or null to follow the newest
  const [ended, setEnded] = useState('') // why the stream stopped, if it did
  const [block, setBlock] = useState(null)
  const [chart, setChart] = useChart()
  const bars = chart === 'bars'

  useEffect(() => {
    const socket = new WebSocket(socketUrl(location, 'live', { pid, mode }))
    socket.onmessage = (event) => {
      const message = JSON.parse(event.data)
      if (message.error) {
        setEnded(message.error)
        return
      }
      const worst = Math.max(0, ...message.blockers.map((b) => b.duration_ms))
      setWindows((old) => [...old, { ...message, worst, busy: loopBusy(message.tree) }].slice(-KEEP))
    }
    socket.onclose = (event) => {
      if (event.code !== 1000) setEnded((old) => old || 'Lost the connection to the TachyonPulse server. Check that it is still running.')
    }
    return () => socket.close()
  }, [pid, mode])

  const shown = paused ?? windows.at(-1) // the window itself is kept, so it stays when it scrolls out of the strip
  const rows = useMemo(() => groupBlockers(shown?.blockers ?? []), [shown])

  const line = windows.map((w, n) => `${n + 0.5} ${100 - (w.busy ?? 0)}`)

  let finding = null
  if (shown && rows.length) finding = <><strong className={severity(shown.worst)}>{rows[0].coroutine}() blocked the event loop for up to {formatMs(shown.worst)}</strong></>
  else if (shown) finding = <strong>{mode === 'async' ? 'Tasks and what they await' : 'Nothing is blocking the event loop'}</strong>

  return (
    <article>
      <header className="page-head">
        <div>
          <h1>{name || `PID ${pid}`}</h1>
          <p className="muted">{name && `PID ${pid}. `}{mode === 'async' ? 'Async' : 'Threads'} view{mode === 'light' && ', light'}, a new picture every 2 seconds.</p>
        </div>
        <div className="head-actions">
          {shown && !paused && !ended && <button onClick={() => setPaused(shown)}>Pause</button>}
          {paused && <button className="primary" onClick={() => setPaused(null)}>{ended ? 'Show the last one' : 'Follow live'}</button>}
          <a className="button" href="#/">{ended ? 'Close' : 'Stop watching'}</a>
        </div>
      </header>
      {ended && <div className="error spaced" role="alert"><strong>The live view stopped</strong><p>{ended}</p></div>}
      {!shown && !ended && <div className="skeleton tall" role="status">Recording the first 2 seconds…</div>}
      {shown && (
        <>
          <p className="finding" role="status">{finding}{paused ? `, in window ${shown.window}. Paused.` : ' in the last 2 seconds.'}</p>
          {windows.some((w) => w.busy !== null) && (
            <section className="timeline" data-chart={chart} aria-labelledby="live-title">
              <div className="timeline-head">
                <h2 id="live-title">How busy the event loop was</h2>
                <p className="mono"><strong>{(shown.busy ?? 0).toFixed(0)}%</strong> in window {shown.window}</p>
                <ChartSwitch chart={chart} onChange={setChart} />
                <FullScreenButton />
              </div>
              <div className="strip">
                {bars && [0, 50, 100].map((busy) => <i key={busy} className="level mono" style={{ bottom: `${busy}%` }}>{busy}%</i>)}
                {!bars && <svg viewBox={`0 0 ${KEEP} 100`} preserveAspectRatio="none" aria-hidden="true">
                  <defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="var(--accent)" stopOpacity="0.5" /><stop offset="1" stopColor="var(--accent)" stopOpacity="0.02" /></linearGradient></defs>
                  <path className="area" d={`M0.5 100L${line.join('L')}L${windows.length - 0.5} 100Z`} fill="url(#area)" />
                  <path className="edge" d={`M${line.join('L')}`} />
                </svg>}
                {windows.map((w) => (
                  <button
                    key={w.window} className={w.worst ? severity(w.worst) : ''} aria-pressed={w.window === shown.window}
                    aria-label={`Window ${w.window}: ${(w.busy ?? 0).toFixed(0)}% busy${w.worst ? `, blocked for up to ${formatMs(w.worst)}` : ''}`} onClick={() => setPaused(w)}
                  >
                    <span style={{ [bars ? 'height' : 'bottom']: `${w.busy ?? 0}%` }} />
                  </button>
                ))}
              </div>
              <p className="muted strip-note">One {bars ? 'bar' : 'point'} for every 2 seconds. Red and amber {bars ? 'bars' : 'points'} had a block. <span className="on-page">Click one to look at it.</span></p>
            </section>
          )}
          <Workspace tree={shown.tree} kinds={shown.kinds} rows={rows} mode={mode} block={block} onBlock={setBlock} />
        </>
      )}
    </article>
  )
}
