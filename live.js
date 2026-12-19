const $ = s=>document.querySelector(s)
let end
const defaultAddress = location.hostname ? location.hostname + ':27015' : ''
let gameAddress = defaultAddress
function clock(){
  if (end == null) return
  const seconds = Math.max(0,Math.ceil((end-Date.now())/1000))
  $('#clock').textContent = [Math.floor(seconds/60),seconds%60].map(n=>String(n).padStart(2,'0')).join(':')
}
function render(d){
  $('#badge').className = d.online?'on':''
  $('#badge').textContent = d.online?'● ONLINE':d.error?'● NĖRA RYŠIO':'● OFFLINE'
  const hostname = d.name?.trim() || 'CS 1.6'
  $('h1').textContent = hostname
  $('#name').textContent = hostname
  document.title = hostname === 'CS 1.6' ? hostname : hostname + ' · CS 1.6'
  $('#map').textContent = d.map || '—'
  $('#nextmap').textContent = d.nextmap || '—'
  $('#players').textContent = d.players_bots || '—'
  $('#clock').textContent = d.timeleft || '—'
  end = d.seconds>=0 ? Date.now()+d.seconds*1000 : null
  clock()
  const body = $('tbody')
  body.replaceChildren()
  for (const p of d.playerlist || []){
    const row = body.insertRow()
    const player = row.insertCell()
    player.textContent = p.name
    if (p.bot && d.showBots) {
      const label = document.createElement('span')
      label.textContent = 'BOT'
      player.append(' ', label)
    }
    const tag = document.createElement('span')
    tag.className = tag.textContent = p.team
    row.insertCell().append(tag)
    row.insertCell().textContent = p.score
  }
  if (!body.rows.length){
    const cell = body.insertRow().insertCell()
    cell.colSpan = 3
    cell.textContent = d.online?'Nėra žaidėjų':'Nėra šviežių serverio duomenų'
  }
  if(!d.error) gameAddress = d.address?.trim() || defaultAddress
  $('#address').textContent = $('#host').textContent = gameAddress
  $('code').textContent = gameAddress ? 'connect '+gameAddress : 'Adresas nenurodytas'
  $('button').disabled = !gameAddress
  $('#updated').textContent = d.timestamp?'Atnaujinta '+new Date(d.timestamp*1000).toLocaleTimeString('lt-LT'):''
}
async function refresh(){
  try{
    const response = await fetch('/status',{cache:'no-store',signal:AbortSignal.timeout(6000)})
    if(!response.ok) throw Error()
    let data = await response.json()
    const serverTime = Date.parse(response.headers.get('Date')) || Date.now()
    if (data.online && (!data.timestamp || Math.abs(serverTime-data.timestamp*1000)>15000))
      data = {online:false,address:data.address}
    if (data.online)
      data.seconds = data.seconds < 0 ? -1 : Math.max(0,data.seconds-(serverTime/1000-data.timestamp))
    render(data)
  }catch{render({error:true})}
  setTimeout(refresh,5000)
}
$('button').onclick = async function(){
  try{
    await navigator.clipboard.writeText($('code').textContent)
    this.textContent='Nukopijuota ✓'
  }catch{
    window.getSelection().selectAllChildren($('code'))
    this.textContent='Ctrl+C'
  }
  setTimeout(()=>this.textContent='Kopijuoti',1800)
}
$('button').disabled = true
setInterval(clock,1000)
refresh()
