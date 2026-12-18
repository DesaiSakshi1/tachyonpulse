import { useEffect, useState } from 'react'
import { api } from './lib.js'

// The API answers only when the recording is finished, so the countdown runs on our own clock.
function Progress({ seconds }) {
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    const start = Date.now()
    const timer = setInterval(() => setElapsed((Date.now() - start) / 1000), 100)
    return () => clearInterval(timer)
  }, [])

  const left = Math.ceil(seconds - elapsed)
  const percent = Math.min(100, (100 * elapsed) / seconds)
  return (
    <div className="progress">
      <p>
        <span>{left > 0 ? 'Recording' : 'Finding blocks and saving'}</span>
        {left > 0 && <span className="mono">{left} s left</span>}
      </p>
      <div
        className={left > 0 ? 'bar' : 'bar finishing'}
        role="progressbar" aria-label="Recording progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.round(percent)}
      >
        <span style={{ transform: `scaleX(${percent / 100})` }} />
      </div>
    </div>
  )
}

export default function RecordCard({ pidRef, onSaved }) {
  const [recording, setRecording] = useState(null) // { pid, duration, mode } while one is running
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.target)
    const request = { pid: Number(form.get('pid')), duration: Number(form.get('duration')), mode: form.get('mode') }
    setRecording(request)
    setError('')
    try {
      const { id } = await api('/profiles', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request),
      })
      await onSaved(id)
    } catch (problem) {
      setError(problem.message)
    } finally {
      setRecording(null)
    }
  }

  return (
    <form className="panel record" onSubmit={submit} aria-labelledby="record-title">
      <h2 id="record-title">New recording</h2>
      <fieldset disabled={!!recording}>
        <div className="fields">
          <label>Process ID (PID)
            <input ref={pidRef} className="mono" name="pid" type="number" min="1" placeholder="12345" required />
          </label>
          <label>Seconds
            <input className="mono" name="duration" type="number" min="1" max="60" defaultValue="5" required />
          </label>
        </div>
        <div className="modes" role="radiogroup" aria-label="View">
          <label><input type="radio" name="mode" value="threads" defaultChecked /><span>Threads<small>Finds blockers</small></span></label>
          <label><input type="radio" name="mode" value="async" /><span>Async<small>Await chains</small></span></label>
        </div>
        <button className="primary">{recording ? `Recording PID ${recording.pid}` : 'Record profile'}</button>
      </fieldset>
      {recording && <Progress seconds={recording.duration} />}
      {error && (
        <div className="error" role="alert">
          <strong>Recording failed</strong>
          <p>{error}</p>
          <p>Check that the PID is right, the app is still running, and it uses the same Python version as TachyonPulse.</p>
        </div>
      )}
    </form>
  )
}
