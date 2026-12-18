"""Authenticated panel operations. No player identifiers go to public-state."""
import re
import struct
import time
from pathlib import Path
from settings import GAME, atomic_save

AMX = GAME/'addons/amxmodx'
CFG = AMX/'configs'
YAP = GAME/'addons/yapb'
MODE = CFG/'pbu_mode.ini'
BANS = CFG/'pbu_bans.ini'
ROSTER = AMX/'data/pbu_admin.txt'
PLUGINS = CFG/'plugins.ini'
CHAT = YAP/'conf/lang/en_chat.cfg'
PROFILES = {'classic':'de_dust2','small':'fy_pool_day','awp':'awp_india',
            'dm':'de_dust2','gg':'fy_iceworld','private':'de_dust2'}
TOGGLES = ('AQS','pbu_rtv','pbu_names','pbu_perf','statsx','scrollmsg','imessage','mapchooser')
BOT_KEYS = {'yb_quota_mode':('fill','normal'),'yb_quota':tuple(map(str,range(17))),
            'yb_join_after_player':('0','1'),'yb_difficulty_auto':('0','1'),
            'yb_chat':('0','1'),'yb_difficulty':tuple(map(str,range(5)))}


def mode():
    return MODE.read_text().strip() if MODE.exists() else 'classic'


def bots(key=None,value=None):
    path = YAP/'conf/yapb.cfg'
    text = path.read_bytes().decode('latin1')
    if key is not None:
        if key not in BOT_KEYS or value not in BOT_KEYS[key]:
            raise ValueError('Neteisingas botų nustatymas')
        text,n = re.subn(rf'(?m)^{key}[ \t]+[^\r\n]*',f'{key} "{value}"',text)
        if n!=1:
            raise ValueError('Patikrink yapb.cfg')
        atomic_save(path,text)
    return {
        k:v for k,v in re.findall(r'(?m)^(yb_\w+)[ \t]+"([^"]*)"',text) if k in BOT_KEYS}


def plugin_list():
    lines = PLUGINS.read_text(errors='replace').splitlines()
    return {name:any(re.match(rf'^\s*{name}\.amxx\b',s) for s in lines) for name in TOGGLES}


def toggle(name):
    if name not in TOGGLES or not (AMX/'plugins'/f'{name}.amxx').is_file():
        raise ValueError('Nežinomas įskiepis')
    text = PLUGINS.read_bytes().decode('latin1')
    prefix = ';' if plugin_list()[name] else ''
    result,n = re.subn(rf'(?m)^[ \t]*;?[ \t]*{name}\.amxx\b',prefix+name+'.amxx',text)
    if n!=1:
        raise ValueError('Patikrink plugins.ini')
    atomic_save(PLUGINS,result)


def profile(code, password, active):
    if code not in PROFILES:
        raise ValueError('Nežinomas profilis')
    start = PROFILES[code]
    if not (GAME/'maps'/f'{start}.bsp').is_file():
        raise ValueError('Nėra pradinio žemėlapio')
    if code=='private' or mode()=='private':
        if active:
            raise ValueError('Privačiam režimui pakeisti pirmiausia sustabdyk žaidimą')
        if code=='private' and not re.fullmatch(r'[A-Za-z0-9._-]{8,30}',password):
            raise ValueError('Slaptažodžiui naudok 8–30 lotyniškų raidžių, skaičių arba ._-')
        cfg=GAME/'server.cfg'
        text=cfg.read_bytes().decode('latin1')
        pattern=r'(?m)^sv_password[ \t]+[^\r\n]*'
        if mode()!='private' and re.findall(pattern,text)!=['sv_password ""']:
            raise ValueError('server.cfg jau turi kitą slaptažodžio nustatymą')
        value=password if code=='private' else ''
        text,n=re.subn(pattern,f'sv_password "{value}"',text)
        if n!=1:
            raise ValueError('Patikrink sv_password')
        atomic_save(cfg,text)
        cfg.chmod(0o600)
    atomic_save(MODE,code+'\n')
    return start


