import assert from 'node:assert/strict'
import { test } from 'node:test'
import { functionStats, loopBusy, loopThread, onlyOwn, rings, scope, splitName, threadLabel } from './profile.js'

const node = (name, value, ...children) => ({ name, value, children })
const tree = node('all', 100,
  node('tid:1', 100,
    node('base_events.py:BaseEventLoop.run_forever', 100,
      node('selectors.py:EpollSelector.select', 60),
      node('lib.py:call', 40,
        node('app.py:cpu', 25, node('app.py:burn', 20)),
        node('lib.py:helper', 15, node('app.py:burn', 5))))))
const kinds = { 'app.py:cpu': 'own', 'app.py:burn': 'own' }

test('self, total, callers and callees of a function', () => {
  const burn = functionStats(tree).get('app.py:burn')
  assert.deepEqual([burn.self, burn.total], [25, 25])
  assert.deepEqual([...burn.callers], [['lib.py:helper', 5], ['app.py:cpu', 20]])
  const cpu = functionStats(tree).get('app.py:cpu')
  assert.deepEqual([cpu.self, cpu.total, [...cpu.callees]], [5, 25, [['app.py:burn', 20]]])
})

test('a recursive function counts once in the total', () => {
  const fib = functionStats(node('all', 10, node('a.py:fib', 10, node('a.py:fib', 6)))).get('a.py:fib')
  assert.deepEqual([fib.self, fib.total], [10, 10])
})

test('only my code: other frames go, equal neighbours merge, no sample is lost', () => {
  const small = onlyOwn(tree, kinds)
  assert.deepEqual(small, node('all', 100, node('tid:1', 100, node('app.py:cpu', 25, node('app.py:burn', 20)), node('app.py:burn', 5))))
  const merged = onlyOwn(node('all', 9, node('x.py:a', 4, node('app.py:cpu', 4)), node('x.py:b', 5, node('app.py:cpu', 5))), kinds)
  assert.deepEqual(merged, node('all', 9, node('app.py:cpu', 9)))
  const changed = onlyOwn(node('all', 9, node('x.py:a', 4, { ...node('app.py:cpu', 4), change_pct: 3 }), node('x.py:b', 5, { ...node('app.py:cpu', 5), change_pct: -1 })), kinds)
  assert.equal(changed.children[0].change_pct, 2)
})

test('the event loop is busy when it is not waiting', () => {
  assert.equal(loopBusy(tree), 40)
  assert.equal(loopBusy(node('all', 5, node('app.py:main', 5))), null)
})

test('one thread without its waiting time', () => {
  const two = node('all', 150, ...tree.children, node('tid:2', 50, node('app.py:worker', 50)))
  assert.equal(loopThread(two), 'tid:1')
  assert.equal(loopThread(node('all', 1, node('tid:3', 1))), undefined)
  const work = scope(two, 'tid:1', true)
  assert.deepEqual([work.value, work.children.length, work.children[0].children[0].value], [40, 1, 40])
  assert.equal(functionStats(work).has('selectors.py:EpollSelector.select'), false)
  assert.deepEqual(scope(two, '', false), two)
  assert.equal(scope(node('all', 9, node('tid:1', 9, node('selectors.py:EpollSelector.select', 9))), '', true).value, 0)
})

test('rings keep every share and sit above their caller', () => {
  const levels = rings(node('all', 4, node('a', 1), node('b', 3, node('c', 2))))
  assert.deepEqual(levels, [[{ name: 'a', from: 0, to: 0.25 }, { name: 'b', from: 0.25, to: 1 }], [{ name: 'c', from: 0.25, to: 0.75 }]])
  assert.deepEqual(rings(node('all', 0)), [])
})

test('names for people', () => {
  assert.equal(threadLabel(node('tid:7', 1, node('threading.py:Thread._bootstrap', 1))), 'Worker thread 7')
  assert.equal(threadLabel(node('tid:8', 1, node('app.py:<module>', 1))), 'Main thread 8')
  assert.deepEqual(splitName('app.py:a.<locals>.b'), { file: 'app.py', func: 'a.<locals>.b' })
  assert.deepEqual(splitName(':_run_code'), { file: '', func: '_run_code' })
})
