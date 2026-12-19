const $ = s => document.querySelector(s)
const log = $('#log'), select = $('aside select'), input = $('input')
const signedIn = !$('#signOut').hidden && location.protocol==='https:'
if (signedIn) {
  delete sessionStorage.keyCS
  $('#signOut').onclick=async()=>{
    const result=await fetch('/logout',{method:'POST'})
    if(result.ok)location.replace('/login')
    else $('#error').textContent='Nepavyko atsijungti.'
  }
}
if (!signedIn && location.hash) {
  sessionStorage.keyCS = location.hash.slice(1)
  history.replaceState(null, '', '/')
}
let active = false, seq = 0, lastCycle, lastProfile
async function api(op='state', arg='') {
  const request = ++seq
  try {
    const response = await fetch('/api', {method:'POST',
      headers:{Authorization:'Bearer '+sessionStorage.keyCS},
      body:JSON.stringify({op,arg})})
    if (response.status===401 && signedIn) return location.replace('/login')
    const data = await response.json()
    if (data.error) throw Error(data.error)
    if (request !== seq && op === 'state') return
    if (op !== 'state') $('#error').textContent = ''
    active = data.active
    if (data.settings) {
      const lan = data.settings.sv_lan === '1'
      $('#mode').textContent = (lan ? 'LAN' : 'Internetas') + ' · UDP 27015'
      $('#networkHint').textContent = active
        ? 'Režimą galima keisti sustabdžius žaidimo serverį.'
        : lan ? 'Vietinis tinklas. Serveris neskelbiamas sąraše.' : 'Viešam žaidimui reikia pasiekiamo UDP 27015.'
      for (const button of document.querySelectorAll('[data-setting]')) {
        const key = button.dataset.setting
        const selected = data.settings[key] === button.value
        button.setAttribute('aria-pressed',String(selected))
        button.disabled = selected || (active && key==='sv_lan')
      }
    }
    $('#state').textContent = active ? '● Veikia' : '○ Sustabdytas'
    $('#state').classList.toggle('on',active)
    if (lastProfile!==data.profile || lastCycle!==JSON.stringify(data.maps)) {
      const previous = lastProfile===data.profile ? select.value : null
      lastProfile=data.profile
      lastCycle=JSON.stringify(data.maps)
      if(select.length){ select.length=0; for(const item of ballot) item.length=1 }
      for (const map of data.maps) for (const menu of [select,...ballot]) menu.add(new Option(map,map))
      select.value = data.maps.includes(previous)?previous:(data.maps[0]||'')
    }
    $('#go').textContent = active ? 'Keisti žemėlapį' : 'Paleisti serverį'
    document.querySelectorAll('[data-cmd], #voteStart, #stop, main form button, main input').forEach(el=>el.disabled=!active)
    const follow = log.scrollHeight-log.scrollTop-log.clientHeight < 45
    const text = data.lines.join('\n') || 'Pasirink žemėlapį ir paleisk serverį.'
    if (text !== log.textContent) {
      log.textContent = text
      if (follow) log.scrollTop = log.scrollHeight
    }
    return true
  } catch(e) {
    $('#error').textContent = e.message
    if (op==='state') $('#state').textContent = 'Nėra ryšio'
  }
}
const groups = [
  ['Serveris', [
    ['Žaidėjai ir ID','status'],['Našumas','stats'],['Naujas startas po 3 s','sv_restartround 3'],
    ['Žemėlapių ciklas','listmaps'],['Kitas žemėlapis','amx_nextmap'],
    ['Pranešti apie RTV','say Nori keisti zemelapi? Rasyk /rtv']]],
  ['YaPB botai', [
    ['Botų sąrašas','yb list'],['Pridėti botą','yb add'],['Pridėti CT','yb add_ct'],
    ['Pridėti T','yb add_t'],['Pašalinti vieną','yb kick'],['Pašalinti visus','yb kickall'],
    ['Nukauti visus botus','yb killall'],['Pagalba','yb help'],
    ['YaPB kvota','yb_quota',[0,2,4,6,8,9,10,12,14,15]],
    ['Sudėtingumas','yb_difficulty',['0 Lengviausias','1 Lengvas','2 Vidutinis','3 Sunkus','4 Ekspertas']],
    ['Botų ginklai','yb weapons',['standard Visi','knife Peiliai','pistol Pistoletai','rifle Šautuvai','sniper Snaiperiniai']],
    ['Botų radijas','yb_radio_mode',['0 Išjungtas','1 Radijas','2 Balsai']]]],
  ['Balsas ir komandos', [
    ['Balso ryšys','sv_voiceenable',['1 Įjungti','0 Išjungti']],
    ['Kas ką girdi','sv_alltalk',['1 Visi visus','0 Tik komanda']],
    ['Žala saviems','mp_friendlyfire',['1 Įjungti','0 Išjungti']],
    ['Komandų balansas','mp_autoteambalance',['1 Įjungti','0 Išjungti']],
    ['Komandų dydžio skirtumas','mp_limitteams',['0 Be ribos',1,2,3]]]],
  ['Laikas ir pinigai', [
    ['Žemėlapis (min.)','mp_timelimit',['0 Be ribos',10,15,20,25,30,45,60]],
    ['Raundas (min.)','mp_roundtime',[1,1.5,2,2.5,3,5]],
    ['Pasiruošimas (s)','mp_freezetime',[0,3,5,6,10,15]],
    ['Bombos laikmatis (s)','mp_c4timer',[20,30,35,40,45]],
    ['Pradiniai pinigai','mp_startmoney',[800,1000,5000,10000,16000]]]],
  ['AMXX ir diagnostika', [
    ['Metamod moduliai','meta list'],['AMXX įskiepiai','amxx plugins'],['AMXX moduliai','amxx modules'],
    ['Žaidėjų teisės','amx_who'],['Perkrauti adminus','amx_reloadadmins'],
    ['RTV slenkstis (%)','pbu_rtv_percent',[50,60,75,100]],
    ['RTV pertrauka (s)','pbu_rtv_cooldown',[30,60,120,180]]]]
]
for (const [title,commands] of groups) {
  const box = document.createElement('details')
  box.open = title==='Serveris'
  box.append(document.createElement('summary'))
  box.firstChild.textContent = title
  for (const [label,cmd,values] of commands) {
    if (values) {
      const field = document.createElement('fieldset')
      const legend = document.createElement('legend')
      legend.textContent = label
      field.append(legend)
      for (const value of values) {
        const [arg,...words] = String(value).split(' ')
        field.append(quickButton(words.join(' ') || arg,cmd+' '+arg))
      }
      field.append(quickButton('Tikrinti',cmd))
      box.append(field)
    } else box.append(quickButton(label,cmd))
  }
  $('#quick').append(box)
}
function quickButton(label,cmd){
  const button = document.createElement('button')
  button.textContent = label
  button.dataset.cmd = button.title = cmd
  button.disabled = true
  return button
}
const ballot = Array.from({length:4},(_,i)=>{
  const menu = document.createElement('select')
  menu.setAttribute('aria-label','Balsavimo variantas '+(i+1))
  menu.add(new Option('Žemėlapis '+(i+1),''))
  $('#ballot').append(menu)
  return menu
})
$('#voteStart').onclick = ()=>{
  const names = ballot.map(el=>el.value).filter(Boolean)
  if (!names.length || new Set(names).size!==names.length) {
    $('#error').textContent = 'Pasirink 1–4 skirtingus žemėlapius.'
    return
  }
  api('cmd','amx_votemap '+names.join(' '))
}

