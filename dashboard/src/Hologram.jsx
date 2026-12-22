import { useRef } from 'react'

const REST = { x: 9, y: 0 } // degrees. Nearly flat, so the text stays easy to read.
const limit = (value, most) => Math.max(-most, Math.min(most, value))

// A plane that floats in 3D. Drag turns it, the pointer tilts it a little, double-click or `resetRef` puts it back.
// Everything in it stays a normal element, so clicks, text and screen readers work as usual.
export default function Hologram({ children, className = '', rest = REST, resetRef, onHover }) {
  const plane = useRef(null)
  const turn = useRef({ ...rest })
  const drag = useRef(null) // where a press started, until it is released
  const moved = useRef(false) // a drag must not count as a click on a bar

  function show(x = 0, y = 0, speed = 180) {
    plane.current.style.transition = `transform ${speed}ms cubic-bezier(0.2, 0.8, 0.3, 1)`
    plane.current.style.transform = `rotateX(${turn.current.x + x}deg) rotateY(${turn.current.y + y}deg)`
  }

  function reset() {
    turn.current = { ...rest }
    show(0, 0, 500)
  }

  function move(event) {
    const start = drag.current
    if (start) {
      const dx = event.clientX - start.x
      const dy = event.clientY - start.y
      if (!moved.current && Math.hypot(dx, dy) > 6) {
        moved.current = true
        onHover?.({ type: 'drag' })
        event.currentTarget.setPointerCapture(event.pointerId)
      }
      if (!moved.current) return
      turn.current = { x: limit(start.turn.x - dy / 5, 50), y: limit(start.turn.y + dx / 5, 45) }
      show(0, 0, 60)
      return
    }
    onHover?.(event)
    if (event.pointerType !== 'mouse' || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const box = event.currentTarget.getBoundingClientRect()
    show(-3 * ((event.clientY - box.top) / box.height - 0.5), 4 * ((event.clientX - box.left) / box.width - 0.5))
  }

  function leave(event) {
    if (drag.current) return
    onHover?.(event)
    show(0, 0, 500)
  }

  return (
    <div
      className={`hologram ${className}`} ref={() => { if (resetRef) resetRef.current = reset }}
      onPointerDown={(e) => { if (e.button === 0) { moved.current = false; drag.current = { x: e.clientX, y: e.clientY, turn: turn.current } } }}
      onPointerMove={move} onPointerUp={() => { drag.current = null }} onPointerCancel={() => { drag.current = null }} onPointerLeave={leave}
      onClickCapture={(e) => { if (moved.current) { e.stopPropagation(); e.preventDefault(); moved.current = false } }} onDoubleClick={reset}
    >
      <div className="plane" ref={plane} style={{ transform: `rotateX(${rest.x}deg) rotateY(${rest.y}deg)` }}>{children}</div>
    </div>
  )
}
