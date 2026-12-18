import { useState } from 'react'
import { baseName, blockerKey, formatMs, SEVERITY, severity } from './lib.js'

// One spike per block: placed when it started, as wide and as tall as it lasted.
export default function Pulse({ blockers, seconds, onSelect }) {
  const blocks = [...blockers].sort((a, b) => a.start_ms - b.start_ms)
  const longest = Math.max(...blocks.map((b) => b.duration_ms))
  const [index, setIndex] = useState(() => blocks.findIndex((b) => b.duration_ms === longest))
  const current = blocks[index]
  const end = Math.max(seconds * 1000, ...blocks.map((b) => b.start_ms + b.duration_ms))
  const tickStep = Math.ceil(seconds / 6)
  const ticks = Array.from({ length: Math.floor(seconds / tickStep) + 1 }, (_, n) => n * tickStep)
  const top = longest * 1.12

  function select(next) {
    setIndex(next)
    onSelect(blockerKey(blocks[next]))
  }

  // Thin spikes are hard to hit, so the nearest one to the pointer is selected.
  function point(event) {
    const box = event.currentTarget.getBoundingClientRect()
    const time = ((event.clientX - box.left) / box.width) * end
    const distance = (b) => Math.max(b.start_ms - time, time - b.start_ms - b.duration_ms, 0)
    let nearest = 0
    blocks.forEach((b, n) => { if (distance(b) < distance(blocks[nearest])) nearest = n })
    select(nearest)
  }

  function key(event) {
    const last = blocks.length - 1
    const next = { ArrowRight: index + 1, ArrowUp: index + 1, ArrowLeft: index - 1, ArrowDown: index - 1, Home: 0, End: last }[event.key]
    if (next === undefined) return
    event.preventDefault()
    select(Math.min(last, Math.max(0, next)))
  }

  const place = `${current.coroutine}() at ${baseName(current.file)}:${current.line}`
  return (
    <>
      <p className="readout">
        <span className={`badge ${severity(current.duration_ms)}`}>{SEVERITY[severity(current.duration_ms)]}</span>
        <span className="mono"><strong>{formatMs(current.duration_ms)}</strong> in {place}</span>
        <span className="hint">started at <span className="mono">{(current.start_ms / 1000).toFixed(2)} s</span></span>
      </p>
      <div className="plot-area">
        <div
          className="plot" role="slider" tabIndex="0" aria-label="Blocks in time order"
          aria-valuemin="1" aria-valuemax={blocks.length} aria-valuenow={index + 1}
          aria-valuetext={`${formatMs(current.duration_ms)} in ${place}`}
          onPointerMove={point} onPointerDown={point} onKeyDown={key}
        >
          {top > 100 && <div className="limit" style={{ bottom: `${(100 * 100) / top}%` }}><span className="mono">100 ms</span></div>}
          {blocks.map((b, n) => (
            <span
              key={b.id} className={`spike ${severity(b.duration_ms)}`} data-current={n === index}
              style={{ left: `${(100 * b.start_ms) / end}%`, width: `${(100 * b.duration_ms) / end}%`, height: `${(100 * b.duration_ms) / top}%` }}
            />
          ))}
        </div>
        <div className="ticks mono" aria-hidden="true">
          {ticks.map((t) => <span key={t} style={{ left: `${(100 * t * 1000) / end}%` }}>{t} s</span>)}
        </div>
      </div>
    </>
  )
}
