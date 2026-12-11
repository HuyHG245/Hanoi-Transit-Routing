/* Map-first presentation; reuses the existing planner, route engine and controls. */
(function(){
 if(document.body.classList.contains('academic-mode'))return;
 const body=document.body,planner=$('planner'),mapPanel=$('mapPanel'),root=$('results');
 const shell=txt('div','','map-search-bar'),open=txt('button','Tìm địa điểm hoặc lộ trình','map-search-open'),quick=txt('button','⌖','map-quick-location');
 open.type=quick.type='button';open.setAttribute('aria-expanded','false');open.setAttribute('aria-controls','planner');quick.setAttribute('aria-label','Vị trí của tôi');quick.title='Vị trí của tôi';shell.append(open,quick);document.body.append(shell);
 const heading=planner.querySelector('h2'),top=txt('div','','map-panel-heading'),close=txt('button','×','map-panel-close');close.type='button';close.setAttribute('aria-label','Thu gọn bảng tìm đường');heading.textContent='Tìm đường';top.append(heading,close);planner.prepend(top);
 const routeArea=txt('section','','map-route-area');routeArea.append(txt('h2','Phương án di chuyển'));
 const install=$('installApp');routeArea.append(install);
 // Move existing elements, not copies, so previously registered handlers remain valid.
 for(const id of ['results','journey','routeLegend','trafficStatus','incidentStatus','lineExplorer','tripStorageStatus']){
  const node=$(id);if(id==='incidentStatus')routeArea.append($('trafficIncidents').parentElement);if(id==='tripStorageStatus')routeArea.append(node.previousElementSibling?.classList.contains('itinerary-actions')?node.previousElementSibling:document.querySelector('.itinerary-actions'));routeArea.append(node);
 }
 planner.append(routeArea);body.classList.add('map-first');
 let resizeTimer;
 function resize(){if(!map)return;clearTimeout(resizeTimer);resizeTimer=setTimeout(()=>map.invalidateSize({pan:false}),60)}
 function panel(show,focus=false){body.classList.toggle('map-panel-open',show);open.setAttribute('aria-expanded',String(show));planner.inert=!show;planner.setAttribute('aria-hidden',String(!show));if(focus)(show?$('origin'):open).focus({preventScroll:true});resize()}
 panel(false);
 open.onclick=()=>{panel(true,true);planner.scrollTop=0};close.onclick=()=>panel(false,true);quick.onclick=()=>{panel(true);$('locate').click()};
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&body.classList.contains('map-panel-open')&&!e.defaultPrevented&&!e.target.closest('.suggest'))panel(false,true)});
 const baseSet=setPoint;setPoint=function(...args){const result=baseSet(...args);panel(true);return result};
 if(map){
  const fit=map.fitBounds.bind(map);map.fitBounds=function(bounds,opts={}){
   if(!body.classList.contains('map-panel-open'))return fit(bounds,opts);
   const narrow=matchMedia('(max-width:800px)').matches;
   const w=planner.getBoundingClientRect().width,h=planner.getBoundingClientRect().height;
   const padding=narrow?{paddingTopLeft:[22,72],paddingBottomRight:[22,Math.min(h+22,map.getSize().y*.68)]}:{paddingTopLeft:[w+42,30],paddingBottomRight:[30,42]};
   return fit(bounds,{...opts,...padding});
  };
 }
 let alternatives=[],cards=[],alternativeLayer=null;
 function clearAlternatives(){if(alternativeLayer)alternativeLayer.clearLayers()}
 function select(i){cards[i]?.querySelector('.route-select-action')?.click()}
 function paintAlternatives(){
  clearAlternatives();if(!map||!resultSelection?.found||resultSelection.offline_saved)return;
  if(!alternativeLayer){const pane=map.createPane('htrAlternatives');pane.style.zIndex=390;alternativeLayer=L.layerGroup().addTo(map)}
  alternatives.forEach((r,i)=>{if(!r?.found||r===resultSelection||r.offline_saved)return;
   for(const s of r.segments||[]){const pts=(s.geometry||s.points||[]).map(p=>[p.lat,p.lon]);if(pts.length<2)continue;
    L.polyline(pts,{pane:'htrAlternatives',color:'#7894b4',weight:s.mode==='walk'?3:5,opacity:.65,dashArray:s.mode==='walk'||s.geometry_source==='stop_lines'?'4 7':null,bubblingMouseEvents:false}).addTo(alternativeLayer).bindTooltip(`${Math.round(r.total_time)} phút`).on('click',()=>select(i));
   }
  });
 }
 function summary(r){
  const el=txt('div','','map-route-summary'),row=txt('div','','route-summary-top');
  row.append(txt('strong',`${Math.ceil(r.total_time)} phút`,'route-minutes'),txt('span',vnd(r.total_fare),'route-fare'));el.append(row);
  if(Number.isFinite(r.departure_seconds))el.append(txt('div',`${fmtClock(r.departure_seconds)} – ${fmtClock(r.departure_seconds+r.total_time*60)}`,'route-summary-sub'));
  const chips=txt('div','','route-mode-chips');for(const s of r.segments||[]){if(s.mode==='walk'&&!(s.walk_s>0))continue;const chip=txt('span',s.mode==='walk'?`Đi bộ ${Math.ceil((s.walk_s||0)/60)}′`:(s.mode==='metro'?'Metro ':'🚌 ')+s.route_code,'route-chip '+s.mode);chips.append(chip)}el.append(chips);
  el.append(txt('div',`${r.transfers??r.num_transfers??0} lần chuyển tuyến · ${Math.ceil(r.walk_time||0)} phút đi bộ`,'route-summary-sub'));
  return el;
 }
 const baseShow=show;show=function(results){panel(true);alternatives=[];cards=[];clearAlternatives();const ret=baseShow(results);alternatives=results;cards=[...root.querySelectorAll(':scope > .result')];
  cards.forEach((card,i)=>{const r=results[i];if(!r?.found)return;card.classList.add('map-route-card');const oldTitle=card.firstElementChild;const choose=[...card.querySelectorAll(':scope > button')].find(b=>b.textContent==='Xem phương án trên bản đồ');if(choose){choose.classList.add('route-select-action');choose.textContent='Xem trên bản đồ'}
   const start=[...card.querySelectorAll(':scope > button')].find(b=>b.textContent==='Bắt đầu hành trình');const more=document.createElement('details');more.className='route-more';more.append(txt('summary','Chi tiết hành trình'));
   for(const child of [...card.children]){if(child===oldTitle||child===choose||child===start)continue;if(child.matches('details'))child.open=false;more.append(child)}
   card.insertBefore(summary(r),choose||start||null);card.append(more);if(start)card.append(start);card.setAttribute('aria-label',`Phương án ${i+1}, ${Math.ceil(r.total_time)} phút`);
  });paintAlternatives();root.scrollIntoView({block:'start',behavior:'smooth'});return ret;
 };
 const baseDraw=draw;draw=function(r){const ret=baseDraw(r);paintAlternatives();return ret};
 const baseInvalidate=invalidate;invalidate=function(){alternatives=[];cards=[];clearAlternatives();return baseInvalidate()};
 // Existing route-explorer remains available, but doesn't mix its map with alternative paths.
 $('lineMap').addEventListener('click',()=>{alternatives=[];cards=[];clearAlternatives()});
 window.addEventListener('resize',resize);
})();