def roster():
    players,chat=[],[]
    if not ROSTER.exists() or abs(time.time()-ROSTER.stat().st_mtime)>8:
        return players,chat
    for line in ROSTER.read_text(errors='replace').splitlines():
        if line.startswith('C '):
            chat.append(line[2:])
        if line.startswith('P '):
            _,uid,team,mute,kind,key,name=line.split(' ',6)
            if uid.isdecimal():
                players.append(dict(uid=uid,team={'1':'T','2':'CT'}.get(team,'SPEC'),
                                    muted=mute=='1',kind=kind,key=key,name=name))
    return players,chat


def bans():
    data={}
    if BANS.exists():
        for line in BANS.read_text(errors='replace').splitlines():
            key,until,kind,name=line.split(' ',3)
            if int(until)>time.time():
                data[key]=dict(until=int(until),kind=kind,name=name)
    return data


def write_bans(data):
    text=''.join(f"{key} {b['until']} {b['kind']} {b['name']}\n" for key,b in data.items())
    atomic_save(BANS,text.encode().decode('latin1'))


def snapshot(active,maps):
    players,chat=roster() if active else ([],[])
    for player in players:
        player.pop('key')
    return dict(players=players,chat=chat,active=active,profile=mode(),plugins=plugin_list(),
                bans=[dict(id=k,**v) for k,v in bans().items()],bots=bots(),
                language='lt' if CHAT.read_bytes()==Path('config/lt_chat.cfg').read_bytes() else 'en',
                missing=[m for m in maps if not (YAP/f'data/graph/{m}.graph').is_file()],
                total=len(maps))


def handle(arg,active,command,maps):
    op=arg.get('type','read')
    key=arg.get('key','')
    val=arg.get('value','')
    if op=='profile':
        start=profile(key,val,active)
        if active:
            command('changelevel '+start)
    elif op=='bot':
        bots(key,val)
        if active:
            command(key+' '+val)
    elif op=='language':
        if key not in ('lt','en') or active:
            raise ValueError('Botų pokalbių kalbą keisk prieš paleidimą')
        atomic_save(CHAT,Path(f'config/{key}_chat.cfg').read_bytes().decode('latin1'))
    elif op=='toggle':
        toggle(key)
    elif op=='unban':
        data=bans()
        data.pop(key)
        write_bans(data)
    elif op=='chat':
        if not val.strip() or len(val.encode())>160 or not val.isprintable() or any(c in val for c in '";\\'):
            raise ValueError('Netinkama žinutė')
        command('say "[Admin] '+val+'"')
    elif op=='player':
        if not active:
            raise ValueError('Serveris neveikia')
        p=next((x for x in roster()[0] if x['uid']==key and x['name']==arg.get('name')),None)
        if not p:
            raise ValueError('Žaidėjas atsijungė')
        if val=='ban':
            duration=arg.get('minutes')
            if duration not in (15,60,1440,10080) or not re.fullmatch('[a-f0-9]{64}',p['key']):
                raise ValueError('Negalimas blokavimas')
            data=bans()
            data[p['key']]=dict(name=p['name'],kind=p['kind'],until=int(time.time())+duration*60)
            write_bans(data)
        elif val in ('kick','mute','unmute','slay'):
            command(f'pbu_action {val} {key}')
        else:
            raise ValueError('Nežinomas veiksmas')
    elif op!='read':
        raise ValueError('Nežinomas veiksmas')
    return snapshot(active,maps)


def upload(filename,blob):
    if not re.fullmatch(r'[a-z0-9_-]{1,31}\.bsp',filename) or not 124<=len(blob)<=32*1024*1024:
        raise ValueError('Reikia .bsp iki 32 MiB, mažosiomis raidėmis')
    version,*lumps=struct.unpack_from('<31i',blob)
    if version!=30:
        raise ValueError('Reikia GoldSrc BSP 30')
    for off,size in zip(lumps[::2],lumps[1::2]):
        if off<0 or size<0 or off+size>len(blob) or (size and off<124):
            raise ValueError('Sugadintas BSP')
    entities=blob[lumps[0]:lumps[0]+lumps[1]]
    if any(n not in entities for n in (b'worldspawn',b'info_player_start',b'info_player_deathmatch')):
        raise ValueError('Trūksta CS žemėlapio pradžios taškų')
    path=GAME/'maps'/filename
    with path.open('xb') as f:
        f.write(blob)
