/* Asserts the two things about ui/netdot.js that only a run can catch.
 *
 *   podman run --rm -v "$PWD":/k:ro -w /k docker.io/library/node:22-slim \
 *       node tools/netdot-check.mjs
 *
 * RUN IT UNDER node:22-slim — the same image the apps build with. There is no Node
 * on homesrv by design (it lives in stage 1 of an app image), and "use whatever node
 * you have" is what hid the bug below: a check whose result depends on the runtime
 * you happen to have reports on your laptop rather than on the code. Verified on
 * v22.23.2 and on a portable v20.18.1.
 *
 * No dependencies and no jsdom: the module touches so little of the DOM that a
 * 40-line stub covers it, and a stub keeps this runnable anywhere.
 *
 * THE STUBS USE defineProperty, NOT ASSIGNMENT, and that is not style. On Node 22
 * `globalThis.navigator` is an accessor with a getter and NO setter, so assigning to
 * it throws `Cannot set property navigator of #<Object> which has only a getter` —
 * before a single assertion runs. It is absent entirely on Node 20, where assignment
 * works, which is exactly how the difference went unnoticed (hmtree, 2026-08-21).
 * `performance` has a setter on both and would survive assignment; it is defined the
 * same way so the next runtime change cannot single it out.
 */
const STATES = ['good', 'fair', 'poor', 'bad'];

function fakeEl(cls) {
  const set = new Set(cls.split(' ').filter(Boolean));
  return {
    hidden: true, title: '', dataset: {}, attrs: {},
    classList: {
      add: (...c) => c.forEach((x) => set.add(x)),
      remove: (...c) => c.forEach((x) => set.delete(x)),
      contains: (x) => set.has(x),
    },
    get className() { return [...set].join(' '); },
    set className(v) { set.clear(); v.split(' ').filter(Boolean).forEach((x) => set.add(x)); },
    setAttribute(k, v) { this.attrs[k] = v; },
    querySelector: () => null,        // bare-dot variant: no .net-label
  };
}

const el = fakeEl('netdot left');
// Each call advances 120ms, so a probe measures 120ms -> "good".
let clock = 0;
const stub = (name, value) =>
  Object.defineProperty(globalThis, name, { value, configurable: true, writable: true });
stub('performance', { now: () => (clock += 120) - 120 });
stub('navigator', { onLine: true });
globalThis.fetch = async () => ({ ok: true, arrayBuffer: async () => ({ byteLength: 0 }) });
globalThis.document = { getElementById: () => el, addEventListener() {}, removeEventListener() {}, visibilityState: 'visible' };
globalThis.window = { addEventListener() {}, removeEventListener() {} };

const { mount } = await import(new URL('../ui/netdot.js', import.meta.url));
const stop = mount({ el });
await new Promise((r) => setTimeout(r, 50));
stop();

const fail = [];
if (!el.classList.contains('left'))
  fail.push('placement modifier "left" was destroyed by a state change (className assignment?)');
if (!el.classList.contains('netdot'))
  fail.push('base class "netdot" missing after a state change');
if (STATES.filter((s) => el.classList.contains(s)).length !== 1)
  fail.push(`expected exactly one state class, got: ${el.className}`);
if (!el.attrs['aria-label'])
  fail.push('no aria-label: with no .net-label the dot has no accessible name');
if (el.hidden) fail.push('still hidden after a successful probe');

if (fail.length) { fail.forEach((f) => console.error('FAIL ' + f)); process.exit(1); }
console.log(`ok    netdot.js: modifier survives, one state class, accessible name (${el.className})`);
