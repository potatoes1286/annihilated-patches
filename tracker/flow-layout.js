const stageLabels = ['Opening', 'Floor 1', 'Floor 2', 'Floor 3', 'Floor 4', 'Floor 5',
  'Across floors', 'Unplaced'];
const margin = 22;
const stageLeft = 160;
const nodeWidth = 174;
const nodeHeight = 38;
const aisleWidth = 44;
const columnWidth = nodeWidth + aisleWidth;
const stageGap = 58;
const rowHeight = 88;
const firstRow = 98;
const laneTop = 68;
const laneGap = 14;

function stageForChapter(chapter) {
  return stageLabels.includes(chapter) ? chapter : 'Across floors';
}

function catalogue(groups, paths) {
  const ordered = [...groups].sort((a, b) => Number(b.key === 'shared') - Number(a.key === 'shared'));
  const lanes = [];
  const nodes = [];
  let unknown = 0;
  for (const group of ordered) {
    const label = group.seen || group.key === 'shared' ? group.name : 'Unseen route ' + (++unknown);
    const add = (record, key, fallback, chapter, stageId, ending) => nodes.push({
      id: record.id, record, key, fallback, chapter, stageId, laneId: group.key,
      width: nodeWidth, height: nodeHeight, ending
    });
    for (const [chapter, entries] of Object.entries(group.chapters)) {
      entries.forEach((scene, index) => add(scene, group.key + '/c/' + chapter + '/' + index,
        'Scene ' + (index + 1), chapter, stageForChapter(chapter), false));
    }
    for (const unconfirmed of [false, true]) {
      const prefix = unconfirmed ? '/other/' : '/e/';
      group.endings.filter(e => Boolean(e.unconfirmed) === unconfirmed).forEach((ending, index) => {
        const floor = paths.endings[ending.id]?.floor;
        add(ending, group.key + prefix + index, 'Ending ' + (index + 1), '',
          floor ? 'Floor ' + floor : 'Unplaced', true);
      });
    }
    lanes.push({id: group.key, label, group});
  }
  return {lanes, nodes};
}

function connections(nodes, paths, links) {
  const byId = new Map(nodes.map(node => [node.id, node]));
  const junctions = [];
  const edges = [];
  const pairs = new Map();
  const conditionalBySource = new Map();
  for (const link of links) {
    if (link.kind !== 'conditional' || !byId.has(link.from)) continue;
    if (!conditionalBySource.has(link.from)) conditionalBySource.set(link.from, new Set());
    conditionalBySource.get(link.from).add(link.to);
  }
  const cellKey = (node) => node.laneId + '/' + node.stageId;
  function add(id, type, from, to, details) {
    if (!from || !to || from === to) return;
    const pair = from.id + '\n' + to.id;
    const previous = pairs.get(pair);
    if (previous) {
      if (!previous.label) previous.label = details.label;
      return;
    }
    const edge = {id, kind: type, type, from: from.id, to: to.id, laneId: to.laneId, ...details};
    pairs.set(pair, edge);
    edges.push(edge);
  }
  for (const fork of paths.forks) {
    const source = byId.get(fork.from);
    const optionsByCell = new Map();
    for (const option of fork.options) {
      const target = byId.get(option.to);
      if (!target) continue;
      const cell = cellKey(target);
      if (!optionsByCell.has(cell)) optionsByCell.set(cell, []);
      optionsByCell.get(cell).push({option, target});
    }
    for (const [cell, options] of optionsByCell) {
      let from = source;
      if (!from) {
        if (options.length < 2) continue;
        if ([...conditionalBySource.values()].some(targets => options.every(({target}) => targets.has(target.id)))) continue;
        const {laneId, stageId} = options[0].target;
        from = {id: 'choice:' + fork.id + ':' + cell, laneId, stageId, label: 'Choice', choice: true};
        junctions.push(from);
        byId.set(from.id, from);
      }
      for (const {option, target} of options) {
        add('choice:' + fork.id + ':' + target.id, 'choice', from, target,
          {label: option.label, source: fork.id, forkId: fork.id});
      }
    }
  }
  for (const [id, ending] of Object.entries(paths.endings)) {
    for (const source of ending.scenes) {
      add('ending:' + source + ':' + id, 'ending', byId.get(source), byId.get(id), {});
    }
  }
  for (const link of links) {
    add('verified:' + link.from + '>' + link.to, link.kind, byId.get(link.from), byId.get(link.to),
      {label: link.label, source: link.source});
  }
  return {junctions, edges, byId};
}

