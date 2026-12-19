const profiles={
  classic:['Classic Public','de_dust2','Klasikinės komandos ir užduotys'],
  small:['Small Maps','fy_pool_day','Mažų žemėlapių rotacija'],
  awp:['AWP Only','awp_india','Žala tik su AWP'],
  dm:['Deathmatch','de_dust2','Komandinis žaidimas'],
  gg:['GunGame','gg_minidust2','Keičiama ginklų seka'],
  private:['Private','de_dust2','Klasikinis žaidimas su slaptažodžiu']
}
let adminSeq=0, adminState
const notifyAdmin=text=>$('#feedback').textContent=text
async function manageServer(arg={type:'read'}){
  const n=++adminSeq
  try{
    const response=await fetch('/api',{method:'POST',headers:{Authorization:'Bearer '+sessionStorage.keyCS},
      body:JSON.stringify({op:'manage',arg})})
    const data=await response.json()
    if(!response.ok || data.error) throw Error(data.error||'Nėra ryšio')
    if(n===adminSeq) renderAdmin(data)
    if(arg.type!=='read') notifyAdmin(['chat','player'].includes(arg.type)?'Veiksmas perduotas serveriui.':'Išsaugota.')
    if(['profile','cycle'].includes(arg.type)) api()
    return true
  }catch(e){notifyAdmin(e.message);return false}
}
function adminButton(label,action){
  const button=document.createElement('button')
  button.textContent=label
  button.onclick=action
  return button
}
function lineAt(target,label){
  const row=document.createElement('div')
  const name=document.createElement('strong')
  name.textContent=label
  row.append(name)
  $(target).append(row)
  return row
}
function renderAdmin(d){
  const changed=key=>JSON.stringify(d[key])!==JSON.stringify(adminState?.[key])
  if(changed('profile')||changed('active')||changed('rules')||changed('cycles')){
    $('#activeMode').textContent=profiles[d.profile][0]
    $('#profiles').replaceChildren()
    for(const [key,[title,defaultMap,info]] of Object.entries(profiles)){
      const maps=d.cycles?.[key]
      const map=maps?.[0]||defaultMap
      const button=adminButton(title,()=>{
        let value=''
        if(key==='private'){
          $('#privateDialog').showModal()
          return
        }
        if(d.active&&!confirm('Nutraukti dabartinį žaidimą ir įkelti '+map+'?'))return
        manageServer({type:'profile',key,value})
      })
      const note=document.createElement('div')
      note.textContent=info
      button.append(note)
      button.setAttribute('aria-pressed',String(d.profile===key))
      button.disabled=maps?.length===0 || d.active&&(key==='private'||d.profile==='private')
      const rules=d.rules?.[key]
      const card=document.createElement('div')
      card.append(button)
      if(rules){
        note.textContent='Atgimimas '+rules.respawn+' s · Apsauga '+rules.immunity+' s'+
          (key==='gg'?' · Lygių '+rules.levels.length+' · Nukovimų lygiui '+rules.kills+(rules.nextmap?' · Po pergalės kitas žemėlapis':' · Kartoti žemėlapį'):'')
        const edit=adminButton('Redaguoti taisykles',()=>openRules(key,rules))
        edit.setAttribute('aria-label','Redaguoti '+title)
        card.append(edit)
      }
      if(maps){
        const list=adminButton('Žemėlapiai ('+maps.length+')',()=>openCycle(key))
        list.setAttribute('aria-label',title+' žemėlapiai')
        card.append(list)
      }
      $('#profiles').append(card)
    }
    for(const el of $('#sendChat').elements) el.disabled=!d.active
  }
  if(changed('players')||changed('active')){
    $('#roster').textContent=d.players.length?'':d.active?'Žaidėjų nėra arba laukiama įskiepio.':'Žaidimas sustabdytas.'
    for(const p of d.players){
      const row=lineAt('#roster',p.name+' · '+p.team+(p.kind==='BOT'?' · BOT':''))
      const actions=[['kick','Kick'],['slay','Slay'],[p.muted?'unmute':'mute',p.muted?'Unmute':'Mute']]
      if(p.kind!=='BOT') actions.push(['ban','Ban'])
      for(const [value,title] of actions) row.append(adminButton(title,()=>{
        const minutes=Number($('#duration').value)
        const extra=value==='ban'?' · '+minutes+' min. · '+(p.kind==='IP'?'IP blokavimas gali paveikti kitus šio tinklo žaidėjus.':'Steam ID'):''
        if(!confirm(title+' · '+p.name+extra+'?'))return
        manageServer({type:'player',key:p.uid,name:p.name,value,minutes})
      }))
    }
  }
  if(changed('bans')){
    $('#banList').textContent=d.bans.length?'':'Aktyvių blokavimų nėra.'
    for(const b of d.bans) lineAt('#banList',b.name+' · '+b.kind+' · iki '+new Date(b.until*1000).toLocaleString('lt-LT'))
      .append(adminButton('Atblokuoti',()=>manageServer({type:'unban',key:b.id})))
  }
  if(changed('chat')){
    $('#chatLog').textContent=d.chat.join('\n')||'Viešų žinučių nėra.'
    $('#chatLog').scrollTop=$('#chatLog').scrollHeight
  }
  if(changed('bots')||changed('language')||changed('active')){
    $('#botOptions').replaceChildren()
    const options=[
      ['yb_quota_mode','Skaičiavimas',{fill:'Papildyti iki tikslo',normal:'Fiksuota'}],
      ['yb_quota',d.bots.yb_quota_mode==='fill'?'Žmonės + botai':'Botai',Array.from({length:17},(_,i)=>i)],
      ['yb_join_after_player','Kai nėra žmonių',['Palikti botus','Išjungti botus']],
      ['yb_difficulty_auto','Sudėtingumas',['Rankinis','Automatinis']],
      ['yb_difficulty','Pradinis lygis',['Lengviausias','Lengvas','Vidutinis','Sunkus','Ekspertas']],
      ['yb_chat','Botų pokalbiai',['Išjungti','Įjungti']],
      ['language','Pokalbių kalba',{lt:'Lietuvių',en:'Anglų'}]]
    for(const [key,title,values] of options){
      const label=document.createElement('label')
      label.textContent=title
      const menu=document.createElement('select')
      for(const [id,text] of Object.entries(values)) menu.add(new Option(text,id))
      menu.value=key==='language'?d.language:d.bots[key]
      menu.disabled=d.active&&key==='language'
      menu.onchange=async()=>{
        const ok=await manageServer(key==='language'?{type:'language',key:menu.value}:{type:'bot',key,value:menu.value})
        if(!ok) adminState=undefined
      }
      label.append(menu)
      $('#botOptions').append(label)
    }
    $('#botHint').textContent='Pokalbių kalbą keisk sustabdęs žaidimą. Vardai keičiami atskirai.'
  }
  $('#graphReport').textContent=(d.total-d.missing.length)+' iš '+d.total+' turi navigacijos failus.'+
    (d.missing.length?' Trūksta · '+d.missing.join(', ')+'. YaPB analizuos užkrovus žemėlapį.':'')
  if(changed('plugins')){
    $('#extensions').replaceChildren()
    for(const [key,on] of Object.entries(d.plugins)){
      const btn=adminButton(on?'Įjungta':'Išjungta',()=>manageServer({type:'toggle',key}))
      btn.setAttribute('aria-pressed',String(on))
      lineAt('#extensions',key).append(btn)
    }
  }
  adminState=d
}
$('#sendChat').onsubmit=async e=>{
  e.preventDefault()
  const msg=$('#sendChat input')
  if(await manageServer({type:'chat',value:msg.value})) msg.value=''
}
$('#uploadMap').onclick=async()=>{
  const file=$('#bsp').files[0]
  if(!file || file.size>32*1024*1024) return notifyAdmin('Pasirink .bsp iki 32 MiB.')
  try{
    const res=await fetch('/upload',{method:'POST',headers:{Authorization:'Bearer '+sessionStorage.keyCS,'X-Map':file.name.toLowerCase()},body:file})
    const data=await res.json()
    if(!data.ok) throw Error(data.error)
    notifyAdmin('Žemėlapis įkeltas. Priskirk jį profiliui ir atnaujink FastDL.')
    manageServer()
  }catch(e){notifyAdmin(e.message)}
}
$('#adminTab').onclick=()=>tab(false,false,false,true)
setInterval(()=>{if(!$('#adminPage').hidden)manageServer()},3000)

