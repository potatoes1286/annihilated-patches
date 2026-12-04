'use strict';

function flowActive() {
  return location.hash === '#flowchart' || (!location.hash && location.pathname === '/flowchart');
}
const flowSvg = get('flow-canvas'), miniSvg = get('flow-mini');
const flowDialog = get('flow-inspector'), flowClose = get('flow-close');
let flowDialogOrigin;
let flowLinks, flowRequest, flowError = '', layout, flowSelected, drawnRoute, miniWindow, edgeLayer;
let flowNames = new Map(), cards = new Map(), lines = new Map();
const camera = {x:0, y:0, scale:1};
const svgNs = 'http://www.w3.org/2000/svg';
function svg(tag, attrs = {}, content) {
  const element = document.createElementNS(svgNs, tag);
  for (const [key,value] of Object.entries(attrs)) element.setAttribute(key, value);
  if (content !== undefined) element.textContent = content;
  return element;
}
function flowName(item) {
  return item.record.state === 'seen' || revealed.has(item.key) ? item.record.name : item.fallback;
}
function flowContext(item) {
  return flowNames.get(item.laneId) + ' · ' + item.stageId;
}
function checkpointText(text) {
  // A shared checkpoint can mention a partner whose route is still hidden.
  return text.replace(/\b[A-Za-z]+\b/g, word=>{
    const route=flowNames.get(word.toLowerCase());
    return route?.startsWith('Unseen route ') ? route+' partner' : word;
  });
}
function defaultFit() {
  return Math.min(flowSvg.clientWidth / (layout.width + 32), flowSvg.clientHeight / (layout.height + 32));
}
function paintCamera() {
  if (!layout || !flowActive() || !flowSvg.clientWidth) return;
  const w = flowSvg.clientWidth / camera.scale, h = flowSvg.clientHeight / camera.scale;
  camera.x = Math.max(Math.min(w/2-16,layout.width/2), Math.min(Math.max(layout.width-w/2+16,layout.width/2), camera.x));
  camera.y = Math.max(Math.min(h/2-16,layout.height/2), Math.min(Math.max(layout.height-h/2+16,layout.height/2), camera.y));
  const x = camera.x-w/2, y = camera.y-h/2;
  flowSvg.setAttribute('viewBox', [x,y,w,h].join(' '));
  flowSvg.classList.toggle('overview',camera.scale<.5);
  flowSvg.classList.toggle('distant',camera.scale<.27);
  flowSvg.style.setProperty('--overview-type', Math.min(45,11/camera.scale)+'px');
  get('flow-scale').textContent = Math.round(camera.scale*100) + '%';
  if (miniWindow) {
    const left=Math.max(0,x), top=Math.max(0,y);
    for (const [k,v] of Object.entries({x:left,y:top,width:Math.min(layout.width,x+w)-left,height:Math.min(layout.height,y+h)-top}))
      miniWindow.setAttribute(k, v);
  }
}
function fitFlow() {
  if (!layout) return;
  Object.assign(camera, {x:layout.width/2,y:layout.height/2,scale:defaultFit()});
  paintCamera();
}
function showOpening() {
  if (!layout) return;
  const first = layout.nodes.find(n=>n.stageId==='Opening');
  if (!first) return fitFlow();
  camera.scale = Math.min(1,flowSvg.clientWidth/(first.width+40));
  camera.x = Math.max(first.x+first.width/2, Math.min(layout.width/2,flowSvg.clientWidth/(2*camera.scale)-12));
  camera.y = Math.max(first.y+first.height/2, flowSvg.clientHeight/(2*camera.scale)-12);
  paintCamera();
}
function zoomFlow(factor, px=flowSvg.clientWidth/2, py=flowSvg.clientHeight/2) {
  if (!layout) return;
  const before = camera.scale;
  camera.scale = Math.max(Math.min(defaultFit(),.5), Math.min(3,before*factor));
  camera.x += (px-flowSvg.clientWidth/2)*(1/before-1/camera.scale);
  camera.y += (py-flowSvg.clientHeight/2)*(1/before-1/camera.scale);
  paintCamera();
}
const canvasMeasure = document.createElement('canvas').getContext('2d');
canvasMeasure.font = '12.5px system-ui,sans-serif';
function cardLines(text, width) {
  if (canvasMeasure.measureText(text).width <= width) return [text];
  function split(line, limit, ellipsis) {
    let cut = line.length;
    while (cut && canvasMeasure.measureText(line.slice(0,cut)+ellipsis).width > limit) cut--;
    return cut;
  }
  const max = split(text,width,''), space = text.lastIndexOf(' ',max);
  const first = space > 0 ? space : Math.max(1,max);
  let second = text.slice(first).trimStart();
  if (canvasMeasure.measureText(second).width > width) second = second.slice(0,split(second,width,'…')).trimEnd()+'…';
  return [text.slice(0,first),second];
}
function labelCard(item, group) {
  const name = flowName(item);
  const label = name+', '+stateLabels[item.record.state]+(item.ending?', ending':'')+', '+flowContext(item);
  group.setAttribute('aria-label',label);
  group.querySelector('title').textContent=label;
  const words=cardLines(name,item.width-35), textElement=group.querySelector('text');
  textElement.replaceChildren(...words.map((s,i)=>svg('tspan',{x:25,y:words.length===1?23:16+i*14},s)));
}
function drawChart() {
  const shapes=document.createDocumentFragment(), defs=svg('defs'), grad=svg('linearGradient',{id:'flow-half'});
  grad.append(svg('stop',{offset:'.5','stop-color':'var(--partial)'}),svg('stop',{offset:'.5','stop-color':'var(--paper)'}));
  defs.append(grad);
  for (const [color,paint] of [['link','var(--choice)'],['outcome','var(--accent)']]) {
    const arrow=svg('marker',{id:'flow-arrow-'+color,markerWidth:9,markerHeight:8,refX:9,refY:4,orient:'auto',markerUnits:'userSpaceOnUse'});
    arrow.append(svg('path',{d:'M0 0L9 4L0 8L2 4Z',fill:paint})); defs.append(arrow);
  }
  shapes.append(defs);
  for (const stage of layout.stages) shapes.append(svg('text',{x:stage.x+9,y:48,class:'flow-super-label','data-flow-stage':stage.id},stage.label));
  for (const lane of layout.lanes) {
    shapes.append(svg('rect',{x:lane.x,y:lane.y,width:lane.width,height:lane.height,rx:8,class:'flow-lane'}));
    shapes.append(svg('text',{x:lane.x+10,y:lane.y+21,class:'flow-lane-label'},flowNames.get(lane.id)));
    for (const cell of lane.cells) {
      shapes.append(svg('line',{x1:cell.x,y1:cell.y+6,x2:cell.x,y2:cell.y+cell.height-8,class:'flow-divider'}));
      shapes.append(svg('text',{x:cell.x+9,y:cell.y+20,class:'flow-stage-label'},cell.stageId+' · '+flowNames.get(lane.id)));
    }
  }
  lines = new Map(); edgeLayer=svg('g'); peekedScene=null; flowSvg.classList.remove('preview-links');
  for (const edge of layout.edges) {
    const outcome=['conditional','return','ending','failure'].includes(edge.kind);
    const order=edge.kind==='stage', cls=order?' floor-order':outcome?' outcome':'';
    const path=svg('path',{d:edge.d,class:'flow-edge'+cls,'data-flow-edge':edge.kind,'aria-hidden':'true'});
    if (!order) path.setAttribute('marker-end','url(#flow-arrow-'+(outcome?'outcome':'link')+')');
    edgeLayer.append(path); lines.set(edge,path);
  }
  shapes.append(edgeLayer);
  for (const p of layout.stageAnchors) shapes.append(svg('circle',{cx:p.x,cy:p.y,r:3,class:'flow-anchor'}));
  for (const p of layout.junctions) shapes.append(svg('circle',{cx:p.x,cy:p.y,r:3,class:'flow-junction'}));
  cards=new Map();
  for (const item of layout.nodes) {
    const group=svg('g',{'data-flow-node':item.id,transform:'translate('+item.x+' '+item.y+')',class:'flow-card '+item.record.state,
      role:'button',tabindex:0,'aria-pressed':'false','aria-haspopup':'dialog'});
    group.append(svg('title'),svg('rect',{width:item.width,height:item.height,rx:5,class:'card'}));
    group.append(item.ending?svg('path',{d:'M13 13 L19 19 L13 25 L7 19Z',class:'badge'}):svg('circle',{cx:13,cy:19,r:5,class:'badge'}));
    group.append(svg('text')); labelCard(item,group); shapes.append(group); cards.set(item.id,group);
  }
  flowSvg.replaceChildren(shapes);
  const mini=document.createDocumentFragment();
  miniSvg.setAttribute('viewBox','0 0 '+layout.width+' '+layout.height);
  miniSvg.setAttribute('preserveAspectRatio','none');
  for (const lane of layout.lanes) mini.append(svg('rect',{x:lane.x,y:lane.y,width:lane.width,height:lane.height,class:'mini-lane'}));
  for (const item of layout.nodes) mini.append(svg('rect',{x:item.x,y:item.y,width:item.width,height:item.height,
    'data-mini-id':item.id,class:item.record.state==='seen'?'mini-seen':'mini-card'}));
  miniWindow=svg('rect',{class:'mini-window'}); mini.append(miniWindow); miniSvg.replaceChildren(mini);
}
function endingOptions(routeChanged) {
  const select=get('flow-ending'), old=select.value;
  const options=[new Option('Any ending','')];
  for (const lane of layout.lanes) {
    const endings=layout.nodes.filter(n=>n.ending && n.laneId===lane.id);
    if (!endings.length) continue;
    const group=node('optgroup'); group.label=flowNames.get(lane.id);
    for (const n of endings) {
      const opt=new Option(flowName(n)+(n.record.unconfirmed?' · No verified path':''),n.id);
      opt.disabled=!!n.record.unconfirmed; group.append(opt);
    }
    options.push(group);
  }
  select.replaceChildren(...options);
  if (!routeChanged && layout.nodeById.has(old)) select.value=old;
}
// Find a chain between tracked scenes. Run-wide flags and prior clears live in Requirements.
function endingTrace(ending) {
  const start=layout.nodes.find(n=>n.stageId==='Opening');
  const next=new Map();
  for (const e of layout.edges) {
    const from=layout.nodeById.get(e.from), to=layout.nodeById.get(e.to);
    if (![from,to].every(n=>n?.record && (n.laneId==='shared'||n.laneId===ending.laneId))) continue;
    if (!next.has(e.from)) next.set(e.from,[]);
    next.get(e.from).push(e);
  }
  const trace=[];
  let origin=start.id;
  for (const dest of [...(flowLinks.endingWaypoints?.[ending.id] || []),ending.id]) {
    const queue=[origin], via=new Map([[origin,null]]);
    for (const id of queue) {
      if (via.has(dest)) break;
      for (const e of next.get(id)||[]) {
        if (via.has(e.to)) continue;
        via.set(e.to,e); queue.push(e.to);
      }
    }
    if (!via.has(dest)) return [];
    const segment=[];
    for (let id=dest;id!==origin;) {
      const e=via.get(id); segment.push(e); id=e.from;
    }
    trace.push(...segment.reverse()); origin=dest;
  }
  return trace;
}
function highlightEnding(move=false) {
  const ending=layout.nodeById.get(get('flow-ending').value);
  const trace=ending?endingTrace(ending):[];
  const nodes=new Set(trace.flatMap(e=>[e.from,e.to])), edges=new Set(trace);
  flowSvg.classList.toggle('tracing',!!trace.length);
  miniSvg.classList.toggle('tracing',!!trace.length);
  for (const mark of miniSvg.querySelectorAll('[data-mini-id]')) mark.classList.toggle('on-path',nodes.has(mark.dataset.miniId));
  for (const [id,card] of cards) card.classList.toggle('on-path',nodes.has(id));
  for (const [e,line] of lines) {
    line.classList.toggle('on-path',edges.has(e));
    if (edges.has(e)) edgeLayer.append(line);
  }
  const note=get('flow-trace-note');
  note.hidden=!ending;
  note.textContent=ending?(trace.length?'Highlighted from the opening. Check Requirements for choices, loop counts and prior clears.':'No connected path to this ending is mapped.'):'';
  if (!move || !ending) return;
  selectFlow(ending);
  if (!trace.length) return centerCard(ending);
  const items=[...nodes].map(id=>layout.nodeById.get(id));
  const left=0, right=Math.max(...items.map(n=>n.x+n.width))+48;
  const top=0, bottom=Math.max(...items.map(n=>n.y+n.height))+32;
  Object.assign(camera,{x:(left+right)/2,y:(top+bottom)/2,scale:Math.min(1.2,flowSvg.clientWidth/(right-left),flowSvg.clientHeight/(bottom-top))});
  paintCamera();
}
function centerCard(item) {
  camera.scale=Math.max(.95,camera.scale);
  camera.x=item.x+item.width/2; camera.y=item.y+item.height/2;
  paintCamera();
}
function selectFlow(item) {
  cards.get(flowSelected)?.setAttribute('aria-pressed','false');
  flowSelected=item?.id;
  for (const [edge,path] of lines) path.classList.toggle('highlight',!!item && (edge.from===item.id || edge.to===item.id));
  cards.get(flowSelected)?.setAttribute('aria-pressed','true');
}
function inspectFlow(item) {
  if (!item) return;
  selectFlow(item);
  renderFlowDetails(item);
  if (!flowDialog.open) {
    flowDialogOrigin=item.id;
    flowDialog.showModal();
  }
  flowClose.focus({preventScroll:true});
  flowDialog.scrollTop=0;
}
function renderFlowDetails(item) {
  const panel=get('flow-details');
  panel.replaceChildren();
  get('flow-details-title').textContent=flowContext(item)+' · '+(item.ending?'Ending':'Scene');
  const entry=row(item.record,item.key,item.fallback), list=node('ul');
  list.append(entry);
  panel.append(list);
  entry.querySelector('.rowhead button')?.addEventListener('click',()=>{
    labelCard(item,cards.get(item.id)); if (item.ending) endingOptions(false);
  });
  if (item.record.state==='partial' && item.record.parts?.length) {
    const checkpoints=node('section',undefined,'flow-checkpoints');
    const parts=node('ul');
    parts.setAttribute('role','list');
    const seen=item.record.parts.filter(part=>part.seen).length;
    checkpoints.append(node('h4','Tracked checkpoints'),node('p',seen+' of '+item.record.parts.length+' recorded in your global save.'),parts);
    for (const part of item.record.parts) {
      const line=node('li');
      line.append(node('span',part.seen?'Seen':'Missing','flow-checkpoint-state'),node('span',checkpointText(part.label)));
      if (!part.seen && part.hint) line.append(node('span',checkpointText(part.hint),'flow-checkpoint-hint'));
      parts.append(line);
    }
    panel.append(checkpoints);
  }
  const lane=layout.lanes.find(l=>l.id===item.laneId);
  addIf(panel,hintBox(lane.id+'/entry',lane.group.hints,'Route requirements'));
  for (const [title,outgoing] of [['Leads to',true],['Reached from',false]]) {
    const neighbors=new Set();
    for (const e of layout.edges) {
      if ((outgoing?e.from:e.to)!==item.id) continue;
      const other=layout.nodeById.get(outgoing?e.to:e.from);
      if (other?.record) neighbors.add(other);
    }
    if (!neighbors.size) continue;
    const nav=node('div',undefined,'flow-neighbors'); nav.append(node('strong',title));
    for (const n of neighbors) {
      const btn=node('button',flowName(n)+(n.laneId!==item.laneId||n.stageId!==item.stageId?' · '+flowContext(n):''),'link');
      btn.onclick=()=>inspectFlow(n);
      nav.append(btn);
    }
    panel.append(nav);
  }
}
async function loadFlowLinks() {
  try {
    const r=await fetch('/flow-links.json');
    if (!r.ok) throw Error('Could not load the route connections.');
    flowLinks=await r.json();
  } catch(e) { flowError=e.message; }
  finally { flowRequest=null; if (flowActive()) renderFlowchart(); }
}
function renderFlowchart() {
  if (!model || !flowActive()) return;
  const status=get('flow-status');
  if (!paths || !flowLinks) {
    status.hidden=false; status.textContent=pathError||flowError||'Loading route map…';
    if (pathError || flowError) {
      const retry=node('button','Retry');
      retry.onclick=()=>{pathError='';flowError='';renderFlowchart();};
      status.append(' ',retry);
    } else {
      if (!paths && !pathRequest) pathRequest=loadPaths();
      if (!flowLinks && !flowRequest) flowRequest=loadFlowLinks();
    }
    return;
  }
  status.hidden=true;
  const select=get('flow-route'), route=select.value, opts=[new Option('All routes','')];
  flowNames=new Map();
  let unknown=0;
  for (const group of model.groups) {
    const normal=group.key==='shared'||group.seen?group.name:'Unseen route '+(++unknown);
    const name=revealed.has(group.key)?group.name:normal;
    flowNames.set(group.key,name);
    if (group.key!=='shared') opts.push(new Option(name,group.key));
  }
  select.replaceChildren(...opts); select.value=route;
  const groups=model.groups.filter(g=>!route || g.key==='shared' || g.key===route);
  layout=buildFlowLayout(groups,paths,flowLinks);
  drawChart();
  const changed=route!==drawnRoute;
  endingOptions(changed); highlightEnding();
  if (changed) showOpening(); else paintCamera();
  const first=layout.nodes.find(n=>n.stageId==='Opening');
  const selected=!changed && layout.nodeById.get(flowSelected);
  selectFlow(selected || first);
  if (flowDialog.open) {
    if (selected) {
      const panel=get('flow-details'), controls='button,summary';
      const focused=[...panel.querySelectorAll(controls)].indexOf(document.activeElement);
      const scrollTop=flowDialog.scrollTop;
      renderFlowDetails(selected);
      if (focused>=0) (panel.querySelectorAll(controls)[focused] || flowClose).focus({preventScroll:true});
      flowDialog.scrollTop=scrollTop;
    } else flowDialog.close();
  }
  drawnRoute=route;
}
get('flow-route').addEventListener('change',renderFlowchart);
get('flow-ending').addEventListener('change',()=>highlightEnding(true));
get('flow-in').onclick=()=>zoomFlow(1.3);
get('flow-out').onclick=()=>zoomFlow(1/1.3);
get('flow-fit').onclick=fitFlow;
const fullButton=get('flow-full'), flowView=get('flowchart-view');
fullButton.hidden=!document.fullscreenEnabled;
fullButton.onclick=async()=>{
  try {
    if (document.fullscreenElement===flowView) await document.exitFullscreen();
    else await flowView.requestFullscreen();
  } catch (e) { notice('Full screen is unavailable in this window.'); }
};
document.addEventListener('fullscreenchange',()=>{
  fullButton.textContent=document.fullscreenElement===flowView?'Exit full screen':'Full screen';
});
get('flow-start').onclick=()=>{
  showOpening();
  if (layout) selectFlow(layout.nodes.find(n=>n.stageId==='Opening'));
};
flowSvg.addEventListener('wheel',e=>{
  if (!layout) return;
  e.preventDefault();
  const rect=flowSvg.getBoundingClientRect(), delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?rect.height:1);
  zoomFlow(Math.exp(-Math.max(-600,Math.min(600,delta))*.002),e.clientX-rect.left,e.clientY-rect.top);
},{passive:false});
flowSvg.addEventListener('keydown',e=>{
  if (!layout) return;
  const id=e.target.closest('[data-flow-node]')?.dataset.flowNode;
  if ((e.key==='Enter'||e.key===' ') && id) {
    e.preventDefault(); inspectFlow(layout.nodeById.get(id)); return;
  }
  const step=(e.shiftKey?220:72)/camera.scale;
  switch (e.key) {
    case 'ArrowUp': camera.y-=step; break;
    case 'ArrowDown': camera.y+=step; break;
    case 'ArrowLeft': camera.x-=step; break;
    case 'ArrowRight': camera.x+=step; break;
    case '+': case '=': zoomFlow(1.3); break;
    case '-': zoomFlow(1/1.3); break;
    case 'Home': fitFlow(); break;
    default: return;
  }
  e.preventDefault(); paintCamera();
});
flowSvg.addEventListener('focusin',e=>{
  if (flowDialogOrigin) return;
  const item=layout?.nodeById.get(e.target.dataset.flowNode);
  if (!item || !e.target.matches(':focus-visible')) return;
  const w=flowSvg.clientWidth/camera.scale, h=flowSvg.clientHeight/camera.scale;
  if (item.x<camera.x-w/2 || item.y<camera.y-h/2 || item.x+item.width>camera.x+w/2 || item.y+item.height>camera.y+h/2) centerCard(item);
});
flowClose.onclick=()=>flowDialog.close();
let backdropPress=false;
flowDialog.addEventListener('pointerdown',e=>{backdropPress=e.target===flowDialog;});
flowDialog.addEventListener('click',e=>{
  if (backdropPress && e.target===flowDialog) flowDialog.close();
  backdropPress=false;
});
flowDialog.addEventListener('close',()=>{
  if (flowDialog.open) return;
  // A queued close event can arrive after the player has focused the next card.
  if (flowActive() && !document.activeElement?.closest('[data-flow-node]'))
    (cards.get(flowDialogOrigin) || flowSvg).focus({preventScroll:true});
  flowDialogOrigin=undefined;
  backdropPress=false;
});
window.addEventListener('hashchange',()=>{
  if (!flowActive() && flowDialog.open) flowDialog.close();
});
const pointers=new Map();
let peekedScene=null;
function previewLinks(id) {
  if (id===peekedScene) return;
  peekedScene=id;
  let linked=false;
  for (const [edge,line] of lines) {
    const near=!!id && (edge.from===id || edge.to===id);
    line.classList.toggle('near',near);
    if (near) { linked=true; edgeLayer.append(line); }
  }
  flowSvg.classList.toggle('preview-links',linked);
}
flowSvg.addEventListener('pointerover',e=>{
  if (e.pointerType==='mouse' && !e.buttons) previewLinks(e.target.closest('[data-flow-node]')?.dataset.flowNode || null);
});
flowSvg.addEventListener('pointerleave',()=>previewLinks(null));
flowSvg.addEventListener('focusin',e=>{
  if (e.target.matches(':focus-visible')) previewLinks(e.target.closest('[data-flow-node]')?.dataset.flowNode || null);
});
flowSvg.addEventListener('focusout',()=>previewLinks(null));
let tap;
function pointerPoint(e) {
  const rect=flowSvg.getBoundingClientRect();
  return {x:e.clientX-rect.left,y:e.clientY-rect.top};
}
function gesture() {
  const [a,b]=pointers.values();
  if (!b) return a;
  return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,distance:Math.hypot(a.x-b.x,a.y-b.y)};
}
flowSvg.addEventListener('pointerdown',e=>{
  if (!layout || e.button!==0) return;
  const point=pointerPoint(e);
  pointers.set(e.pointerId,point);
  tap=pointers.size===1?{...point,id:e.target.closest('[data-flow-node]')?.dataset.flowNode}:null;
  flowSvg.setPointerCapture(e.pointerId);
});
flowSvg.addEventListener('pointermove',e=>{
  if (!pointers.has(e.pointerId)) return;
  const old=gesture(), pt=pointerPoint(e);
  pointers.set(e.pointerId,pt);
  if (tap && Math.hypot(tap.x-pt.x,tap.y-pt.y)<4) return;
  const next=gesture(), start=tap||old;
  tap=null;
  if (old.distance && next.distance) zoomFlow(next.distance/old.distance,old.x,old.y);
  camera.x-=(next.x-start.x)/camera.scale;
  camera.y-=(next.y-start.y)/camera.scale;
  paintCamera();
});
flowSvg.addEventListener('pointerup',e=>{
  if (tap?.id && pointers.has(e.pointerId)) inspectFlow(layout.nodeById.get(tap.id));
  tap=null; pointers.delete(e.pointerId);
});
flowSvg.addEventListener('lostpointercapture',e=>{tap=null; pointers.delete(e.pointerId);});
flowSvg.addEventListener('click',e=>{
  const id=e.target.closest('[data-flow-node]')?.dataset.flowNode;
  if (id && e.detail===0) inspectFlow(layout.nodeById.get(id));
});
function navigateMini(e) {
  if (!layout) return;
  const rect=miniSvg.getBoundingClientRect();
  camera.x=(e.clientX-rect.left)/rect.width*layout.width;
  camera.y=(e.clientY-rect.top)/rect.height*layout.height;
  paintCamera();
}
miniSvg.onpointerdown=e=>{if(e.button===0){miniSvg.setPointerCapture(e.pointerId);navigateMini(e);}};
miniSvg.onpointermove=e=>{if(miniSvg.hasPointerCapture(e.pointerId))navigateMini(e);};
new ResizeObserver(paintCamera).observe(flowSvg);