function placeCell(cell) {
  const incoming = new Map(cell.items.map(item => [item.id, []]));
  const outgoing = new Map(cell.items.map(item => [item.id, []]));
  // Lay out returns with the rest of the graph when they do not create a cycle.
  function reaches(start, target) {
    const seen = new Set([start]);
    const queue = [start];
    for (const id of queue) {
      if (id === target) return true;
      for (const next of outgoing.get(id)) {
        if (seen.has(next)) continue;
        seen.add(next);
        queue.push(next);
      }
    }
    return false;
  }
  for (const type of ['progression', 'choice', 'conditional', 'ending', 'failure', 'return']) {
    for (const edge of cell.localEdges) {
      if (edge.kind !== type || reaches(edge.to, edge.from)) continue;
      outgoing.get(edge.from).push(edge.to);
      incoming.get(edge.to).push(edge.from);
    }
  }

  const byId = new Map(cell.items.map(item => [item.id, item]));
  const parents = item => incoming.get(item.id).map(id => byId.get(id));
  function rank(item) {
    if (item.row === undefined) item.row = Math.max(-1, ...parents(item).map(rank)) + 1;
    return item.row;
  }

  // At a merge, keep one incoming branch as the continuation. The other
  // connections still draw to it, but do not place the same subtree twice.
  const children = new Map(cell.items.map(item => [item, []]));
  const roots = [], unlinked = [];
  for (const item of cell.items) {
    rank(item);
    const sources = parents(item);
    if (sources.length) {
      const parent = sources.reduce((best, p) => p.row > best.row ? p : best);
      children.get(parent).push(item);
    } else if (outgoing.get(item.id).length) roots.push(item);
    else unlinked.push(item);
  }

  // Keep script order at forks. Reuse space after short branches rejoin,
  // but give branches leading to different endings separate column ranges.
  function branch(item) {
    const order = outgoing.get(item.id);
    const ordered = children.get(item).sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
    const left = new Map(), right = new Map(), members = [item];
    let spine = 0, deepest = item.row, endingBoundary = -1;
    for (const child of ordered) {
      const subtree = branch(child);
      for (let row = item.row + 1; row < child.row; row++) {
        subtree.left.set(row, child.column);
        subtree.right.set(row, child.column);
      }
      let shift = subtree.hasEnding ? endingBoundary + 1 : 0;
      for (const [row, first] of subtree.left) {
        if (right.has(row)) shift = Math.max(shift, right.get(row) + 1 - first);
      }
      for (const member of subtree.members) member.column += shift;
      for (const [row, first] of subtree.left)
        left.set(row, Math.min(left.get(row) ?? Infinity, first + shift));
      for (const [row, last] of subtree.right) right.set(row, last + shift);
      members.push(...subtree.members);
      if (subtree.hasEnding) endingBoundary = Math.max(...subtree.right.values()) + shift;
      if (subtree.deepest > deepest) {
        deepest = subtree.deepest;
        spine = child.column;
      }
    }
    item.column = spine;
    left.set(item.row, spine);
    right.set(item.row, spine);
    return {members, left, right, deepest, hasEnding: item.ending || endingBoundary >= 0};
  }

  let width = 0, rows = 0;
  for (const root of roots) {
    const tree = branch(root);
    const treeWidth = Math.max(...tree.right.values()) + 1;
    for (const item of tree.members) item.column += width;
    width += treeWidth;
    rows = Math.max(rows, tree.deepest + 1);
  }
  // Entries without a known local connection have no branch to align with.
  const perRow = Math.max(width, Math.min(3, unlinked.length));
  unlinked.forEach((item, index) => {
    item.column = index % perRow;
    item.row = rows + Math.floor(index / perRow);
  });
  cell.columns = perRow;
  cell.rows = rows + (unlinked.length ? Math.ceil(unlinked.length / perRow) : 0);
}

function centerX(node) {
  return node.choice ? node.x : node.x + node.width / 2;
}

