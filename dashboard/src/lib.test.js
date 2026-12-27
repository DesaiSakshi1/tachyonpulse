import assert from 'node:assert/strict'
import { test } from 'node:test'
import { baseName, changeTone, fieldProblem, isRunning, socketUrl, parseRoute, scale, title, formatChange, formatMs, groupBlockers, severity, stackTitle } from './lib.js'

test('severity changes exactly at 40 and 100 ms', () => {
  assert.deepEqual([39.9, 40, 99.9, 100].map(severity), ['low', 'medium', 'medium', 'high'])
})

test('blocks on one line become one row, worst line first', () => {
  const block = (line, duration_ms) => ({ coroutine: 'c', file: 'a.py', line, duration_ms })
  const rows = groupBlockers([block(1, 30), block(2, 120), block(1, 50)])
  assert.deepEqual(rows.map((r) => [r.line, r.count, r.longest, r.total]), [[2, 1, 120, 120], [1, 2, 50, 80]])
})

test('file names and times are short', () => {
  assert.deepEqual([baseName('C:\\x\\app.py'), baseName('/x/app.py')], ['app.py', 'app.py'])
  assert.deepEqual([formatMs(49.04), formatMs(4012)], ['49 ms', '4.01 s'])
})

test('changes read as points with a sign and a tone', () => {
  assert.equal(formatChange(40), '+40.0 pts')
  assert.equal(formatChange(-2.25), '-2.3 pts')
  assert.deepEqual([3, 0.5, -0.5, -3].map(changeTone), ['worse', 'other', 'other', 'better'])
})

test('PID and seconds give a clear message, or nothing when valid', () => {
  assert.equal(fieldProblem('pid', ''), 'Enter the process ID of the app to record.')
  assert.equal(fieldProblem('pid', '0'), 'A process ID is a whole number above 0.')
  assert.equal(fieldProblem('pid', '12.5'), 'A process ID is a whole number above 0.')
  assert.equal(fieldProblem('pid', '8340'), '')
  assert.equal(fieldProblem('duration', '61'), 'Record for 1 to 60 seconds.')
  assert.equal(fieldProblem('duration', '5'), '')
})

test('the live stream uses the same server as the page, secure when the page is', () => {
  assert.equal(socketUrl({ protocol: 'http:', host: '127.0.0.1:8000' }, 'live', { pid: 42, mode: 'threads' }), 'ws://127.0.0.1:8000/api/live?pid=42&mode=threads')
  assert.equal(socketUrl({ protocol: 'https:', host: 'example.test' }, 'watch', { pid: 7, url: 'http://127.0.0.1:1/a?b=c&d=e' }), 'wss://example.test/api/watch?pid=7&url=http%3A%2F%2F127.0.0.1%3A1%2Fa%3Fb%3Dc%26d%3De')
})

test('the address opens the right page, and a broken one opens the start page', () => {
  assert.deepEqual(parseRoute('#/recording/3'), { view: 'recording', id: 3 })
  assert.deepEqual(parseRoute('#/compare/1/3'), { view: 'compare', before: 1, after: 3 })
  assert.deepEqual(parseRoute('#/live/42/async'), { view: 'live', pid: 42, mode: 'async' })
  assert.equal(parseRoute('#/live/42/light').mode, 'light')
  assert.equal(parseRoute('#/live/42/other').mode, 'threads')
  for (const bad of ['', '#/recording/x', '#/compare/1', '#/live/-2', '#/nothing']) assert.deepEqual(parseRoute(bad), { view: 'home' })
})

test('a recording is named after its program', () => {
  assert.equal(title({ name: 'shop.py', pid: 1 }), 'shop.py')
  assert.equal(title({ name: '', pid: 8704 }), 'PID 8704')
})

test('a stack is named after its task or its thread', () => {
  assert.equal(stackTitle({ thread: 5, state: 'main thread, idle', frames: [] }), 'Main thread 5')
  assert.equal(stackTitle({ thread: 9, state: 'idle', frames: [{ file: 'a.py', function: 'run' }] }), 'Worker thread 9')
  assert.equal(stackTitle({ thread: 5, state: 'task 28', frames: [{ file: '<task>', function: 'Task-7' }] }), 'Task-7')
  assert.deepEqual(parseRoute('#/snapshot/4'), { view: 'snapshot', id: 4 })
  assert.deepEqual(parseRoute('#/health/x'), { view: 'home' })
})

test('the scale of a bar graph has round steps and always covers the largest value', () => {
  assert.deepEqual(scale(87), [0, 20, 40, 60, 80, 100])
  assert.deepEqual(scale(50), [0, 10, 20, 30, 40, 50])
  for (const largest of [0.3, 20.1, 99.9, 118.7, 4012]) {
    const levels = scale(largest)
    assert.ok(levels.at(-1) >= largest && levels.length <= 6, `${largest}: ${levels}`)
  }
})

test('a recording is only marked as running when the PID still belongs to the same app', () => {
  const processes = [{ pid: 7, name: 'shop' }]
  const running = [{ pid: 7, name: 'shop' }, { pid: 7, name: 'other' }, { pid: 8, name: 'shop' }, { pid: 7, name: '' }]
  assert.deepEqual(running.map((r) => isRunning(r, processes)), [true, false, false, true])
})
