import { useEffect, useState } from 'react'

const OPEN = 'M14 4h6v6M20 4l-8 8M10 5H5a1 1 0 0 0-1 1v13a1 1 0 0 0 1 1h13a1 1 0 0 0 1-1v-5'
const CLOSE = 'M5 5l14 14M19 5L5 19'

// Shows the graph around the button on the whole screen. It stays on this page, and Esc closes it too.
export default function FullScreenButton() {
  const [open, setOpen] = useState(false)
  useEffect(() => {
    const update = () => setOpen(!!document.fullscreenElement)
    document.addEventListener('fullscreenchange', update)
    return () => document.removeEventListener('fullscreenchange', update)
  }, [])
  if (!document.fullscreenEnabled) return null // Safari on iPhone cannot do it

  function toggle(event) {
    const change = open ? document.exitFullscreen() : event.currentTarget.closest('section').requestFullscreen()
    change.catch(() => {}) // the browser said no: the graph simply stays on the page
  }

  return (
    <button className="full-screen" onClick={toggle}>
      <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={open ? CLOSE : OPEN} /></svg>
      {open ? 'Exit full screen' : 'Full screen'}
    </button>
  )
}
