'use strict';

const phases = ['Opening','Floor 1','Floor 2','Floor 3','Floor 4','Floor 5','Across floors','Unplaced'];
let paths, pathRequest, pathError = '', selectedLane = 'hero', selectedPhase = 'Floor 1', selectedId;
let watchLayout;
function timelineActive() {
  return location.hash === '#timeline' || (!location.hash && location.pathname === '/timeline');
}
function switchView() {
  const timeline = timelineActive(), flow = flowActive();
  get('groups').hidden = timeline || flow;
  get('timeline-view').hidden = !timeline;
  get('flowchart-view').hidden = !flow;
  document.body.classList.toggle('timeline-mode', timeline);
  document.body.classList.toggle('flow-mode', flow);
  for (const [tab, current] of [['timeline-tab',timeline],['flowchart-tab',flow],['checklist-tab',!timeline && !flow]]) {
    if (current) get(tab).setAttribute('aria-current','page');
    else get(tab).removeAttribute('aria-current');
  }
  if (!timeline) watchLayout?.disconnect();
  render();
}
async function loadPaths() {
  pathError = '';
  try {
    const response = await fetch('/paths.json');
    if (!response.ok) throw Error('Could not load the branch map.');
    paths = await response.json();
  } catch (error) { pathError = error.message; }
  finally {
    pathRequest = null;
    if (timelineActive()) renderTimeline();
    if (flowActive()) renderFlowchart();
  }
}
function visibleName(item) {
  return item.data.state === 'seen' || revealed.has(item.key) ? item.data.name : item.fallback;
}
function symbol(state, ending=false) {
  const icon = node('i',undefined,'symbol ' + state + (ending?' ending':''));
  icon.setAttribute('aria-hidden','true');
  return icon;
}
function lanesForView() {
  let unknown = 0;
  const kind = get('kind').value;
  const lanes = model.groups.map(group => {
    const normalName = group.seen || group.key === 'shared' ? group.name : 'Unseen route ' + (++unknown);
    const name = revealed.has(group.key) ? group.name : normalName;
    const cells = new Map();
    function add(phase, data, key, fallback, chapter, ending) {
      if (!matches(data)) return;
      if (!cells.has(phase)) cells.set(phase, []);
      cells.get(phase).push({data, key, fallback, chapter, ending});
    }
    if (kind !== 'endings') {
      for (const [chapter, scenes] of Object.entries(group.chapters)) {
        const phase = phases.includes(chapter) ? chapter : 'Across floors';
        scenes.forEach((scene,i) => add(phase, scene, group.key+'/c/'+chapter+'/'+i, 'Scene '+(i+1), chapter, false));
      }
    }
    if (kind !== 'scenes') {
      for (const [other, prefix] of [[false,'/e/'],[true,'/other/']]) {
        group.endings.filter(e=>e.unconfirmed===other).forEach((e,i)=>{
          const floor = paths.endings[e.id]?.floor;
          add(floor ? 'Floor '+floor : 'Unplaced', e, group.key+prefix+i, 'Ending '+(i+1), '', true);
        });
      }
    }
    return {group, name, cells};
  });
  return [...lanes.filter(l=>l.group.key==='shared'), ...lanes.filter(l=>l.group.key!=='shared')];
}
function stageButton(lane, phase, items) {
  const btn = node('button',undefined,'stage');
  btn.type = 'button';
  const confirmed = items.filter(i=>!i.data.unconfirmed);
  const seen = confirmed.filter(i=>i.data.state==='seen').length;
  const partial = confirmed.filter(i=>i.data.state==='partial').length;
  const ratio = confirmed.length ? seen+'/'+confirmed.length : '?';
  const ring=node('i',undefined,'stage-ring');
  ring.setAttribute('aria-hidden','true');
  ring.style.setProperty('--seen', (confirmed.length?seen/confirmed.length*100:0)+'%');
  ring.style.setProperty('--started', (confirmed.length?(seen+partial)/confirmed.length*100:0)+'%');
  btn.append(ring,node('span',ratio));
  if (items.some(i=>i.ending)) {
    const mark = node('span','◇','end-mark');
    mark.setAttribute('aria-hidden','true'); btn.append(mark);
  }
  const label = lane.name+', '+phase+', '+(confirmed.length ? seen+' of '+confirmed.length+' seen' : 'no verified path');
  btn.setAttribute('aria-label',label);
  btn.title = label;
  btn.setAttribute('aria-pressed',String(lane.group.key===selectedLane && phase===selectedPhase));
  btn.onclick=()=>{
    if(lane.group.key!==selectedLane || phase!==selectedPhase) selectedId=undefined;
    selectedLane=lane.group.key; selectedPhase=phase;
    for(const cell of get('timeline-map').querySelectorAll('button.stage')) cell.setAttribute('aria-pressed',String(cell===btn));
    drawStage(lane, phase, items);
  };
  return btn;
}
function renderTimeline() {
  if (!model || !timelineActive()) return;
  if (!paths) {
    get('timeline-map').textContent = pathError || 'Loading timeline…';
    if (pathError) {
      const retry=node('button','Retry');
      retry.onclick=()=>{pathRequest=loadPaths();}; get('timeline-map').append(' ',retry);
    } else if (!pathRequest) pathRequest = loadPaths();
    return;
  }
  const lanes = lanesForView().filter(l=>l.cells.size);
  const shownPhases = phases.filter(p=>lanes.some(l=>l.cells.has(p)));
  const map = get('timeline-map');
  const oldScroll = map.scrollLeft;
  if (!lanes.length) {
    map.textContent='No entries match these filters.';
    get('timeline-detail').replaceChildren(); watchLayout?.disconnect(); return;
  }
  let lane = lanes.find(l=>l.group.key===selectedLane) || lanes[0];
  selectedLane=lane.group.key;
  if(!lane.cells.has(selectedPhase)) selectedPhase=shownPhases.find(p=>lane.cells.has(p));
  const table=node('table',undefined,'track-table'), head=table.createTHead().insertRow();
  table.setAttribute('aria-label','Route progress by story stage');
  for (const phase of ['Route',...shownPhases]) {
    const th=node('th',phase); th.scope='col'; head.append(th);
  }
  const body=table.createTBody();
  for(const track of lanes) {
    const tr=body.insertRow(), label=node('th',track.name);
    label.scope='row'; tr.append(label);
    let previous;
    for(const phase of shownPhases) {
      const td=tr.insertCell(), items=track.cells.get(phase);
      if(items) {
        if(track.group.key!=='shared' && previous && /^Floor /.test(phase) && phases.indexOf(phase)===phases.indexOf(previous)+1)
          td.className='link-before';
        td.append(stageButton(track,phase,items));
      } else td.append(node('span','–','empty-stage'));
      previous=items ? phase : null;
    }
  }
  map.replaceChildren(table); map.scrollLeft=oldScroll;
  drawStage(lane, selectedPhase, lane.cells.get(selectedPhase));
}
function stageLinks(items) {
  const present=new Set(items.map(i=>i.data.id)), links=[];
  for (const fork of paths.forks) {
    const from=present.has(fork.from)?fork.from:null;
    const to=fork.options.map(o=>o.to).filter(id=>present.has(id) && id!==from);
    if (to.length && (from || to.length>1)) links.push({from,to,ending:false});
  }
  for (const item of items.filter(i=>i.ending)) {
    for (const from of paths.endings[item.data.id]?.scenes || []) {
      if (present.has(from)) links.push({from,to:[item.data.id],ending:true});
    }
  }
  return links;
}
// Give overlapping branches separate vertical tracks in the gutter.
function connectBranches(list, positions, links) {
  list.querySelector('.rails')?.remove();
  if(!links.length || !list.offsetWidth) return;
  const rails=node('div',undefined,'rails');
  rails.setAttribute('aria-hidden','true');
  const y = id => { const b=positions.get(id); return b.offsetTop + b.offsetHeight/2; };
  const groups = links.map(link=>{
    const ids=[...(link.from?[link.from]:[]), ...link.to];
    const points=ids.map(y);
    return {link,ids,top:Math.min(...points),bottom:Math.max(...points)};
  }).sort((a,b)=>a.top-b.top || b.bottom-a.bottom);
  const occupied=[];
  for(const g of groups) {
    let track=occupied.findIndex(bottom=>bottom<g.top-2);
    if(track===-1) track=occupied.length;
    occupied[track]=g.bottom;
    const width=11+track*6;
    const trunk=node('i',undefined,'branch-trunk'+(g.link.ending?' end-rail':''));
    trunk.style.cssText='right:'+width+'px;top:'+g.top+'px;height:'+(g.bottom-g.top)+'px';
    rails.append(trunk);
    for (const id of g.ids) {
      const arm=node('i',undefined,'branch-arm'+(g.link.ending?' end-rail':''));
      arm.style.cssText='width:'+width+'px;top:'+y(id)+'px';
      if(id!==g.link.from) arm.classList.add('to-event');
      rails.append(arm);
    }
  }
  const width=18+6*occupied.length;
  list.style.setProperty('--gutter',width+'px');
  list.prepend(rails);
}
function drawStage(lane,phase,items) {
  watchLayout?.disconnect();
  const detail=get('timeline-detail'), bar=node('div',undefined,'detail-heading');
  bar.append(node('h2',lane.name+' · '+phase));
  if(!lane.group.seen && lane.group.key!=='shared') {
    const key=lane.group.key, btn=node('button',revealed.has(key)?'Hide route name':'Reveal route name','link');
    btn.onclick=()=>{if(revealed.has(key)) revealed.delete(key);else revealed.add(key); renderTimeline();};
    bar.append(btn);
  }
  const counts={seen:0,partial:0,unseen:0};
  items.forEach(i=>counts[i.data.state]++);
  const sub=node('p',counts.seen+' seen · '+counts.partial+' partly seen · '+counts.unseen+' unseen','chart-note');
  const columns=node('div',undefined,'timeline-columns');
  const list=node('div',undefined,'timeline-events'), panel=node('aside',undefined,'inspector');
  panel.id='timeline-inspector'; panel.setAttribute('aria-label','Selected entry');
  const positions=new Map(), byId=new Map(items.map(i=>[i.data.id,i])), links=stageLinks(items);
  const labels = new Map();
  function select(item, scroll=false) {
    selectedId=item.data.id;
    for (const [id,button] of positions) button.setAttribute('aria-pressed',String(id===selectedId));
    const ul=node('ul'), entry=row(item.data,item.key,item.fallback);
    ul.append(entry);
    panel.replaceChildren(node('h3',item.ending?'Ending details':'Scene details'),ul);
    addIf(panel,hintBox(lane.group.key+'/entry',lane.group.hints,'Route requirements'));
    const updateTitle = () => {
      const title=visibleName(item);
      labels.get(selectedId).textContent=title;
      positions.get(selectedId).setAttribute('aria-label',title+', '+stateLabels[item.data.state]+(item.ending?', ending':''));
    };
    entry.querySelector('.rowhead button')?.addEventListener('click',updateTitle);
    function related(label, targets) {
      if (!targets.length) return;
      const box=node('details',undefined,'related');
      box.append(node('summary',label));
      for(const target of new Set(targets)) {
        const dest=byId.get(target), btn=node('button',visibleName(dest),'link');
        btn.onclick=()=>{positions.get(target).focus(); select(dest,true);};
        box.append(btn);
      }
      panel.append(box);
    }
    const outgoing=links.filter(l=>l.from===selectedId);
    related('Choice branches',outgoing.filter(l=>!l.ending).flatMap(l=>l.to));
    related('Possible endings',outgoing.filter(l=>l.ending).flatMap(l=>l.to));
    const incoming=links.filter(l=>l.to.includes(selectedId));
    related('Linked scenes',incoming.map(l=>l.from).filter(Boolean));
    related('Other choices at this prompt',incoming.filter(l=>!l.ending).flatMap(l=>l.to.filter(id=>id!==selectedId)));
    if(scroll && window.matchMedia('(max-width:680px)').matches) panel.scrollIntoView({block:'nearest'});
  }
  let previousChapter;
  for(const item of items) {
    const chapter=item.ending?'Endings':item.chapter;
    if(chapter!==previousChapter && (item.ending || phase==='Across floors'))
      list.append(node('h3',chapter,'subheading'));
    previousChapter=chapter;
    const btn=node('button',undefined,'event');
    const title=visibleName(item), label=node('span',title);
    btn.type='button';
    btn.setAttribute('aria-label',title+', '+stateLabels[item.data.state]+(item.ending?', ending':''));
    btn.append(symbol(item.data.state,item.ending),label);
    if (links.some(l=>!l.ending && l.from===item.data.id)) btn.append(node('small','Choice','event-kind'));
    if (item.data.unconfirmed) btn.append(node('small','No verified path','event-kind'));
    btn.onclick=()=>select(item,true);
    positions.set(item.data.id,btn); labels.set(item.data.id,label); list.append(btn);
  }
  columns.append(list,panel); detail.replaceChildren(bar,sub,columns);
  select(byId.get(selectedId) || items[0]);
  const layout=()=>connectBranches(list,positions,links);
  layout();
  watchLayout=new ResizeObserver(layout); watchLayout.observe(list);
}
window.addEventListener('hashchange',switchView);
switchView();
update();
