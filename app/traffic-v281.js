/* Only matched flow samples on the itinerary actually drawn on the map.
 * Never paint a viewport's incident list over a selected route. The separate
 * followed-route advisory feature remains available in its own panel. */
let sampleLayer=null,trafficRouteOnMap=null;
function routeSlowSamples(r){
 if(!r?.found||r.offline_saved||!r.live_requested)return [];
 const legs=(r.segments||[]).filter(s=>s.mode==='bus');
 return (r.traffic_samples||[]).filter(t=>Number.isFinite(t.factor)&&t.factor>1.05&&
  Number.isInteger(t.edge)&&Array.isArray(t.points)&&t.points.length>=2&&
  t.points.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=90&&Math.abs(p[1])<=180)&&
  legs.some(s=>s.pattern===t.pattern&&s.start_index<=t.edge&&t.edge<s.end_index));
}
function clearTrafficLayers(){if(sampleLayer)sampleLayer.clearLayers();$('incidentStatus').textContent='';$('clearTraffic').disabled=true;}
function syncTrafficControls(){ $('trafficIncidents').disabled=!map||!trafficRouteOnMap?.live_requested||!!trafficRouteOnMap?.offline_saved; }
function showRouteTraffic(r){
 clearTrafficLayers();if(!map||!r?.found||r.offline_saved||!r.live_requested)return;
 if(!sampleLayer)sampleLayer=L.layerGroup().addTo(map);
 const samples=routeSlowSamples(r);
 for(const s of samples){const heavy=s.factor>1.4;L.polyline(s.points,{color:heavy?'#d32f2f':'#e58a20',weight:8,opacity:.95}).addTo(sampleLayer).bindTooltip(txt('span',heavy?'Ùn tắc nặng (mẫu TomTom)':'Di chuyển chậm (mẫu TomTom)'));}
 $('clearTraffic').disabled=!samples.length;
 $('incidentStatus').textContent=samples.length?`${samples.length} đoạn chậm trên lộ trình (mẫu TomTom).`:'Chưa có mẫu ùn tắc khớp lộ trình; không khẳng định đường thông thoáng.';
}
$('clearTraffic').onclick=clearTrafficLayers;
$('trafficIncidents').onclick=()=>showRouteTraffic(trafficRouteOnMap);
const trafficDraw=draw;draw=function(r){clearTrafficLayers();trafficRouteOnMap=null;const value=trafficDraw(r);if(r?.found&&!r.offline_saved&&r.live_requested){trafficRouteOnMap=r;showRouteTraffic(r);}syncTrafficControls();return value;};
const prevInvalidate=invalidate;invalidate=function(){trafficRouteOnMap=null;clearTrafficLayers();syncTrafficControls();return prevInvalidate();};
syncTrafficControls();
