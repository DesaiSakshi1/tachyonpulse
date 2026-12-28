import { useState } from 'react'
import ChartSwitch from './ChartSwitch.jsx'
import FullScreenButton from './FullScreenButton.jsx'
import { baseName, blockerKey, formatMs, scale, severity } from './lib.js'
import { useChart } from './useChart.js'

// One light or one bar per block: further right is later, higher is longer. The nearest one is picked.
export default function Timeline({ blockers, seconds, current, onPick }) {
  const blocks = [...blockers].sort((a, b) => a.start_ms - b.start_ms)
  const longest = Math.max(...blocks.map((b) => b.duration_ms))
  const [index, setIndex] = useState(() => blocks.findIndex((b) => b.duration_ms === longest))
  const end = Math.max(seconds * 1000, ...blocks.map((b) => b.start_ms + b.duration_ms))
  const step = Math.ceil(seconds / 6)
  const ticks = Array.from({ length: Math.floor(seconds / step) + 1 }, (_, n) => n * step)
  const [chart, setChart] = useChart()
  const bars = chart === 'bars'
  const levels = scale(longest)
  const top = bars ? levels.at(-1) : longest * 1.2
  const here = blocks[index]
  const place = `${here.coroutine}() at ${baseName(here.file)}:${here.line}`
  const left = (b) => (100 * b.start_ms) / end
  const height = (b) => (100 * b.duration_ms) / top

  function nearest(event) {
    const box = event.currentTarget.getBoundingClientRect()
    const x = event.clientX - box.left
    const y = box.bottom - event.clientY
    const distance = (b) => Math.hypot((left(b) / 100) * box.width - x, bars ? 0 : (height(b) / 100) * box.height - y)
    return blocks.reduce((best, b, n) => (distance(b) < distance(blocks[best]) ? n : best), 0)
  }

  function key(event) {
    const last = blocks.length - 1
    const pick = event.key === 'Enter' || event.key === ' '
    const next = { ArrowRight: index + 1, ArrowUp: index + 1, ArrowLeft: index - 1, ArrowDown: index - 1, Home: 0, End: last }[event.key]
    if (!pick && next === undefined) return
    event.preventDefault()
    if (pick) onPick(blockerKey(here))
    else setIndex(Math.min(last, Math.max(0, next)))
  }

  return (
    <section className="timeline" data-chart={chart} aria-labelledby="timeline-title">
      <div className="timeline-head">
        <h2 id="timeline-title">When the event loop was blocked</h2>
        <p className="mono"><strong>{formatMs(here.duration_ms)}</strong> in {place}, at {(here.start_ms / 1000).toFixed(2)} s</p>
        <ChartSwitch chart={chart} onChange={setChart} />
        <FullScreenButton />
      </div>
      <div
        className="plot" role="slider" tabIndex="0" aria-label="Blocks in time order" aria-valuemin="1" aria-valuemax={blocks.length}
        aria-valuenow={index + 1} aria-valuetext={`${formatMs(here.duration_ms)} in ${place}`}
        onPointerMove={(e) => setIndex(nearest(e))} onClick={(e) => onPick(blockerKey(blocks[nearest(e)]))} onKeyDown={key}
      >
        {top > 100 && <span className="limit mono" style={{ bottom: `${10000 / top}%` }}>100 ms</span>}
        {bars && levels.map((ms) => <span key={ms} className="level mono" style={{ bottom: `${(100 * ms) / top}%` }}>{formatMs(ms)}</span>)}
        {!bars && <span className="cross across" style={{ bottom: `${height(here)}%` }} />}
        {!bars && <span className="cross down" style={{ left: `${left(here)}%` }} />}
        {blocks.map((b, n) => (
          <span
            key={b.id} className={`${bars ? 'bar' : 'light'} ${severity(b.duration_ms)}`} data-here={n === index || undefined} data-off={(current && blockerKey(b) !== current) || undefined}
            style={{ left: `${left(b)}%`, height: `${height(b)}%`, width: bars ? `${(100 * b.duration_ms) / end}%` : undefined }}
          />
        ))}
      </div>
      <div className="ticks mono" aria-hidden="true">{ticks.map((t) => <span key={t} style={{ left: `${(100000 * t) / end}%` }}>{t} s</span>)}</div>
      <p className="muted strip-note">{bars ? 'Each bar is one block. A taller bar means it was blocked for longer.' : 'Higher means it was blocked for longer.'} <span className="on-page">Click a {bars ? 'bar' : 'light'} to see its line of code.</span></p>
    </section>
  )
}