$('#go').onclick = () => active ? api('cmd','changelevel '+select.value) : api('start',select.value)
$('#stop').onclick = () => api('stop')
$('#backup').onclick = () => api('backup')
for (const b of document.querySelectorAll('[data-cmd]')) b.onclick=()=>api('cmd',b.dataset.cmd)
$('form').onsubmit = async e => {
  e.preventDefault()
  if (await api('cmd',input.value)) input.value=''
}
async function poll(){await api(); setTimeout(poll,1200)}
poll()

let results
function renderStats() {
  if (!results) return
  const filter = $('#filter').value
  const players = results.players.filter(p=>filter==='all' || p.bot===(filter==='bot'))
  const totals = new Map()
  const rows = players.map((p,i)=>{
    const row = document.createElement('tr')
    const weapons = Object.entries(p.weapons).sort((a,b)=>b[1]-a[1])
    for (const [gun,n] of weapons) totals.set(gun,(totals.get(gun)||0)+n)
    const best = weapons.length ? weapons[0][0].toUpperCase()+' · '+weapons[0][1] : '—'
    for (const value of [i+1,p.name,p.kills,p.deaths,p.deaths?(p.kills/p.deaths).toFixed(2):'—',best]) {
      row.insertCell().textContent = value
    }
    if (p.bot) {
      const badge = document.createElement('small')
      badge.textContent = ' BOT'
      row.cells[1].append(badge)
    }
    return row
  })
  $('#stats tbody').replaceChildren(...rows)
  $('#count').textContent = players.length
  $('#kills').textContent = players.reduce((sum,p)=>sum+p.kills,0)
  $('#weapon').textContent = [...totals].sort((a,b)=>b[1]-a[1])[0]?.[0].toUpperCase() || '—'
  $('#updated').textContent = players.length ? 'Paskutinis nukovimas serveryje · '+results.latest : 'Šioje grupėje įrašų dar nėra.'
}
async function loadStats() {
  if ($('#stats').hidden) return
  try {
    const response = await fetch('/api',{method:'POST',headers:{Authorization:'Bearer '+sessionStorage.keyCS},body:'{"op":"stats"}'})
    const data = await response.json()
    if (!data.players) throw Error(data.error)
    results = data
    renderStats()
  } catch {
    $('#updated').textContent = 'Statistikos atnaujinti nepavyko. Patikrink ryšį ir ar paleista nauja konsolės versija.'
  }
}
function tab(stats,live=false,perf=false,admin=false) {
  $('#adminPage').hidden=!admin
  $('#adminTab').setAttribute('aria-pressed',String(admin))
  if (admin) manageServer()
  $('#perf').hidden = !perf
  $('#performance').setAttribute('aria-pressed',String(perf))
  if (perf) loadPerformance()
  $('#live').hidden = !live
  $('#now').setAttribute('aria-pressed',String(live))
  $('#stats').hidden = !stats
  $('main').hidden = stats || live || perf || admin
  $('#ranking').setAttribute('aria-pressed',String(stats))
  $('#manage').setAttribute('aria-pressed',String(!stats && !live && !perf && !admin))
  if (stats) loadStats()
}
$('#manage').onclick = ()=>tab(false)
$('#ranking').onclick = ()=>tab(true)
$('#filter').onchange = renderStats
setInterval(loadStats,5000)

