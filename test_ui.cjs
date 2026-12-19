const assert=require('node:assert')
class El{
 setAttribute(){}
 querySelectorAll(){return this.children.slice(1)}
 constructor(){this.classList={toggle(){}};this.children=[];this.dataset={};this.value=''}
 append(el){this.children.push(el); this.firstChild=this.children[0]}
 add(el){this.append(el)}
 get length(){return this.children.length}
}
const els={}, buttons=[], sent=[]
const document={createElement(type){const el=new El(); if(type==='button')buttons.push(el);return el},
 querySelector(sel){return els[sel]??=new El()},querySelectorAll(sel){return sel.includes('data-setting')?[]:buttons}}
const Option=class{},location={},sessionStorage={},setTimeout=()=>{},setInterval=()=>{}
const fetch=async (url,req)=>{sent.push(JSON.parse(req.body));return {json:async()=>({active:true,maps:['fy_pool_day','de_dust2'],lines:[]})}}
eval(require('fs').readFileSync('ui.js','utf8')+`
setImmediate(()=>{
assert.equal(ballot[0].length,3)
for(const cmd of ['yb add_ct','yb_quota 9','sv_alltalk 1','sv_alltalk 0','mp_startmoney 16000']){
 const b=buttons.find(b=>b.dataset.cmd===cmd)
 assert(!b.disabled);b.onclick();assert.equal(sent.at(-1).arg,cmd)
}
ballot[0].value=ballot[1].value='fy_pool_day'
const n=sent.length
$('#voteStart').onclick()
assert.equal(sent.length,n)
ballot[1].value='de_dust2'
$('#voteStart').onclick()
assert.equal(sent.at(-1).arg,'amx_votemap fy_pool_day de_dust2')
console.log(buttons.length,'quick buttons and vote OK')
})`)

const window={devicePixelRatio:1}
const context={scale(){},fillText(){},fillRect(){},beginPath(){},moveTo(){},lineTo(){},stroke(){}}
El.prototype.getContext=()=>context
El.prototype.replaceChildren=function(){this.children=[]}
El.prototype.insertRow=function(){const row=new El();this.append(row);return row}
El.prototype.insertCell=function(){const cell=new El();this.append(cell);return cell}
const sample={now:1000,active:true,uptime:65,history:[[997,100],[1000,50]],fps:50,cpu:15,ram:110,
 players:[{name:'Test',ping:111,loss:2}],warnings:['FPS'],errors:[]}
const renderCode=require('fs').readFileSync('ui.js','utf8').split('function drawTrend')[1].split("$('#performance').onclick")[0]
eval(`(async()=>{
const fetch=async()=>({ok:true,json:async()=>sample})
const $=document.querySelector
$('#trend').clientWidth=700
function drawTrend${renderCode}
await loadPerformance()
assert.equal($('#pfps').textContent,'50')
assert.equal($('#network').children.length,1)
assert.equal($('#puptime').textContent,'00:01:05')
assert($('#range').textContent.includes('75.0'))
sample.fps=null
sample.players=null
await loadPerformance()
assert.equal($('#pfps').textContent,'—')
assert.equal($('#network').children.length,0)
console.log('Performance view OK')
})()`)

El.prototype.elements=[]
const adminData={active:true,installed:['de_dust2','gg_minidust2'],cycles:{gg:['gg_minidust2']},profile:'classic',players:[{uid:'4',name:'Player',kind:'IP',muted:false,team:'CT'}],
 chat:['Hi'],bans:[],plugins:{pbu_names:true},total:32,missing:['fy_snow'],bots:{yb_quota_mode:'fill',yb_quota:'10'},language:'lt'}
eval(`const $=document.querySelector
${require('fs').readFileSync('admin.js','utf8')}
renderAdmin(adminData)
assert.equal($('#profiles').length,6)
assert.equal($('#profiles').children[4].children.at(-1).textContent,'Žemėlapiai (1)')
assert.equal($('#roster').length,1)
assert.equal($('#roster').firstChild.length,5)
assert.equal($('#botOptions').length,7)
assert.equal($('#chatLog').textContent,'Hi')
assert($('#graphReport').textContent.includes('fy_snow'))
renderAdmin({...adminData,active:false,players:[]})
assert.equal($('#profiles').children.at(-1).firstChild.disabled,false)
$('#rulesDialog').showModal=()=>{}
adminState.fields={
 immunity:{group:'Common',label:'Protection',modes:'dm gg',default:2},
 respawn:{group:'Common',label:'Spawn',modes:'dm gg',default:2},
 kills:{group:'GG',label:'Kills',modes:'gg',default:1},
 nextmap:{group:'GG',label:'Next',modes:'gg',min:0,options:['Repeat','Next'],default:1}}
adminState.weapons=adminState.defaultLevels=['usp','knife']
openRules('gg',{immunity:0,respawn:5,kills:4})
assert.equal(ruleControls.get('kills').value,'4')
assert.equal(ruleControls.get('immunity').value,'0')
assert.equal(ruleControls.get('nextmap').value,'1')
assert.equal($('#levelRows').children.length,2)
$('#levelAdd').onclick()
assert.equal(weaponOrder.length,3)
openRules('dm',{immunity:3,respawn:4})
assert.equal(ruleControls.has('kills'),false)
assert.equal($('#levels').hidden,true)
assert.equal(ruleControls.get('respawn').value,'4')
console.log('Administration view OK')`)

// A server without a client ZIP must still advertise the game endpoint.
;(async function testLive(){
  const vm=require('node:vm')
  const source=require('fs').readFileSync('live.js','utf8')
  for(const hidden of [true,false]){
    const elements={'#download':{hidden},tbody:{rows:[],replaceChildren(){},insertRow(){return {insertCell(){return {}}}}}}
    const query=s=>elements[s]??={}
    let copied, payload={online:true,timestamp:1000,seconds:150,address:''}
    const context=vm.createContext({
      document:{querySelector:query},location:{hostname:'cs.example.org',port:'8085'},
      navigator:{clipboard:{writeText:async text=>{copied=text}}},
      fetch:async()=>({ok:true,json:async()=>({...payload}),headers:{get:()=>new Date(1000000).toUTCString()}}),
      setInterval(){},setTimeout(){},AbortSignal
    })
    vm.runInContext(source,context)
    await new Promise(resolve=>setImmediate(resolve))
    assert.equal(query('#address').textContent,'cs.example.org:27015')
    assert.equal(query('#host').textContent,'cs.example.org:27015')
    await query('button').onclick()
    assert.equal(copied,'connect cs.example.org:27015')
    payload.address='play.example.org:27016'
    payload.timestamp=950
    await vm.runInContext('refresh()',context)
    assert.equal(query('#badge').textContent,'● OFFLINE')
    assert.equal(query('code').textContent,'connect play.example.org:27016')
    await query('button').onclick()
    assert.equal(copied,'connect play.example.org:27016')
  }
  console.log('Live address and clipboard OK with and without ZIP')
})()
