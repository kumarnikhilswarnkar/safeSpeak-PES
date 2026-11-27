// Applies the saved colour theme before the app renders, so a dark-mode page never flashes light
// on refresh. An external file because the Content-Security-Policy allows scripts from 'self' only.
// Light is the default: only an explicit "dark" choice (saved by ThemeContext) switches it on.
;(function () {
  try {
    if (window.localStorage.getItem('safespeak.theme') === 'dark') {
      document.documentElement.classList.add('dark')
      document.documentElement.style.colorScheme = 'dark'
    }
  } catch (e) {
    // Storage unavailable (private mode, blocked): stay in the light theme.
  }
})()
