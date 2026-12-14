import { useEffect, useRef } from 'react'
import { select } from 'd3-selection'
import flamegraph from 'd3-flame-graph'
// The package does not export its CSS, so import the file by path.
import '../node_modules/d3-flame-graph/dist/d3-flamegraph.css'

// d3 draws inside this div by itself, so React only gives it the div and the data.
export default function Flamegraph({ tree }) {
  const box = useRef(null)

  useEffect(() => {
    const element = box.current
    const chart = flamegraph()
      .width(element.clientWidth)
      .cellHeight(20)
      .minFrameSize(2)
      .inverted(true)
      .setLabelHandler((d) => {
        const percent = ((100 * d.value) / tree.value).toFixed(1)
        return `${d.data.name}: ${d.value} samples (${percent}%)`
      })
    select(element).datum(tree).call(chart)
    return () => {
      chart.destroy()
      element.replaceChildren()
    }
  }, [tree])

  return <div ref={box} className="flamegraph" />
}
