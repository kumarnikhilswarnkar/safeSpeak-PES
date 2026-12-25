// Regression test for the shared Modal: a background re-render of the page (new onClose
// function every time) must not move the keyboard focus out of the field being typed in.
//
// Runs with Node's own test runner, so no test library is needed. The real ui.jsx is compiled
// by Vite; only 'react' hooks and the few DOM calls Modal makes are replaced by small stand-ins.
import assert from 'node:assert/strict'
import { after, before, beforeEach, test } from 'node:test'
import { fileURLToPath } from 'node:url'

import { createServer } from 'vite'

const stub = (name) => fileURLToPath(new URL(`./stubs/${name}.js`, import.meta.url))

let vite
let Modal
let hooks
let keyHandlers
let input

before(async () => {
  vite = await createServer({
    configFile: false,
    root: fileURLToPath(new URL('..', import.meta.url)),
    appType: 'custom',
    logLevel: 'error',
    server: { middlewareMode: true, hmr: false, ws: false, watch: null },
    optimizeDeps: { noDiscovery: true },
    resolve: {
      alias: [
        { find: /^react$/, replacement: stub('react') },
        { find: /^react-dom$/, replacement: stub('react-dom') },
      ],
    },
  })
  Modal = (await vite.ssrLoadModule('/src/components/ui.jsx')).Modal
  hooks = await vite.ssrLoadModule('/tests/stubs/react.js')
})

after(() => vite?.close())

beforeEach(() => {
  hooks.reset()
  keyHandlers = new Set()
  globalThis.window = {
    addEventListener: (type, fn) => type === 'keydown' && keyHandlers.add(fn),
    removeEventListener: (type, fn) => type === 'keydown' && keyHandlers.delete(fn),
  }
  const element = (name) => ({ name, focus() { document.activeElement = this } })
  globalThis.document = { body: {}, activeElement: element('opener') }
  input = element('textarea')
})

const panel = { name: 'panel', focus() { document.activeElement = this } }

/** Render as React would: call the component, attach the ref, then run changed effects. */
function render(props) {
  hooks.render(() => Modal({ title: 'Reassign', children: null, ...props }), panel)
}

test('focus moves into the dialog when it opens', () => {
  render({ open: true, onClose: () => {} })
  assert.equal(document.activeElement.name, 'panel')
})

test('a background re-render keeps the focus in the field being typed in', () => {
  render({ open: true, onClose: () => {} })
  input.focus()
  for (let i = 0; i < 3; i += 1) render({ open: true, onClose: () => {} })
  assert.equal(document.activeElement.name, 'textarea')
})

test('Escape calls the newest onClose, once', () => {
  const calls = []
  render({ open: true, onClose: () => calls.push('old') })
  render({ open: true, onClose: () => calls.push('new') })
  keyHandlers.forEach((fn) => fn({ key: 'Escape' }))
  assert.deepEqual(calls, ['new'])
})

test('closing gives the focus back to the button that opened the dialog', () => {
  render({ open: false, onClose: () => {} })
  render({ open: true, onClose: () => {} })
  input.focus()
  render({ open: true, onClose: () => {} })
  render({ open: false, onClose: () => {} })
  assert.equal(document.activeElement.name, 'opener')
  assert.equal(keyHandlers.size, 0)
})
