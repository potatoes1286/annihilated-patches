const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const tracker = path.resolve(__dirname, '..');
const read = name => readFileSync(path.join(tracker, name), 'utf8');
const { routes, endings } = JSON.parse(read('endings.json'));
const catalogue = new Map([...routes, {id: 'shared', name: 'Shared story'}].map(({id, name}) =>
  [id, {key: id, name, seen: true, chapters: {}, endings: []}]));
for (const scene of [...JSON.parse(read('scenes.json')), ...JSON.parse(read('shared.json'))]) {
  const group = catalogue.get(scene.route.toLowerCase());
  const chapter = Number.isInteger(scene.chapter) ? 'Floor ' + scene.chapter : scene.chapter;
  (group.chapters[chapter] ??= []).push({id: scene.id || scene.script + ':' + scene.indexes[0]});
}
for (const ending of endings) {
  catalogue.get(ending.route.toLowerCase()).endings.push({
    id: ending.id, unconfirmed: ending.availability === 'unconfirmed'
  });
}
const layout = vm.runInNewContext(read('flow-layout.js') + '\nbuildFlowLayout(groups, paths, verified);', {
  groups: [...catalogue.values()], paths: JSON.parse(read('paths.json')), verified: JSON.parse(read('flow-links.json'))
});

const cell = layout.cells.get('mage/Floor 5');
assert(cell, 'Missing Mage Floor 5');
const entries = new Map(cell.items.map(item => [item.id.replace(/^Scenario_Mage5\./, ''), item]));
const get = name => {
  assert(entries.has(name), 'Missing Mage Floor 5 entry ' + name);
  return entries.get(name);
};
const links = new Map(cell.localEdges.map(edge => [edge.from + '\n' + edge.to, edge]));

function chain(...names) {
  const items = names.map(get);
  for (let i = 1; i < items.length; i++) {
    const [from, to] = [items[i - 1], items[i]];
    const edge = links.get(from.id + '\n' + to.id);
    assert(edge, 'Missing connection ' + from.id + ' → ' + to.id);
    assert(to.y > from.y, 'Connection should progress down ' + edge.id);
    if (to.ending) assert.equal(edge.kind, 'ending', 'Missing ending link ' + edge.id);
  }
  return items;
}

function separateBranches(label, first, second) {
  const minX = items => Math.min(...items.map(item => item.x));
  const maxX = items => Math.max(...items.map(item => item.x + item.width));
  assert(maxX(first) <= minX(second) || maxX(second) <= minX(first), label + ' branches change sides');
}

const magicRoot = 'ToDungeon5';
const promise = chain(magicRoot, 'MageChoiceYakusokuSuru', 'PriestBattleBefore',
  'PriestBattleAfter', 'mageMaryoku').slice(1);
const silence = chain(magicRoot, 'MageChoiceYakusokuSinai', 'PriestBattleBeforeBadRouteBunki',
  'PriestBattleBadRouteBattleFinale').slice(1);
silence.push(chain('PriestBattleBeforeBadRouteBunki', 'mage5YakusokuSinaiBad').at(-1));

const noMagicRoot = 'ToDungeon5NotMaryokuRoute';
const main = chain(noMagicRoot, 'NotWakimitiRoute', 'NotMaryokuSpecialWin', 'mageNotMaryokuSpecialWin').slice(1);
const side = chain(noMagicRoot, 'WakimitiRoute', 'PriestBattleAfterNige',
  'WakimitiRoute_AfterBattle2', 'NotMaryokuEpilogue').slice(1);
const together = chain('NotMaryokuEpilogue', 'MageNotMaryokuIssyoEnd', 'mageNotMaryokuIssyo').slice(1);
const confession = chain('NotMaryokuEpilogue', 'MageNotMaryokuSukiEnd', 'mageNotMaryokuSuki').slice(1);
side.push(...together, ...confession);

separateBranches('Mage Floor 5 promise and silence', promise, silence);
separateBranches('Mage Floor 5 main and side paths', main, side);
separateBranches('Mage Floor 5 side-path outcomes', together, confession);
separateBranches('Mage Floor 5 entrances',
  [get(magicRoot), ...promise, ...silence], [get(noMagicRoot), ...main, ...side]);

// A scene with a single continuation should read straight down to it.
for (const cell of layout.cells.values()) {
  for (const edge of cell.localEdges) {
    const from = layout.nodeById.get(edge.from), to = layout.nodeById.get(edge.to);
    if (cell.localEdges.filter(e => e.from === from.id).length === 1 &&
        cell.localEdges.filter(e => e.to === to.id).length === 1 && to.row > from.row)
      assert.equal(to.column, from.column, 'Straight sequence changes columns at ' + edge.id);
  }
}

for (const edge of layout.edges) {
  assert(layout.nodeById.has(edge.from), 'Missing edge source ' + edge.id);
  assert(layout.nodeById.has(edge.to), 'Missing edge destination ' + edge.id);
  assert.match(edge.d, /^M\s*-?\d/, 'Missing edge path ' + edge.id);
  assert(!/NaN|Infinity|undefined/.test(edge.d), 'Invalid edge path ' + edge.id);
}

console.log('Mage Floor 5 branch and connection checks passed.');
