import { useEffect, useState } from 'react'
import { api } from './lib.js'

// The list of running apps, refreshed while the page is visible.
export default function useProcesses() {
  const [processes, setProcesses] = useState(null)
  useEffect(() => {
    const load = () => { if (!document.hidden) api('/processes').then(setProcesses, () => setProcesses((old) => old ?? [])) }
    load()
    const timer = setInterval(load, 5000)
    document.addEventListener('visibilitychange', load)
    return () => { clearInterval(timer); document.removeEventListener('visibilitychange', load) }
  }, [])
  return processes
}
