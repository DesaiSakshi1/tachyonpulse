import { useState } from 'react'

// "points" or "bars". The choice is remembered, so everyone keeps the graph they understand best.
export function useChart() {
  const [chart, setChart] = useState(() => {
    try { return localStorage.getItem('chart') === 'bars' ? 'bars' : 'points' } catch { return 'points' }
  })
  function change(next) {
    setChart(next)
    try { localStorage.setItem('chart', next) } catch { /* the choice then lasts until the page is closed */ }
  }
  return [chart, change]
}
