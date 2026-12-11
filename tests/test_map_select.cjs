const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const handlers={},chosen={},revisions={origin:0,destination:0},markers={},fields={origin:{},destination:{},status:{}};
let popup=null,resets=0,pending=[];
function txt(tag,value){return {tag,textContent:value,children:[],append(...children){this.children.push(...children)}}}
const map={on(types,fn){for(const t of types.split(' '))handlers[t]=fn},closePopup(){popup=null}};
const L={DomEvent:{disableClickPropagation(){}},popup(){return {setLatLng(){return this},setContent(p){this.panel=p;return this},openOn(){popup=this;return this}}}};
function setPoint(id,p){chosen[id]=p;revisions[id]++;fields[id].value=p.join(',');markers[id]={dragging:{enable(){}},on(t,f){this[t]=f},getLatLng(){return {lat:21.2,lng:105.6}}}}
const context={map,L,txt,$:id=>fields[id],pick:null,markers,revisions,setPoint,resetLocationChoice:()=>resets++,fetch:()=>new Promise(resolve=>pending.push(resolve))};
vm.runInNewContext(fs.readFileSync('app/map-select.js','utf8'),context);
const click=(type,lat,lng)=>handlers[type]({latlng:{lat,lng}});
const reply=(address)=>({ok:true,json:async()=>({address})});
(async()=>{
 click('click',21,105.5);assert.equal(popup.panel.children[2].textContent,'Đi từ đây');assert.equal(Object.keys(chosen).length,0);
 let a=popup.panel.children[2].onclick();assert.equal(chosen.origin.join(','),'21,105.5');assert.equal(resets,1);
 click('contextmenu',21.1,105.7);let b=popup.panel.children[3].onclick();assert.equal(chosen.destination.join(','),'21.1,105.7');assert.equal(resets,1);
 pending.shift()(reply('Điểm A'));await a;assert.equal(fields.origin.value,'Điểm A');pending.shift()(reply('Điểm B'));await b;assert.equal(fields.destination.value,'Điểm B');
 click('click',21.3,105.7);let old=popup.panel.children[2].onclick();click('click',21.4,105.8);let newer=popup.panel.children[2].onclick();pending.shift()(reply('Địa chỉ cũ'));await old;assert.equal(fields.origin.value,'21.4,105.8');pending.shift()(reply('Địa chỉ mới'));await newer;assert.equal(fields.origin.value,'Địa chỉ mới');
 console.log('4 direct map-selection scenarios passed');
})().catch(e=>{console.error(e);process.exitCode=1});
