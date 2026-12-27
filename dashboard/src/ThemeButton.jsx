import { useEffect, useState } from 'react'

const SUN = 'M12 7a5 5 0 1 0 0 10a5 5 0 0 0 0-10ZM12 1v3M12 20v3M1 12h3M20 12h3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1'
const MOON = 'M20.5 14.5A9 9 0 0 1 9.5 3.5a9 9 0 1 0 11 11Z'

// The colours are in App.css. index.html sets the saved theme before the page is drawn.
export default function ThemeButton() {
  const [theme, setTheme] = useState(() => (document.documentElement.dataset.theme === 'light' ? 'light' : 'dark'))
  const other = theme === 'dark' ? 'light' : 'dark'

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.querySelector('meta[name="theme-color"]').content = getComputedStyle(document.documentElement).getPropertyValue('--surface').trim()
    try { localStorage.setItem('theme', theme) } catch { /* the choice then lasts until the page is closed */ }
  }, [theme])

  return (
    <button className="theme" onClick={() => setTheme(other)}>
      <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={other === 'light' ? SUN : MOON} /></svg>
      {other === 'light' ? 'Light mode' : 'Dark mode'}
    </button>
  )
}
