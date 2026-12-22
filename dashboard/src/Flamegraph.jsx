import { useEffect, useId, useRef, useState } from 'react'
import { select } from 'd3-selection'
import flamegraph from 'd3-flame-graph'
import Hologram from './Hologram.jsx'
import { isFunction, isThread, splitName, threadLabel } from './profile.js'
// The package does not export its CSS, so import the file by path.
import '../node_modules/d3-flame-graph/dist/d3-flamegraph.css'

const ROW = 27
const LAYERS = [1, 2, 3, 4] // live copies of the bars behind them, so the plates are thick when turned
const TONES = ['own', 'library', 'python', 'thread', 'plain', 'blocked', 'dim', 'worse', 'better', 'other']

// A bright top edge over a see-through body makes each bar look like a lit glass plate.
function Glass() {
  return (
    <svg className="sr-only" aria-hidden="true">
      <defs>
        {TONES.map((tone) => (
          <linearGradient key={tone} id={`glass-${tone}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={`var(--bar-${tone})`} /><stop offset="0.1" stopColor={`var(--bar-${tone})`} />
            <stop offset="0.1" stopColor={`var(--bar-${tone})`} stopOpacity="0.5" /><stop offset="1" stopColor={`var(--bar-${tone})`} stopOpacity="0.22" />
          </linearGradient>
        ))}
      </defs>
    </svg>
  )
}
const isFunctionBar = (d) => isFunction(d.data.name)

function barName(d) {
  if (d.data.name === 'all') return 'Total'
  return isThread(d.data.name) ? threadLabel(d.data) : splitName(d.data.name).func
}

// d3 draws inside the div by itself, so React only gives it the div and the data.
// `toneOf(bar)` returns the name of its colour, `term` marks matching functions,
// `selected` outlines a function, and a new `focus` ({name}) zooms to its widest bar.
export default function Flamegraph({ tree, toneOf, label, term = '', onSearch, selected, focus, onSelect, resetRef }) {
  const id = useId()
  const box = useRef(null)
  const chart = useRef(null)
  const latest = useRef({ term }) // read by d3 callbacks, which must not cause a redraw
  const turnBack = useRef(null)
  const [lock, setLock] = useState(null) // the bar under the pointer: {x, y, width, text, side}
  const byCode = useRef(false) // zooming from code must not count as a click

  useEffect(() => { latest.current = { term, onSearch, onSelect } })

  useEffect(() => {
    const element = box.current
    let width = 0
    // Labels are short, so each bar also carries its full name for the outline below.
    const tag = () => select(element).selectAll('g').attr('data-name', (d) => d.data.name)

    function draw() {
      chart.current?.destroy()
      width = element.clientWidth
      chart.current = flamegraph()
        .width(width)
        .cellHeight(ROW)
        .minFrameSize(2)
        .inverted(true)
        .transitionDuration(0) // appear at once; only zooming is animated
        .getName(barName)
        .setColorMapper((d) => `url(#glass-${latest.current.term && !d.highlight ? 'dim' : toneOf(d)})`)
        .setLabelHandler((d) => (label ? label(d) : `${isFunctionBar(d) ? d.data.name : barName(d)}\n${((100 * d.value) / tree.value).toFixed(1)}% of the time, ${d.value.toLocaleString()} samples`))
        .setSearchMatch((d, text) => !!text && isFunctionBar(d) && d.data.name.toLowerCase().includes(text.toLowerCase()))
        .setSearchHandler((_found, samples) => latest.current.onSearch?.((100 * samples) / tree.value))
        .onClick((d) => {
          tag()
          setLock(null) // the bars are about to move
          if (!byCode.current && isFunctionBar(d)) latest.current.onSelect?.(d.data.name)
        })
      select(element).datum(tree).call(chart.current)
      select(element).select('svg').attr('id', id)
      if (latest.current.term) chart.current.search(latest.current.term)
      // The library always grows new bars from 0 over 250 ms, which flickers on every live update. Skip to the end.
      select(element).selectAll('rect').interrupt().attr('width', (d, i, bars) => bars[i].parentNode.getAttribute('width'))
      tag()
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) chart.current.transitionDuration(200)
    }

    // The observer also reports once at the start, so it does the first drawing too.
    const observer = new ResizeObserver(() => {
      if (element.clientWidth !== width) draw()
    })
    observer.observe(element)
    if (resetRef) resetRef.current = () => { chart.current?.resetZoom(); turnBack.current?.() }
    return () => {
      observer.disconnect()
      chart.current?.destroy()
      chart.current = null
    }
  }, [id, tree, toneOf, label, resetRef])

  useEffect(() => { chart.current?.search(term) }, [term])

  useEffect(() => {
    if (!focus || !chart.current) return
    let widest = null
    select(box.current).datum().each((d) => { if (d.data.name === focus.name && (!widest || d.value > widest.value)) widest = d })
    if (!widest) return
    byCode.current = true
    chart.current.zoomTo(widest)
    byCode.current = false
  }, [focus])

  // Brackets snap onto the bar under the pointer, and a small readout says what it is.
  function aim(event) {
    const bar = event.type === 'pointermove' ? event.target.closest?.('g.frame') : null
    if (!bar) { setLock(null); return }
    const [x, y] = bar.getAttribute('transform').match(/-?[\d.]+/g).map(Number)
    const title = bar.querySelector('title')
    if (title) { // keep the text, but not the browser's own tooltip on top of the readout
      bar.dataset.text = title.textContent
      title.remove()
    }
    const { text } = bar.dataset
    setLock((old) => (old?.x === x && old.y === y && old.text === text ? old : { x, y, width: Number(bar.getAttribute('width')), text, side: x > bar.ownerSVGElement.clientWidth / 2 ? 'left' : undefined }))
  }

  const [first, ...more] = lock?.text.split('\n') ?? []
  return (
    <>
      {selected && <style>{`.flame g[data-name="${CSS.escape(selected)}"] rect { stroke: var(--text); stroke-width: 2; }`}</style>}
      <Glass />
      <Hologram className="flame-space" onHover={aim} resetRef={turnBack}>
        <div className="grid" aria-hidden="true" />
        {LAYERS.map((n) => <svg key={n} className="layer" aria-hidden="true" style={{ transform: `translateZ(${-6 * n}px)`, opacity: 0.6 - n * 0.1 }}><use href={`#${id}`} /></svg>)}
        <div ref={box} className="flame" role="group" aria-label="Flame graph. The Functions view lists the same data as a table." />
        {lock && (
          <div className="lock" aria-hidden="true" style={{ transform: `translate3d(${lock.x}px, ${lock.y}px, 26px)`, width: lock.width, height: ROW - 4 }}>
            <p data-side={lock.side}><strong>{first}</strong>{more.map((line) => <span key={line}>{line}</span>)}</p>
          </div>
        )}
      </Hologram>
    </>
  )
}
