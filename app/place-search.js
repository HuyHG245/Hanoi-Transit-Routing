/* Single search controller for both endpoints. No automatic GPS requests. */
(function(){
 const fields=[['origin','os'],['destination','ds']], controllers={};
 const AUTO_DELAY=900, LOCAL_DELAY=180;
 const validCoordinate=q=>/^\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)\s*,\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)\s*$/.test(q);
 const queryKey=q=>q.trim().replace(/\s+/g,' ').toLocaleLowerCase('vi');
 function read(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}
 function write(key,value){try{localStorage.setItem(key,JSON.stringify(value))}catch{}}
 const historyKey='htr_search_history_v1';
 let history=read(historyKey,[]);if(!Array.isArray(history))history=[];
 history=history.filter(validItem).slice(0,10);
 $('rememberSearch').checked=read('htr_search_remember_v1',false)===true;
 $('autoPlaces').checked=read('htr_search_auto_v1',true)!==false;
 if(!$('rememberSearch').checked){history=[];write(historyKey,history)}
 function validItem(s){return s&&typeof s.name==='string'&&Number.isFinite(s.lat)&&Number.isFinite(s.lon)&&s.lat>=20.5&&s.lat<=21.5&&s.lon>=105&&s.lon<=106.5}
 function distinct(items){let seen=new Set();return items.filter(validItem).filter(s=>{let k=queryKey(s.name)+'|'+s.lat.toFixed(5)+'|'+s.lon.toFixed(5);if(seen.has(k))return false;seen.add(k);return true})}
 function save(s){if(!$('rememberSearch').checked)return;history=distinct([{name:s.name,address:s.address||'',lat:s.lat,lon:s.lon,kind:s.kind,source:s.source,id:s.id},...history]).slice(0,10);write(historyKey,history)}
 $('rememberSearch').onchange=()=>{write('htr_search_remember_v1',$('rememberSearch').checked);if(!$('rememberSearch').checked){history=[];write(historyKey,history);for(const c of Object.values(controllers))c.hideHistory()}};
 $('clearSearchHistory').onclick=()=>{history=[];write(historyKey,history);for(const c of Object.values(controllers))c.hideHistory();$('status').textContent='Đã xóa lịch sử tìm kiếm.'};
 for(const [id,boxId] of fields){
  const input=$(id),box=$(boxId);let epoch=0,timers=[],requests=[],local=[],places=[],warnings=[],pendingLocal=false,pendingPlaces=false,historyMode=false;
  input.setAttribute('aria-controls',boxId);input.setAttribute('aria-expanded','false');box.setAttribute('role','region');box.setAttribute('aria-label','Kết quả tìm kiếm '+(id==='origin'?'điểm đi':'điểm đến'));
  function clear(){epoch++;timers.forEach(clearTimeout);requests.forEach(c=>c.abort());timers=[];requests=[];local=[];places=[];warnings=[];pendingLocal=pendingPlaces=historyMode=false;box.replaceChildren();input.setAttribute('aria-expanded','false')}
  function select(s){if(id==='origin')resetLocationChoice();setPoint(id,[s.lat,s.lon],s.name);pick=null;save(s);if(map)map.setView([s.lat,s.lon],Math.max(14,map.getZoom()));$('status').textContent='Đã chọn '+(id==='origin'?'điểm đi: ':'điểm đến: ')+s.name;input.focus();}
  function group(label,items){if(!items.length)return;box.append(txt('div',label,'search-group'));for(const s of items){let b=txt('button','','search-result');b.type='button';let ico=txt('span',s.kind==='stop'?'▣':'⌖','search-symbol');ico.setAttribute('aria-hidden','true');let text=txt('span','','search-text');text.append(txt('strong',s.name));let subtitle=s.kind==='stop'?'Trạm giao thông'+(s.id?' · '+s.id:''):(s.address&&s.address!==s.name?s.address+' · '+(s.source||'TomTom'):'Địa điểm · '+(s.source||'TomTom'));text.append(txt('small',subtitle));b.append(ico,text);b.onclick=()=>select(s);box.append(b)}}
  function render(){box.replaceChildren();if(historyMode){group('Đã tìm gần đây',history);input.setAttribute('aria-expanded',String(!!box.childElementCount));return}
   let all=distinct([...places,...local]);group('Địa điểm',all.filter(s=>s.kind!=='stop'));group('Điểm dừng · Buýt / Metro',all.filter(s=>s.kind==='stop'));
   if(pendingLocal||pendingPlaces)box.append(txt('div',pendingPlaces?'Đang tìm địa điểm…':'Đang tìm trạm…','search-message'));
   if(warnings.length)box.append(txt('div',warnings.join(' · '),'search-message warning'));
   if(!all.length&&!pendingLocal&&!pendingPlaces&&!warnings.length)box.append(txt('div','Không tìm thấy kết quả. Thử tên đầy đủ, địa chỉ hoặc chọn trên bản đồ.','search-message'));
   input.setAttribute('aria-expanded',String(!!box.childElementCount));
  }
  function start(manual=false){clear();const q=input.value.trim(),rev=revisions[id],token=epoch;if(q.length<2||validCoordinate(q))return;const auto=!manual&&$('autoPlaces').checked&&q.length>=4;pendingLocal=true;pendingPlaces=manual||auto;render();
   const current=()=>token===epoch&&rev===revisions[id]&&input.value.trim()===q;
   async function load(source){if(!current())return;const c=new AbortController();requests.push(c);const timeout=setTimeout(()=>c.abort(),8000);try{const params=new URLSearchParams({q,source,auto:manual?'0':'1'});if(typeof currentFix!=='undefined'&&currentFix&&Number.isFinite(currentFix.lat)&&Number.isFinite(currentFix.lon)){params.set('lat',currentFix.lat.toFixed(2));params.set('lon',currentFix.lon.toFixed(2))}const res=await fetch('/api/search?'+params,{signal:c.signal}),d=await res.json();if(!current())return;if(!res.ok)throw Error(d.error||'Không tìm được kết quả');if(source==='local'){local=Array.isArray(d.stops)?d.stops:[];places=Array.isArray(d.offline_places)?d.offline_places:[]}else{places=[...(Array.isArray(d.offline_places)?d.offline_places:[]),...(Array.isArray(d.places)?d.places:[])];if(d.warning)warnings.push(d.warning)}}catch(e){if(current())warnings.push(source==='local'?'Không tải được danh sách trạm.':'TomTom chưa phản hồi; thử lại hoặc chọn trạm.')}finally{clearTimeout(timeout);if(current()){if(source==='local')pendingLocal=false;else pendingPlaces=false;render()}}}
   timers.push(setTimeout(()=>load('local'),manual?0:LOCAL_DELAY));if(pendingPlaces)timers.push(setTimeout(()=>load('places'),manual?0:AUTO_DELAY));
  }
  input.addEventListener('input',e=>{delete chosen[id];revisions[id]++;if(id==='origin')$('originFix').textContent='';invalidate();if(map&&markers[id]){map.removeLayer(markers[id]);delete markers[id]}if(e.isComposing)clear();else start()});
  input.addEventListener('compositionend',()=>start());
  input.addEventListener('focus',()=>{if(!input.value.trim()&&history.length&&$('rememberSearch').checked){clear();historyMode=true;render()}});
  input.addEventListener('keydown',e=>{if(e.isComposing)return;if(e.key==='Escape'){clear();e.preventDefault()}else if(e.key==='ArrowDown'){const first=box.querySelector('button');if(first){e.preventDefault();first.focus()}}else if(e.key==='Enter'&&input.value.trim().length>=2&&!validCoordinate(input.value)){e.preventDefault();start(true)}});
  box.addEventListener('keydown',e=>{const buttons=Array.from(box.querySelectorAll('button')),i=buttons.indexOf(e.target);if(e.key==='Escape'){clear();input.focus();e.preventDefault()}else if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();const next=i+(e.key==='ArrowDown'?1:-1);if(next<0)input.focus();else buttons[Math.min(next,buttons.length-1)]?.focus()}});
  $(id+'Places').onclick=()=>start(true);
  controllers[id]={clear,hideHistory:()=>{if(historyMode)clear()}};
 }
 window.HtrSearchCancel=id=>controllers[id]?.clear();
 $('autoPlaces').onchange=()=>{write('htr_search_auto_v1',$('autoPlaces').checked);Object.values(controllers).forEach(c=>c.clear());$('status').textContent=$('autoPlaces').checked?'Đã bật gợi ý địa điểm tự động.':'Đã tắt gợi ý TomTom tự động; vẫn có thể tìm bằng nút Tìm địa điểm.'};
 window.addEventListener('pagehide',()=>Object.values(controllers).forEach(c=>c.clear()));
 document.addEventListener('pointerdown',e=>{for(const [id,box] of fields)if(!$(id).contains(e.target)&&!$(box).contains(e.target)&&!$(id+'Places').contains(e.target))controllers[id].clear()});
})();
