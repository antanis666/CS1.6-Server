const profiles={
  classic:['Classic Public','de_dust2','Klasikinės komandos ir užduotys'],
  small:['Small Maps','fy_pool_day','7 mažų žemėlapių rotacija'],
  awp:['AWP Only','awp_india','Žala tik su AWP'],
  dm:['Deathmatch','de_dust2','Komandos · atgimimas po 2 s'],
  gg:['GunGame','fy_iceworld','9 ginklų lygiai · finišas peiliu'],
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
    if(arg.type==='profile') select.value=profiles[arg.key][1]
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
  if(changed('profile')||changed('active')){
    $('#activeMode').textContent=profiles[d.profile][0]
    $('#profiles').replaceChildren()
    for(const [key,[title,map,info]] of Object.entries(profiles)){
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
      button.disabled=d.active&&(key==='private'||d.profile==='private')
      $('#profiles').append(button)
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
    notifyAdmin('Žemėlapis įkeltas. Jei naudoji FastDL, atnaujink jį su ./cs fastdl.')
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