$('#now').onclick = ()=>tab(false,true)

function drawTrend(history,now){
  const canvas = $('#trend')
  const width = Math.max(280,canvas.clientWidth), height = 210
  const ratio = window.devicePixelRatio || 1
  canvas.width = width*ratio
  canvas.height = height*ratio
  const ctx = canvas.getContext('2d')
  ctx.scale(ratio,ratio)
  const values = history.map(p=>p[1])
  const ceiling = Math.max(20,Math.ceil(Math.max(0,...values)/20)*20)
  const x = t=>48+(width-68)*(1+(t-now)/600)
  const y = n=>174-150*n/ceiling
  ctx.font = '12px monospace'
  for (let i=0;i<=4;i++){
    const n = ceiling*i/4
    ctx.fillStyle = '#9bafb9'
    ctx.fillText(n,6,y(n)+4)
    ctx.fillStyle = '#29353b'
    ctx.fillRect(48,y(n),width-68,1)
  }
  ctx.fillStyle = '#9bafb9'
  for(const m of [10,5,0]) ctx.fillText(m?'-'+m+' min':'dabar',x(now-m*60)-20,197)
  ctx.strokeStyle = ctx.fillStyle = '#c1fa63'
  ctx.lineWidth = 2
  let prev
  ctx.beginPath()
  for (const [t,fps] of history){
    if (!prev || t-prev>6) ctx.moveTo(x(t),y(fps))
    else ctx.lineTo(x(t),y(fps))
    ctx.fillRect(x(t)-1.5,y(fps)-1.5,3,3)
    prev=t
  }
  ctx.stroke()
  $('#range').textContent = values.length ?
    'Mažiausias '+Math.min(...values)+' · Vidutinis '+(values.reduce((a,b)=>a+b)/values.length).toFixed(1)+' · Didžiausias '+Math.max(...values) :
    'Grafikas atsiras gavus du įskiepio matavimus.'
}
let perfBusy=false
async function loadPerformance(){
  if ($('#perf').hidden || perfBusy) return
  perfBusy=true
  try {
    const response=await fetch('/api',{method:'POST',headers:{Authorization:'Bearer '+sessionStorage.keyCS},
      body:'{"op":"performance"}',signal:AbortSignal.timeout(8000)})
    const data=await response.json()
    if(!response.ok || !data.history) throw Error()
    $('#perfTime').textContent=data.active?'Atnaujinta '+new Date().toLocaleTimeString('lt-LT'):'Serveris sustabdytas'
    if(data.rust){
      const r=data.rust
      $('#perfTime').textContent+=' · Rust · Matavimų '+r.samples+' · Matavimų su FPS kritimu '+r.drops+' · RAM pikas '+r.peak_mib+' MiB'
    }
    for(const [key,unit] of [['fps',''],['cpu',' %'],['ram',' MiB']])
      $('#p'+key).textContent=data[key]==null?'—':data[key]+unit
    const t=data.uptime
    $('#puptime').textContent=data.active?[Math.floor(t/3600),Math.floor(t/60)%60,t%60].map(n=>String(n).padStart(2,'0')).join(':'):'—'
    $('#alerts').textContent=data.warnings.join('\n')
    drawTrend(data.history,data.now)
    const body=$('#network')
    body.replaceChildren()
    for(const player of data.players||[]){
      const row=body.insertRow()
      for(const field of [player.name,player.ping+' ms',player.loss+' %']) row.insertCell().textContent=field
    }
    $('#noPlayers').textContent=!data.players?'Ryšio matavimų nėra.':data.players.length?'':'Prisijungusių žmonių nėra.'
    $('#faults').textContent=data.errors.join('\n')||'Peržiūrėtuose žurnaluose klaidų nerasta.'
  } catch {
    $('#perfTime').textContent='Duomenys neatnaujinti. Patikrink ryšį ir konsolės versiją.'
  } finally {perfBusy=false}
}
$('#performance').onclick=()=>tab(false,false,true)
setInterval(loadPerformance,3000)

for (const button of document.querySelectorAll('button[data-setting]')) {
  button.onclick = async () => {
    const key = button.dataset.setting
    if (key==='sv_lan' && button.value==='0' &&
        !confirm('Kitą kartą paleidus serverį jis bandys registruotis viešame sąraše. Įjungti interneto režimą?')) return
    $('#savedSetting').textContent = ''
    if (await api(key,button.value))
      $('#savedSetting').textContent = 'Išsaugota · '+button.textContent
  }
}
