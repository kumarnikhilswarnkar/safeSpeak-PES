// Minimal hook runtime for modal.test.js. It follows React's rules for the hooks Modal uses:
// refs persist, and an effect is cleaned up and re-run only when its dependencies change.
let slots = []
let cursor = 0
let queue = []

export function useRef(initial) {
  const i = cursor++
  slots[i] ??= { ref: { current: initial } }
  return slots[i].ref
}

export function useState(initial) {
  return [initial, () => {}]
}

export function useEffect(effect, deps) {
  const i = cursor++
  const old = slots[i]
  const changed = !old || !deps || deps.some((d, n) => !Object.is(d, old.deps[n]))
  if (changed) queue.push({ i, effect, deps })
}

export function render(component, node) {
  cursor = 0
  queue = []
  const output = component()
  // The first ref is the dialog panel; React attaches it before effects run.
  slots.find((s) => s?.ref).ref.current = output ? node : null
  // Like React: all clean-ups first, then the new effects in order.
  queue.forEach(({ i }) => slots[i]?.cleanup?.())
  queue.forEach(({ i, effect, deps }) => {
    slots[i] = { deps, cleanup: effect() }
  })
}

export function reset() {
  slots = []
}
