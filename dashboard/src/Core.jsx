import { useEffect, useMemo, useState } from 'react'
import Hologram from './Hologram.jsx'
import { api, blockerName, groupBlockers, title, when } from './lib.js'
import { loopThread, onlyOwn, rings, scope } from './profile.js'

const REST = { x: 52, y: 0 }
const INNER = 62
const THICK = 24

function arc({ from, to }, depth) {
  const gap = 0.012
  const start = from * 2 * Math.PI + gap
  const end = Math.max(start + 0.01, to * 2 * Math.PI - gap)
  const [a, b] = [INNER + depth * (THICK + 5), INNER + depth * (THICK + 5) + THICK]
  const at = (r, angle) => `${(r * Math.sin(angle)).toFixed(2)} ${(-r * Math.cos(angle)).toFixed(2)}`
  const large = end - start > Math.PI ? 1 : 0
  return `M${at(a, start)}A${a} ${a} 0 ${large} 1 ${at(a, end)}L${at(b, end)}A${b} ${b} 0 ${large} 0 ${at(b, start)}Z`
}

// A recording as a flame graph bent into rings: the same data, one level of calls per ring.
export default function Core({ latest }) {
  const [recording, setRecording] = useState(null)
  useEffect(() => {
    let wanted = true
    api(`/profiles/${latest.id}`).then((r) => wanted && setRecording(r), () => {}) // only a preview; the list still opens it
    return () => { wanted = false }
  }, [latest.id])

  const levels = useMemo(() => {
    if (!recording) return []
    const work = scope(recording.tree, loopThread(recording.tree) ?? '', true)
    return rings(Object.values(recording.kinds).includes('own') ? onlyOwn(work, recording.kinds) : work).slice(0, 6)
  }, [recording])
  if (!levels.length) return null

  const size = INNER + levels.length * (THICK + 5) + 6
  const blocking = new Set(groupBlockers(recording.blockers).map(blockerName))
  const tone = (name) => (blocking.has(name) ? 'blocked' : recording.kinds[name] ?? 'thread')
  return (
    <figure className="core">
      <Hologram rest={REST}>
        <div className="spin" aria-hidden="true">
          {levels.map((level, depth) => (
            <svg key={depth} viewBox={`${-size} ${-size} ${2 * size} ${2 * size}`} style={{ '--z': `${depth * 24}px`, '--n': depth }}>
              {level.map((part, n) => <path key={n} d={arc(part, depth)} data-tone={tone(part.name)} />)}
            </svg>
          ))}
        </div>
      </Hologram>
      {latest.blockers > 0 && <p className="core-count"><strong>{latest.blockers}</strong>{latest.blockers === 1 ? 'block' : 'blocks'}</p>}
      <figcaption>
        <a href={`#/recording/${latest.id}`}>{latest.blockers ? 'Open the last recording with blocks' : 'Open the last recording'}</a>
        <span className="muted">{title(latest)}, {when(latest)}. Each ring is one level of calls. Drag to turn it.</span>
      </figcaption>
    </figure>
  )
}
