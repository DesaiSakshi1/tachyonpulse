import { useEffect, useState } from 'react'
import { fieldProblem } from './lib.js'

// The API answers only when the recording is finished, so the countdown runs on our own clock.
function useElapsed(running) {
  const [elapsed, setElapsed] = useState(0)
  useEffect(() => {
    if (!running) return undefined
    const start = Date.now()
    const timer = setInterval(() => setElapsed((Date.now() - start) / 1000), 100)
    return () => { clearInterval(timer); setElapsed(0) }
  }, [running])
  return elapsed
}

export default function RecordBar({ processes, target, onTarget, recording, onRecord, onLive }) {
  const [typing, setTyping] = useState(false) // a PID typed by hand, for apps the list cannot see
  const [problem, setProblem] = useState('')
  const elapsed = useElapsed(!!recording)
  const left = recording ? Math.ceil(recording.duration - elapsed) : 0
  const known = processes?.some((p) => p.pid === Number(target.pid))
  const manual = typing || (target.pid !== '' && processes && !known)

  function start(action) {
    const found = fieldProblem('pid', String(target.pid))
    setProblem(found)
    if (!found) action({ pid: Number(target.pid), mode: target.mode, duration: target.duration })
  }

  function choose(value) {
    setProblem('')
    setTyping(value === 'manual')
    onTarget({ pid: value === 'manual' ? '' : value })
  }

  return (
    <form className="record-bar" aria-label="New recording" onSubmit={(e) => { e.preventDefault(); start(onRecord) }} noValidate>
      <fieldset disabled={!!recording}>
        <label className="app-field">
          <span>App</span>
          <select value={manual ? 'manual' : target.pid} onChange={(e) => choose(e.target.value)} aria-invalid={!!problem && !manual} aria-describedby={problem ? 'pid-problem' : undefined}>
            <option value="" disabled>Choose a running Python app</option>
            {processes?.map((p) => <option key={p.pid} value={p.pid}>{p.name} (PID {p.pid})</option>)}
            <option value="manual">Enter a PID…</option>
          </select>
        </label>
        {manual && (
          <label className="pid-field">
            <span>PID</span>
            <input
              className="mono" type="number" inputMode="numeric" min="1" autoFocus={typing} value={target.pid}
              aria-invalid={!!problem} aria-describedby={problem ? 'pid-problem' : undefined}
              onChange={(e) => { setTyping(true); setProblem(''); onTarget({ pid: e.target.value }) }}
              onBlur={(e) => setProblem(fieldProblem('pid', e.target.value))}
            />
          </label>
        )}
        <label>
          <span>View</span>
          <select value={target.mode} onChange={(e) => onTarget({ mode: e.target.value })}>
            <option value="threads">Threads, finds blockers</option>
            <option value="light">Threads, light for live apps</option>
            <option value="exact">Threads, exact block times</option>
            <option value="async">Async, shows await chains</option>
          </select>
        </label>
        <label>
          <span>Length</span>
          <select value={target.duration} onChange={(e) => onTarget({ duration: Number(e.target.value) })}>
            {[2, 5, 10, 30, 60].map((s) => <option key={s} value={s}>{s} s</option>)}
          </select>
        </label>
        <button className="primary">{recording ? (left > 0 ? `Recording, ${left} s left` : 'Analysing…') : 'Record'}</button>
        <button type="button" onClick={() => start(onLive)}>Watch live</button>
      </fieldset>
      {target.mode === 'light' && <p className="mode-note">Takes 100 samples a second instead of 1000, so the app slows down less. Blocks shorter than 40 ms can be missed.</p>}
      {target.mode === 'exact' && <p className="mode-note">Exact times come from a small probe that runs inside the app while it records, then removes itself. The other views only look from outside.</p>}
      {problem && <p id="pid-problem" className="field-problem" role="alert">{manual ? problem : 'Choose an app to record first.'}</p>}
      {recording && (
        <div className="progress" role="progressbar" aria-label="Recording" aria-valuemin="0" aria-valuemax={recording.duration} aria-valuenow={Math.min(recording.duration, Math.round(elapsed))}>
          <span style={{ transform: `scaleX(${Math.min(1, elapsed / recording.duration)})` }} />
        </div>
      )}
    </form>
  )
}
