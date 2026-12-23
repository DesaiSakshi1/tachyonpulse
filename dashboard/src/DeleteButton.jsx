import { useState } from 'react'

// Asks before deleting. `what` is the kind of thing: "recording" or "snapshot".
export default function DeleteButton({ what, name, onDelete }) {
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  if (!asking) return <button onClick={() => setAsking(true)}>Delete</button>

  async function remove() {
    setBusy(true)
    await onDelete()
    setBusy(false) // only matters when the delete failed and this page is still here
    setAsking(false)
  }
  return (
    <div className="ask" role="group" aria-label="Confirm delete">
      <span>Delete this {what} of {name} for good?</span>
      <button className="danger" disabled={busy} onClick={remove}>Delete {what}</button>
      <button autoFocus disabled={busy} onClick={() => setAsking(false)}>Keep</button>
    </div>
  )
}