$('#dismiss').onclick=()=>$('#privateDialog').close()
$('#privateDialog').onclose=()=>$('#privateForm').reset()
$('#privateForm').onsubmit=e=>{
  e.preventDefault()
  const value=$('#privateKey').value
  $('#privateDialog').close()
  manageServer({type:'profile',key:'private',value})
}

let editedProfile, ruleControls, weaponOrder
function weaponMenu(names,current){
  const menu=document.createElement('select')
  for(const name of names)menu.add(new Option(name.toUpperCase(),name))
  menu.value=current
  return menu
}
function drawLevels(){
  const target=$('#levelRows')
  target.replaceChildren()
  weaponOrder.forEach((gun,i)=>{
    const row=document.createElement('div')
    const number=document.createElement('span')
    number.textContent=i+1
    const select=weaponMenu(adminState.weapons,gun)
    select.setAttribute('aria-label','Lygis '+(i+1))
    select.onchange=()=>{weaponOrder[i]=select.value}
    row.append(number,select)
    for(const [text,delta,title] of [['↑',-1,'Aukštyn'],['↓',1,'Žemyn'],['×',0,'Pašalinti']]){
      const button=adminButton(text,()=>{
        if(delta) [weaponOrder[i],weaponOrder[i+delta]]=[weaponOrder[i+delta],weaponOrder[i]]
        else weaponOrder.splice(i,1)
        drawLevels()
      })
      button.type='button'
      button.setAttribute('aria-label',title+' · '+(i+1))
      button.disabled=delta? !weaponOrder[i+delta] : weaponOrder.length===1
      row.append(button)
    }
    target.append(row)
  })
  $('#levelAdd').disabled=weaponOrder.length>=32
  $('#levelTitle').textContent='Ginklų seka · '+weaponOrder.length+' lyg.'
}
function filterRules(){
  const query=$('#rulesSearch').value.trim().toLowerCase()
  let visible=0
  for(const group of $('#ruleGroups').children){
    let count=0
    for(const label of group.querySelectorAll('label')){
      label.hidden=!label.dataset.search.includes(query)
      if(!label.hidden) count++
    }
    group.hidden=!count
    if(query && count)group.open=true
    visible+=count
  }
  $('#levels').hidden=editedProfile!=='gg'||!!query&&!('ginklų seka lygiai levels'.includes(query))
  $('#ruleCount').textContent=visible+' iš '+ruleControls.size
}
function editFields(rules){
  const groups=new Map()
  ruleControls=new Map()
  $('#ruleGroups').replaceChildren()
  for(const [key,f] of Object.entries(adminState.fields)){
    if(!f.modes.split(' ').includes(editedProfile))continue
    if(!groups.has(f.group)){
      const details=document.createElement('details'), summary=document.createElement('summary')
      details.open=groups.size<2
      summary.textContent=f.group
      details.append(summary)
      groups.set(f.group,details)
      $('#ruleGroups').append(details)
    }
    const label=document.createElement('label')
    label.dataset.search=[f.group,f.label,key].join(' ').toLowerCase()
    const title=document.createElement('div')
    title.textContent=f.label
    const hint=document.createElement('small')
    hint.textContent=(f.options?'':f.min+'–'+f.max+' · ')+key
    title.append(hint)
    const control=document.createElement(f.options?'select':'input')
    control.id='rule-'+key
    if(f.options){
      if(f.default===null)control.add(new Option('Kaip serveryje',''))
      f.options.forEach((text,i)=>control.add(new Option(text,String(i+f.min))))
    }else{
      control.type='number'
      control.min=f.min
      control.max=f.max
      control.step=f.step
      control.required=f.default!==null
      control.placeholder=f.default===null?'Kaip serveryje':''
      control.oninvalid=()=>{
        $('#rulesSearch').value=''
        filterRules()
        groups.get(f.group).open=true
      }
    }
    control.value=String(rules[key]??f.default??'')
    label.append(title,control)
    groups.get(f.group).append(label)
    ruleControls.set(key,control)
  }
  $('#rulesSearch').value=''
  if(editedProfile==='gg'){
    weaponOrder=[...(rules.levels||adminState.defaultLevels)]
    drawLevels()
  }
  filterRules()
}
function openRules(key,rules){
  editedProfile=key
  $('#rulesTitle').textContent=profiles[key][0]
  $('#rulesHelp').textContent=''
  editFields(rules)
  $('#rulesDialog').showModal()
  $('#ruleScroll').scrollTop=0
}
$('#rulesSearch').oninput=filterRules
$('#levelAdd').onclick=()=>{weaponOrder.push('knife');drawLevels()}
$('#resetRules').onclick=()=>{
  if(confirm('Atkurti numatytus šio profilio nustatymus? Pokyčiai bus įrašyti tik išsaugojus.'))editFields(adminState.defaults[editedProfile])
}
$('#cancelRules').onclick=()=>$('#rulesDialog').close()
$('#rulesForm').onsubmit=async e=>{
  e.preventDefault()
  const value={}
  for(const [key,input] of ruleControls)value[key]=input.value===''?null:Number(input.value)
  if(editedProfile==='gg')value.levels=weaponOrder
  if(await manageServer({type:'rules',key:editedProfile,value})){
    $('#rulesDialog').close()
    notifyAdmin('Išsaugota. Taisyklės įsigalios kitą kartą įkėlus profilio žemėlapį.')
  }else $('#rulesHelp').textContent=$('#feedback').textContent
}

