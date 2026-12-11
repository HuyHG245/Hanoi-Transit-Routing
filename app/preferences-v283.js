/* Opt-in local saved places. No automatic history of GPS fixes. */
let savedPlaces=[];try{savedPlaces=JSON.parse(localStorage.getItem('htr_saved_places')||'[]');if(!Array.isArray(savedPlaces))savedPlaces=[]}catch{}
function renderSaved(){let sel=$('savedPlace');sel.replaceChildren(txt('option','Chọn địa điểm đã lưu'));sel.options[0].value='';savedPlaces.forEach((x,i)=>{if(!x||!Array.isArray(x.point))return;let o=txt('option',x.name);o.value=i;sel.append(o)})}
function persistSaved(){try{localStorage.setItem('htr_saved_places',JSON.stringify(savedPlaces))}catch{}renderSaved()}
$('saveOrigin').onclick=()=>{try{let p=point('origin'),name=prompt('Tên địa điểm muốn lưu (chỉ lưu trên trình duyệt này):',$('origin').value);if(!name?.trim())return;savedPlaces=[...savedPlaces.filter(x=>x.name!==name.trim()),{name:name.trim().slice(0,120),point:p}].slice(-20);persistSaved()}catch(e){$('status').textContent=e.message}};
$('loadSaved').onclick=()=>{let v=$('savedPlace').value;if(v==='')return;let p=savedPlaces[+v];if(!p)return;resetLocationChoice();setPoint('origin',p.point,p.name);if(map)map.setView(p.point,15)};
$('deleteSaved').onclick=()=>{let v=$('savedPlace').value;if(v==='')return;savedPlaces.splice(+v,1);persistSaved()};renderSaved();
