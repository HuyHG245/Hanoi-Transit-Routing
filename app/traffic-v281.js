/* Explicit incident viewport requests and sampled flow visualization, not a citywide speed map. */
let incidentLayer=null, sampleLayer=null, incidentRevision=0;
const categoryNames={1:'Tai nạn',3:'Điều kiện nguy hiểm',6:'Ùn tắc',7:'Đóng làn',8:'Đóng đường',9:'Thi công',11:'Ngập',14:'Xe hỏng'};
function clearTrafficLayers(){incidentRevision++;if(incidentLayer)incidentLayer.clearLayers();if(sampleLayer)sampleLayer.clearLayers();$('incidentStatus').textContent='';$('trafficIncidents').disabled=false}
$('clearTraffic').onclick=clearTrafficLayers;
$('trafficIncidents').onclick=async()=>{
 if(!map){$('incidentStatus').textContent='Bản đồ chưa khả dụng.';return}
 let rev=++incidentRevision,b=map.getBounds(),bbox=[b.getWest(),b.getSouth(),b.getEast(),b.getNorth()];$('trafficIncidents').disabled=true;$('incidentStatus').textContent='Đang lấy sự cố TomTom…';
 if(incidentLayer)incidentLayer.clearLayers();
 try{let res=await fetch('/api/incidents?'+new URLSearchParams({bbox:bbox.join(',')})),data=await res.json();if(rev!==incidentRevision)return;if(!res.ok)throw Error(data.error);
 if(!incidentLayer)incidentLayer=L.layerGroup().addTo(map);
 for(const e of data.incidents){let color=e.category===8?'#9a2020':e.magnitude>=3?'#dc5555':'#d79531';let layer=e.geometry_type==='Point'?L.circleMarker(e.points[0],{radius:7,color,fillOpacity:.8}):L.polyline(e.points,{color,weight:6,opacity:.8});layer.addTo(incidentLayer);let popup=document.createElement('div');popup.append(txt('strong',categoryNames[e.category]||'Sự cố giao thông'));if(e.description)popup.append(txt('p',e.description));if(e.from||e.to)popup.append(txt('p',[e.from,e.to].filter(Boolean).join(' → ')));if(e.delay_seconds!==null)popup.append(txt('p',`Chậm khoảng ${Math.round(e.delay_seconds/60)} phút`));layer.bindPopup(popup)}
 $('incidentStatus').textContent=`TomTom: ${data.incidents.length} sự cố trong vùng truy vấn · ${new Date(data.checked_at).toLocaleTimeString('vi-VN')} · ${data.note}`;
 }catch(e){if(rev===incidentRevision)$('incidentStatus').textContent=e.message}finally{if(rev===incidentRevision)$('trafficIncidents').disabled=false}
};
const previousTrafficSummary=trafficSummary;
trafficSummary=function(meta){previousTrafficSummary(meta);if(sampleLayer)sampleLayer.clearLayers();if(!map||!meta?.samples?.length)return;if(!sampleLayer)sampleLayer=L.layerGroup().addTo(map);for(const s of meta.samples){let color=s.factor>1.4?'#dc5555':s.factor>1.05?'#d79531':'#16a085';L.polyline(s.points,{color,weight:8,opacity:.8,dashArray:'2 5'}).addTo(sampleLayer).bindTooltip(txt('span',`Mẫu khớp TomTom · hệ số ×${s.factor}`))} $('trafficStatus').append(txt('p','Nét chấm: đoạn lấy mẫu khớp (xanh: không tăng thời gian, cam/đỏ: hiệu chỉnh tăng). Không phải lớp tốc độ toàn mạng.','hint'))};
const prevInvalidate= invalidate;
invalidate=function(){if(sampleLayer)sampleLayer.clearLayers();return prevInvalidate()};
