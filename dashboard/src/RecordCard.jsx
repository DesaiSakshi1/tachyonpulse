import { useEffect, useState } from 'react'
import { api, fieldProblem } from './lib.js'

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

function NumberField({ label, name, problem, onCheck, onEdit, inputRef, ...input }) {
  return (
    <label>{label}
      <input
        ref={inputRef} className="mono" name={name} type="number" inputMode="numeric"
        aria-invalid={problem ? 'true' : undefined} aria-describedby={problem ? `${name}-problem` : undefined}
        onBlur={(event) => onCheck(name, event.target.value)} onInput={() => onEdit(name)} {...input}
      />
      {problem && <small id={`${name}-problem`} className="field-problem">{problem}</small>}
    </label>
  )
}

export default function RecordCard({ pidRef, onSaved, onLive }) {
  const [recording, setRecording] = useState(null) // { pid, duration, mode } while one is running
  const [error, setError] = useState('')
  const [problems, setProblems] = useState({}) // { pid: 'message', duration: 'message' }

  const check = (name, value) => setProblems((old) => ({ ...old, [name]: fieldProblem(name, value) }))
  const edit = (name) => setProblems((old) => ({ ...old, [name]: '' })) // typing clears the message until the next blur

  // Watching live needs only a PID: it runs until you stop it.
  function watch(event) {
    const form = event.target.form
    const problem = fieldProblem('pid', form.pid.value)
    setProblems((old) => ({ ...old, pid: problem, duration: '' }))
    if (problem) return form.pid.focus()
    onLive({ pid: Number(form.pid.value), mode: form.mode.value })
  }

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.target)
    const found = { pid: fieldProblem('pid', form.get('pid')), duration: fieldProblem('duration', form.get('duration')) }
    setProblems(found)
    if (found.pid || found.duration) {
      event.target.querySelector(`[name=${found.pid ? 'pid' : 'duration'}]`).focus()
      return
    }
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
    <form className="panel record" onSubmit={submit} aria-labelledby="record-title" noValidate>
      <h2 id="record-title">New recording</h2>
      <fieldset disabled={!!recording}>
        <div className="fields">
          <NumberField label="Process ID (PID)" name="pid" inputRef={pidRef} problem={problems.pid} onCheck={check} onEdit={edit} min="1" />
          <NumberField label="Seconds" name="duration" problem={problems.duration} onCheck={check} onEdit={edit} min="1" max="60" defaultValue="5" />
        </div>
        <div className="modes" role="radiogroup" aria-label="View">
          <label><input type="radio" name="mode" value="threads" defaultChecked /><span>Threads<small>Finds blockers</small></span></label>
          <label><input type="radio" name="mode" value="async" /><span>Async<small>Await chains</small></span></label>
        </div>
        <div className="actions">
          <button className="primary">{recording ? `Recording PID ${recording.pid}` : 'Record profile'}</button>
          <button type="button" className="quiet" onClick={watch}>Watch live</button>
        </div>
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