function assignPorts(edges, byId) {
  for (const [end, other, port] of [['from', 'to', 'outX'], ['to', 'from', 'inX']]) {
    const links = new Map();
    for (const edge of edges) {
      if (!links.has(edge[end])) links.set(edge[end], []);
      links.get(edge[end]).push(edge);
    }
    for (const [id, group] of links) {
      const node = byId.get(id);
      group.sort((a, b) => centerX(byId.get(a[other])) - centerX(byId.get(b[other])) ||
        byId.get(a[other]).y - byId.get(b[other]).y);
      const pitch = node.choice ? 0 : Math.min(13, (nodeWidth - 24) / group.length);
      group.forEach((edge, index) => {
        edge[port] = centerX(node) + (index - (group.length - 1) / 2) * pitch;
      });
    }
  }
}

function router(cells) {
  const tracks = new Map();
  function track(key, low, high, start, end, preferred = (low + high) / 2) {
    if (!tracks.has(key)) tracks.set(key, []);
    const used = tracks.get(key);
    const first = Math.min(start, end);
    const last = Math.max(start, end);
    const slots = [];
    for (let coordinate = low; coordinate <= high; coordinate += 3) slots.push(coordinate);
    slots.sort((a, b) => Math.abs(a - preferred) - Math.abs(b - preferred));
    const coordinate = slots.find(slot => used.every(range =>
      slot !== range.coordinate || last < range.first - 2 || first > range.last + 2)) ?? slots[0];
    used.push({coordinate, first, last});
    return coordinate;
  }

  const cellKey = node => node.laneId + '/' + node.stageId;
  function shelf(cell, row, start, end, outgoing) {
    const top = cell.y + firstRow + row * rowHeight + nodeHeight;
    const middle = top + (rowHeight - nodeHeight) / 2;
    return track(cell.laneId + '/row/' + row, outgoing ? top + 7 : middle + 3,
      outgoing ? middle - 3 : top + rowHeight - nodeHeight - 7, start, end,
      outgoing ? top + 9 : top + rowHeight - nodeHeight - 9);
  }

  function aisle(cell, column, start, end) {
    const left = cell.x + column * columnWidth;
    return track(cellKey(cell) + '/aisle/' + column, left + 7, left + aisleWidth - 7, start, end);
  }

  function header(cell, start, end) {
    return track(cell.laneId + '/header', cell.y + 42, cell.y + 72, start, end);
  }

  function bridge(fromCell, toCell, fromY, toY) {
    // A floor transition needs one turn into the gutter between floors.
    // Stay on that boundary instead of circling the destination floor.
    if (fromCell.laneId === toCell.laneId) {
      const left = fromCell.x < toCell.x ? fromCell : toCell;
      const boundary = left.x + left.width;
      const rail = track(left.stageId + '/gutter', boundary + 12, boundary + stageGap - 4,
        Math.min(fromY, toY) - rowHeight, Math.max(fromY, toY) + rowHeight);
      return {source: rail, target: rail, turns: ''};
    }
    const source = aisle(fromCell, fromCell.columns, fromCell.y + 42, fromY);
    const target = aisle(toCell, toCell.columns, toCell.y + 42, toY);
    const gutter = track(toCell.stageId + '/gutter', toCell.x + toCell.width + 12,
      toCell.x + toCell.width + stageGap - 4, Math.min(fromCell.y, toCell.y) + 42,
      Math.max(fromCell.y, toCell.y) + 72);
    const first = header(fromCell, source, gutter);
    const second = header(toCell, gutter, target);
    return {source, target, turns: ' V ' + first + ' H ' + gutter + ' V ' + second + ' H ' + target};
  }

  return (edge, from, to) => {
    const {outX, inX} = edge;
    const fromY = from.choice ? from.y + 3 : from.y + from.height;
    const toY = to.y;
    const start = 'M ' + outX + ' ' + fromY;
    const end = inX + ' ' + toY;
    const fromCell = cells.get(cellKey(from));
    const toCell = cells.get(cellKey(to));
    const clearColumn = from.column === to.column && to.row > from.row &&
      !fromCell.items.some(item => item.column === from.column && item.row > from.row && item.row < to.row);
    if (fromCell === toCell && (to.row === from.row + 1 || clearColumn)) {
      if (outX === inX) return start + ' V ' + toY;
      const middle = (fromY + toY) / 2;
      return start + ' C ' + outX + ' ' + middle + ' ' + inX + ' ' + middle + ' ' + end;
    }

    let source, target, turns = '';
    if (fromCell === toCell) {
      const column = from.column === to.column
        ? from.column + 1 : Math.ceil((from.column + to.column) / 2);
      source = target = aisle(fromCell, column, fromY, toY);
    } else {
      ({source, target, turns} = bridge(fromCell, toCell, fromY, toY));
    }
    const exit = shelf(fromCell, from.row, outX, source, true);
    const entry = shelf(toCell, to.row - 1, target, inX, false);
    return start + ' V ' + exit + ' H ' + source + turns + ' V ' + entry + ' H ' + inX + ' V ' + toY;
  };
}

