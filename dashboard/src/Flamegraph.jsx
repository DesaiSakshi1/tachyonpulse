import { useEffect, useRef } from 'react'
import { select } from 'd3-selection'
import flamegraph from 'd3-flame-graph'
// The package does not export its CSS, so import the file by path.
import '../node_modules/d3-flame-graph/dist/d3-flamegraph.css'

// d3 draws inside the div by itself, so React only gives it the div and the data.
// `blocked` maps a bar name to its severity, so a blocker has the same hue here as in the table.
export default function Flamegraph({ tree, blocked }) {
  const box = useRef(null)
  const chart = useRef(null)

  useEffect(() => {
    const element = box.current
    let width = 0

    function draw() {
      chart.current?.destroy()
      width = element.clientWidth
      chart.current = flamegraph()
        .width(width)
        .cellHeight(22)
        .minFrameSize(2)
        .inverted(true)
        .transitionDuration(0) // appear at once; only zooming is animated
        .setColorMapper((d) => `var(--flame-${blocked.get(d.data.name) ?? 'other'})`)
        .setLabelHandler((d) => {
          const percent = ((100 * d.value) / tree.value).toFixed(1)
          return `${d.data.name}: ${d.value} samples (${percent}%)`
        })
      select(element).datum(tree).call(chart.current)
      if (!matchMedia('(prefers-reduced-motion: reduce)').matches) chart.current.transitionDuration(250)
    }

    // The observer also reports once at the start, so it does the first drawing too.
    const observer = new ResizeObserver(() => {
      if (element.clientWidth !== width) draw()
    })
    observer.observe(element)
    return () => {
      observer.disconnect()
      chart.current?.destroy()
      chart.current = null
    }
  }, [tree, blocked])

  return (
    <>
      <div className="flame-tools">
        <p className="hint">Wider means more time, including waiting. Click a bar to zoom in.</p>
        <button className="quiet" onClick={() => chart.current?.resetZoom()}>Reset zoom</button>
      </div>
      <div ref={box} className="flame" role="group" aria-label="Flame chart. The busiest functions are listed as text in the table below." />
    </>
  )
}
