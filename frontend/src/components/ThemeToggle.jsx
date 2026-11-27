import { Moon, Sun } from 'lucide-react'

import { useTheme } from '../theme/ThemeContext.jsx'

/** Sun/moon switch between the light (default) and dark themes. Styling comes from the caller. */
export default function ThemeToggle({ className }) {
  const { theme, toggleTheme } = useTheme()
  const dark = theme === 'dark'
  const label = dark ? 'Switch to light mode' : 'Switch to dark mode'
  return (
    <button type="button" onClick={toggleTheme} className={className} aria-label={label} title={label}>
      {dark ? <Sun className="size-4.5" aria-hidden="true" /> : <Moon className="size-4.5" aria-hidden="true" />}
    </button>
  )
}