function addStageBackbone(lanes, cells, edges, byId) {
  const anchors = new Map();
  function anchor(laneId, stageId) {
    const key = laneId + '/' + stageId;
    const cell = cells.get(key);
    if (!cell) return;
    if (anchors.has(key)) return anchors.get(key);
    const point = {id: 'stage:' + key, laneId, stageId, label: stageId, stageAnchor: true,
      x: cell.x + cell.width - 10, y: cell.y + 35};
    anchors.set(key, point);
    byId.set(point.id, point);
    return point;
  }
  function connect(from, to, routeIndex) {
    if (!from || !to) return;
    const id = from.id + '>' + to.id;
    const edge = {id, kind: 'stage', type: 'stage', from: from.id, to: to.id, laneId: to.laneId,
      d: 'M ' + from.x + ' ' + from.y};
    if (from.laneId !== to.laneId) {
      edge.d += ' H ' + (from.x + 11 + routeIndex * 3) + ' V ' + to.y;
    }
    edge.d += ' H ' + to.x;
    edges.push(edge);
  }
  const opening = anchor('shared', 'Opening');
  lanes.filter(lane => lane.id !== 'shared').forEach((lane, index) => {
    let previous = opening;
    for (let floor = 1; floor <= 5; floor++) {
      const stop = anchor(lane.id, 'Floor ' + floor);
      connect(previous, stop, index);
      previous = stop;
    }
  });
  return [...anchors.values()];
}

function buildFlowLayout(groups, paths, verified = {links: []}) {
  const {lanes, nodes} = catalogue(groups, paths);
  const {junctions, edges, byId} = connections(nodes, paths, verified.links);
  const usedStages = new Set(nodes.map(node => node.stageId));
  const stages = stageLabels.filter(id => usedStages.has(id)).map(id => ({id, label: id, width: 0}));
  const cells = new Map();
  const items = [...nodes, ...junctions];
  for (const lane of lanes) {
    lane.cells = [];
    for (const stage of stages) {
      const members = items.filter(item => item.laneId === lane.id && item.stageId === stage.id);
      if (!members.length) continue;
      const ids = new Set(members.map(item => item.id));
      const localEdges = edges.filter(edge => ids.has(edge.from) && ids.has(edge.to));
      const cell = {laneId: lane.id, stageId: stage.id, items: members, localEdges};
      placeCell(cell);
      stage.width = Math.max(stage.width, cell.columns * columnWidth + aisleWidth);
      cells.set(lane.id + '/' + stage.id, cell);
      lane.cells.push(cell);
    }
  }
  let nextX = stageLeft;
  for (const stage of stages) {
    stage.x = nextX;
    nextX += stage.width + stageGap;
  }
  const width = nextX + margin;
  let y = laneTop;
  for (const lane of lanes) {
    const maxRows = Math.max(0, ...lane.cells.map(cell => cell.rows));
    Object.assign(lane, {x: margin, y, width: width - 2 * margin, height: firstRow + maxRows * rowHeight});
    for (const cell of lane.cells) {
      const stage = stages.find(stage => stage.id === cell.stageId);
      Object.assign(cell, {x: stage.x, y, width: stage.width, height: lane.height});
      for (const item of cell.items) {
        item.x = cell.x + aisleWidth + item.column * columnWidth + (item.choice ? nodeWidth / 2 : 0);
        item.y = y + firstRow + item.row * rowHeight + (item.choice ? nodeHeight / 2 : 0);
      }
    }
    y += lane.height + laneGap;
  }
  assignPorts(edges, byId);
  const draw = router(cells);
  for (const edge of edges) edge.d = draw(edge, byId.get(edge.from), byId.get(edge.to));
  const stageAnchors = addStageBackbone(lanes, cells, edges, byId);
  return {width, height: y + margin - laneGap, stages, lanes, nodes, junctions, stageAnchors,
    edges, nodeById: byId, cells};
}
