// Source-only Vue reactivity checks; no DOM, browser, account or UI server.
import fs from 'node:fs'
import assert from 'node:assert/strict'
import ts from 'typescript'
import * as vue from 'vue'
import { parse, compileTemplate } from '@vue/compiler-sfc'
const read = file => fs.readFileSync(new URL('../' + file, import.meta.url), 'utf8')
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor
function setup(file, exposed) {
  const { descriptor, errors } = parse(read(file)); assert.deepEqual(errors, [])
  assert.deepEqual(compileTemplate({ source: descriptor.template.content, filename: file, id: 'navigation', compilerOptions: { expressionPlugins: ['typescript'] } }).errors, [])
  const code = ts.transpileModule(descriptor.scriptSetup.content, { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022 } }).outputText
    .replace(/^import .*$/gm, '').replace(/^export \{\};?$/gm, '').replaceAll('import.meta.client', 'true')
  return new AsyncFunction('env', `with(env){${code};return {${exposed}}}`)
}
const flush = async () => { for (let i = 0; i < 5; i++) { await Promise.resolve(); await vue.nextTick() } }
const option = (id, team, role = 'SP') => ({ value: id, team, role, name: String(id), label: String(id) })
async function panel(filters, requestedId, pitchers) {
  const scope = vue.effectScope(); let cleanup
  const props = vue.reactive({ requestedPitcherId: requestedId })
  const state = await scope.run(() => setup('components/filters/FiltersPanel.vue', 'isLoading,loadError')({ ...vue,
    defineProps: () => props, useAnalysisFilters: () => filters, useApi: () => ({ pitchers }), onBeforeUnmount: fn => cleanup = fn }))
  await flush()
  return { ...state, props, stop: () => { cleanup(); scope.stop() } }
}
// Explicit URL ID beats stale team; it must not be replaced by the first row.
const filters = vue.reactive({ year: 2026, role: 'SP', team: 'AZ', pitcherId: 99 })
let rows = [option(1, 'AZ'), option(2, 'PIT')]
const p = await panel(filters, 2, async () => rows)
assert.equal(filters.pitcherId, 2); assert.equal(filters.team, 'PIT')
// Ordinary manual team changes still work after opening the requested player.
filters.team = 'AZ'; await flush(); assert.equal(filters.pitcherId, 1)
// SP/RP lookup uses actual option membership, not Regression's different cutoff.
rows = [option(1, 'AZ')]
p.stop()
const roleFilters = vue.reactive({ year: 2026, role: 'SP', team: 'AZ', pitcherId: 3 })
const rp = await panel(roleFilters, 3, async ({ role }) => role === 'RP' ? [option(3, 'SEA', 'RP')] : rows)
assert.equal(roleFilters.pitcherId, 3); assert.equal(roleFilters.team, 'SEA'); assert.equal(roleFilters.role, 'RP'); rp.stop()
// Unknown linked ID stays explicit with an error; never silently opens player 1.
const missing = vue.reactive({ year: 2026, role: 'SP', team: 'AZ', pitcherId: 77 })
const mp = await panel(missing, 77, async () => rows)
assert.equal(missing.pitcherId, 77); assert.ok(mp.loadError.value); mp.stop()
// Late year/role responses cannot overwrite the newest requested identity.
const requests = []
const lateFilters = vue.reactive({ year: 2026, role: 'SP', team: 'AZ', pitcherId: 2 })
const lp = await panel(lateFilters, 2, () => new Promise(resolve => requests.push(resolve)))
lp.props.requestedPitcherId = 3; lateFilters.pitcherId = 3; await flush()
requests[1]([option(3, 'SEA')]); await flush()
requests[0]([option(2, 'PIT')]); await flush()
assert.equal(lateFilters.pitcherId, 3); assert.equal(lateFilters.team, 'SEA'); lp.stop()
// Leaving either Regression page must not rewrite Personal's destination query.
for (const [file, path, idKey] of [
  ['pages/lab/pitcher-metrics.vue', '/lab/pitcher-metrics', 'pitcher_id'],
  ['pages/batters/lab/regression.vue', '/batters/lab/regression', 'batter_id']
]) {
  const route = vue.reactive({ path, query: { year: '2026', player: '2' } }); const writes = []; let cleanup
  const scope = vue.effectScope()
  const state = await scope.run(() => setup(file, 'selectedId')({ ...vue, useRoute: () => route,
    useRouter: () => ({ replace: target => { writes.push(target); return Promise.resolve() } }),
    useApi: () => ({}), researchError: () => '', onMounted: () => {}, onBeforeUnmount: fn => cleanup = fn }))
  await flush(); writes.length = 0
  route.path = idKey === 'pitcher_id' ? '/pitcher-personal' : '/batter-personal'
  route.query = { year: '2025', [idKey]: '3' }; state.selectedId.value = 'leaving:3'; await flush()
  assert.equal(writes.length, 0, `${file} rewrote destination`)
  assert.equal(route.query[idKey], '3'); cleanup(); scope.stop()
}
console.log('Player navigation source checks passed: explicit identity/team/role, manual selection, missing ID, stale response and both Regression route-leave guards. UI pending user.')