let cycleKey
function checkedMaps(){
  return Array.from(document.querySelectorAll('#cycleList input:checked'),box=>box.value)
}
function updateCycle(){
  const start=$('#cycleStart'), previous=start.value, names=checkedMaps()
  start.replaceChildren()
  for(const name of names) start.add(new Option(name,name))
  if(names.includes(previous))start.value=previous
  $('#cycleCount').textContent='Pasirinkta '+names.length+' iš '+adminState.installed.length
  $('#cycleSave').disabled=!names.length||names.length>256
}
function openCycle(key){
  cycleKey=key
  const chosen=new Set(adminState.cycles[key])
  $('#cycleTitle').textContent=profiles[key][0]+' · Žemėlapiai'
  $('#cycleFilter').value=''
  $('#cycleStart').replaceChildren()
  $('#cycleList').replaceChildren()
  for(const name of new Set([...chosen,...adminState.installed])){
    const label=document.createElement('label'), box=document.createElement('input')
    box.type='checkbox'
    box.checked=chosen.has(name)
    box.value=name
    box.onchange=updateCycle
    label.append(box,name)
    $('#cycleList').append(label)
  }
  updateCycle()
  $('#cycleDialog').showModal()
}
$('#cycleFilter').oninput=e=>{
  for(const label of document.querySelectorAll('#cycleList label'))
    label.hidden=!label.textContent.toLowerCase().includes(e.target.value.trim().toLowerCase())
}
$('#cycleCancel').onclick=()=>$('#cycleDialog').close()
$('#cycleForm').onsubmit=async e=>{
  e.preventDefault()
  const first=$('#cycleStart').value
  const value=[first,...checkedMaps().filter(m=>m!==first)]
  if(await manageServer({type:'cycle',key:cycleKey,value})){
    $('#cycleDialog').close()
    notifyAdmin('Žemėlapiai išsaugoti. Žaidimo meniu atsinaujins įkėlus kitą žemėlapį.')
  }else $('#cycleCount').textContent=$('#feedback').textContent
}
