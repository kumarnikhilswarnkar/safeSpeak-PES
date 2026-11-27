import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'

// Light is the default; the choice is remembered per browser. public/theme-init.js reads the same
// key before React starts, so the saved theme is already applied on the first paint.
const STORAGE_KEY = 'safespeak.theme'

const ThemeContext = createContext({ theme: 'light', toggleTheme: () => {} })

function initialTheme() {
  return document.documentElement.classList.contains('dark') ? 'dark' : 'light'
}

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(initialTheme)

  useEffect(() => {
    const root = document.documentElement
    const dark = theme === 'dark'
    root.classList.toggle('dark', dark)
    // Native form controls and scrollbars follow the theme; light leaves the browser default untouched.
    root.style.colorScheme = dark ? 'dark' : ''
    try {
      window.localStorage.setItem(STORAGE_KEY, theme)
    } catch {
      // Storage unavailable: the theme still applies for this visit.
    }
  }, [theme])

  // Keep several open tabs in step when the theme changes in one of them.
  useEffect(() => {
    function onStorage(event) {
      if (event.key === STORAGE_KEY && (event.newValue === 'dark' || event.newValue === 'light')) setTheme(event.newValue)
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [])

  const toggleTheme = useCallback(() => setTheme((t) => (t === 'dark' ? 'light' : 'dark')), [])
  const value = useMemo(() => ({ theme, toggleTheme }), [theme, toggleTheme])
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

export function useTheme() {
  return useContext(ThemeContext)
}
