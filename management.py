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
            'dm':'de_dust2','gg':'gg_minidust2','private':'de_dust2'}
TOGGLES = ('AQS','pbu_rtv','pbu_names','pbu_perf','statsx','scrollmsg','imessage','mapchooser')
BOT_KEYS = {'yb_quota_mode':('fill','normal'),'yb_quota':tuple(map(str,range(17))),
            'yb_join_after_player':('0','1'),'yb_difficulty_auto':('0','1'),
            'yb_chat':('0','1'),'yb_difficulty':tuple(map(str,range(5)))}


WEAPONS = ('glock18 usp deagle mp5navy famas ak47 m4a1 awp knife p228 elite fiveseven '
           'm3 xm1014 mac10 tmp ump45 p90 galil aug sg552 scout g3sg1 sg550 m249').split()
DEFAULT_LEVELS = 'glock18 usp p228 deagle elite fiveseven m3 xm1014 mac10 tmp mp5navy ump45 p90 galil famas ak47 m4a1 sg552 aug scout sg550 awp g3sg1 m249 knife'.split()
BOTH = 'dm gg'
FIELDS = {}


def field(key, label, lo=0, hi=1, default=None, options=None, modes=BOTH, step=1):
    if options is None and (lo,hi)==(0,1):
        options = ['Ne','Taip']
    FIELDS[key] = dict(group=group,label=label,min=lo,max=hi,default=default,
                       options=options,modes=modes,step=step)


group = 'GunGame · lygiai ir pergalė'
field('kills','Nukovimų vienam lygiui',1,20,3,modes='gg')
field('nextmap','Po pergalės',default=1,options=['Kartoti šį žemėlapį','Kitas profilio žemėlapis'],modes='gg')
field('win_delay','Pauzė po pergalės (s)',1,60,5,modes='gg')
field('restart_delay','Raundo perkrovimo delsa kartojant (s)',1,60,1,modes='gg')
field('reset_progress','Žuvus prarasti šio lygio nukovimus',default=0,modes='gg')
field('lose_level','Žuvus prarasti vieną lygį',default=0,modes='gg')
field('level_sound','Lygio pakėlimo garsas',0,3,1,
      ['Išjungta','Varpelis','Trumpas signalas','Įkrovimo signalas'],'gg')
field('level_hud','Rodyti lygį ir progresą',default=1,modes='gg')
field('count_bots','Įskaityti nukautus botus',default=1,modes='gg')
field('headshots','Šaunamaisiais ginklais įskaityti tik į galvą',default=0,modes='gg')
field('any_weapon','Įskaityti ir kitą ginklą (išskyrus peilio lygį)',default=1,modes='gg')
group = 'Deathmatch · komandos'
for team, index in [('T',5),('CT',6)]:
    field(team.lower()+'_gun',team+' ginklas',0,len(WEAPONS)-1,index,WEAPONS,'dm')
    field(team.lower()+'_pistol',team+' papildomas pistoletas',0,6,5 if team=='T' else 6,
          ['Nėra','glock18','usp','deagle','p228','elite','fiveseven'],'dm')
field('dm_random_gun','Atsitiktinis ginklas kiekvieną atgimimą',default=1,modes='dm')
group = 'Atgimimas ir apsauga'
field('respawn','Atgimimo delsa (s)',1,30,2)
field('immunity','Apsauga (s) · 0 išjungia',0,30,3)
field('mp_respawn_immunity_effects','Rodyti apsaugos efektą',default=1)
field('mp_respawn_immunity_force_unset','Kada nuimti apsaugą',0,2,0,
      ['Tik pasibaigus laikui','Judant arba puolant','Tik puolant'])
field('dm_random','Atsitiktinis atgimimas',default=1,modes='dm')
field('dm_distance','Mažiausias atstumas nuo priešo',0,2000,600,modes='dm')
field('dm_hidden','Vengti tiesioginio matomumo priešams',default=1,modes='dm')
field('dm_death_distance','Atstumas nuo paskutinės žūties vietos',0,2000,250,modes='dm')
field('mp_dying_time','Delsa iki stebėjimo (s)',0,30,step=.1)
field('mp_roundrespawn_time','Prisijungimo langas raunde (s)',0,600)
field('health','Pradinė gyvybė (HP)',1,255,100)
field('heal','HP už nukovimą · iki pradinės gyvybės',0,255,10)
field('mp_free_armor','Šarvai',0,2,2,['Be šarvų','Liemenė','Liemenė ir šalmas'])
group = 'Ginklai ir šoviniai'
field('ammo','Atsarginiai šoviniai',0,250,90)
field('awp_ammo','AWP atsarginiai šoviniai',0,250,30)
field('equip_ms','Ginklo suteikimo delsa (ms)',100,2000,150)
field('mp_infinite_ammo','Neriboti šoviniai',0,2,2,['Išjungta','Nesibaigianti apkaba','Neribotos atsargos'])
field('mp_infinite_grenades','Neribotos granatos')
field('grenade','Suteikti HE granatą',default=0)
field('flash','Šviesos granatų skaičius',0,2,0)
field('smoke','Suteikti dūminę granatą',default=1)
field('drop','Leisti išmesti ginklą',default=0)
field('pickup','Leisti paimti numestus ginklus',default=0)
field('mp_weapons_allow_map_placed','Leisti žemėlapio ginklus',default=0)
field('mp_weapondrop','Žuvus išmesti',0,3,None,['Nieko','Sunkiausią','Laikomą','Visus ginklus'])
field('mp_ammodrop','Šovinių išmetimas',0,2,None,['Ne','Žuvus','Žuvus ir išmetant ginklą'])
field('mp_nadedrops','Žuvus išmesti granatas',0,2,None,['Ne','Vieną','Visas'])
field('mp_item_staytime','Numestų daiktų trukmė (s)',0,600)
group = 'Raundai ir žemėlapis'
field('mp_round_infinite','Nesibaigiantis raundas',default=1)
field('mp_timelimit','Žemėlapio trukmė (min.) · 0 be ribos',0,240)
field('mp_roundtime','Raundo trukmė (min.)',1,60,step=.1)
field('mp_freezetime','Pasiruošimas (s)',0,60,0)
field('mp_round_restart_delay','Pauzė tarp raundų (s)',0,60)
field('mp_maxrounds','Raundų riba · 0 be ribos',0,500)
field('mp_winlimit','Pergalių riba · 0 be ribos',0,500)
field('mp_fraglimit','Nukovimų riba · 0 be ribos',0,1000)
field('mp_give_player_c4','Suteikti C4',default=0)
field('mp_c4timer','C4 laikmatis (s)',10,90)
field('pbu_rtv_percent','RTV slenkstis (%)',1,100)
field('pbu_rtv_cooldown','RTV pertrauka (s)',10,1800)
group = 'Komandos ir žala'
field('mp_freeforall','Visi prieš visus')
field('mp_friendlyfire','Žala saviems')
field('mp_mirrordamage','Atspindėti žalą saviems')
field('mp_team_flash','Šviesos granatos',-1,1,None,['Tik priešams','Priešams ir sau','Visiems'])
field('mp_autoteambalance','Komandų balansavimas',0,2,None,['Išjungta','Po kito raundo','Kitą raundą'])
field('mp_limitteams','Komandų dydžio skirtumas · 0 be ribos',0,32)
field('mp_autokick','Automatinis išmetimas')
field('mp_tkpunish','Bausti už komandos draugo nukovimą')
field('mp_falldamage','Žala nukritus')
field('mp_assist_damage_threshold','Žala rezultatyviam perdavimui (%)',0,100)
field('mp_knockback','Atstūmimo jėga',0,1000)
group = 'Pirkimas ir pinigai'
field('mp_buytime','Pirkimo laikas (min.) · 0 išjungia, −1 be ribos',-1,60,0)
field('mp_buy_anywhere','Pirkti bet kur',0,3,None,['Ne','Visiems','T','CT'])
field('mp_startmoney','Pradiniai pinigai',0,999999)
field('mp_maxmoney','Pinigų riba',0,999999)
group = 'Judėjimas ir ryšys'
field('sv_gravity','Gravitacija',1,3000)
field('sv_maxspeed','Didžiausias greitis',1,2000)
field('mp_jump_height','Šuolio aukštis',0,500)
field('mp_stamina_restore_rate','Ištvermės atkūrimo dažnis',0,1000)
field('mp_footsteps','Girdimi žingsniai')
field('mp_flashlight','Žibintuvėlis')
field('sv_voiceenable','Balso ryšys')
field('sv_alltalk','Visi girdi visus')
field('mp_radio_timeout','Pauzė tarp radijo žinučių (s)',0,60,step=.1)
field('mp_radio_maxinround','Radijo žinučių riba per raundą',0,500)
field('mp_show_radioicon','Radijo piktograma')
group = 'Stebėjimas ir rezultatų lentelė'
for key,label in [('mp_forcecamera','Kamera'),('mp_forcechasecam','Sekimo kamera')]:
    field(key,label,0,2,None,['Visi','Tik komanda','Tik pirmuoju asmeniu'])
field('mp_fadetoblack','Užtemdyti ekraną žuvus')
for key,label in [('mp_scoreboard_showhealth','Gyvybės'),('mp_scoreboard_showmoney','Pinigai')]:
    field(key,label,-1,5,None,['Išjungta','Neatnaujinti','T','CT','Komandai','Visiems','Komandai ir stebėtojams'])
field('mp_scoreboard_showdefkit','Rodyti išminavimo rinkinį')
field('mp_playerid_showhealth','Taikinio gyvybės',0,2,None,['Nerodyti','Komandai','Visiems'])


def rule_schema(code):
    return {k:v for k,v in FIELDS.items() if code in v['modes'].split()}


def default_rules(code):
    rules = {k:v['default'] for k,v in rule_schema(code).items()}
    if code=='gg':
        rules['levels'] = DEFAULT_LEVELS.copy()
        rules['mp_respawn_immunity_force_unset'] = 0
    else:
        rules.update(t_gun=5,t_pistol=5,ct_gun=6,ct_pistol=6,
                     mp_respawn_immunity_force_unset=2,dm_random_gun=1,
                     grenade=1,flash=1,sv_alltalk=1)

    return rules


def profile_rules(code, values=None):
    if code not in ('gg','dm'):
        raise ValueError('Nežinomas profilis')
    schema = rule_schema(code)
    path = CFG / f'pbu_{code}.ini'
    legacy = ['immunity','respawn'] + (['kills'] if code=='gg' else [])
    rules = default_rules(code)

    def valid(k,n):
        f = schema[k]
        return (type(n) in (int,float) and f['min']<=n<=f['max']
                and (type(n) is int or (f['step']==.1 and round(n,1)==n)))

    if path.exists():
        lines = path.read_text().splitlines()
        if lines:
            fields = lines[0].split()
            for k,raw in zip(legacy,fields):
                if raw.isascii() and raw.isdigit() and len(raw)<=2 and valid(k,int(raw)):
                    rules[k] = int(raw)
            levels = []
            for line in lines[1:]:
                pair = line.split()
                if len(pair)!=2:
                    continue
                key, raw = pair
                if code=='dm' and key=='mp_randomspawn':
                    key='dm_random'
                if key=='level' and code=='gg' and raw in WEAPONS and len(levels)<32:
                    levels.append(raw)
                elif key in schema and re.fullmatch(r'-?\d{1,6}(?:\.\d)?',raw):
                    n = float(raw) if '.' in raw else int(raw)
                    if valid(key,n):
                        rules[key] = n
            if levels:
                rules['levels'] = levels
    if values is None:
        return rules
    if not isinstance(values,dict) or not set(legacy)<=values.keys()<=rules.keys():
        raise ValueError('Patikrink profilio laukus')
    rules.update(values)
    lines = []
    for key,f in schema.items():
        n = rules[key]
        if n is None and f['default'] is None:
            continue
        if not valid(key,n):
            raise ValueError(f"{f['label']} · {f['min']}–{f['max']}")
        if key not in legacy:
            lines.append(f'{key} {n}')
    if code=='gg':
        levels = rules['levels']
        if not isinstance(levels,list) or not 1<=len(levels)<=32 or any(w not in WEAPONS for w in levels):
            raise ValueError('Pasirink 1–32 ginklų lygius')
        lines.extend('level '+w for w in levels)
    lines.insert(0,' '.join(str(rules[k]) for k in legacy))
    atomic_save(path,'\n'.join(lines)+'\n')
    return rules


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


def cycle_path(code):
    if code not in PROFILES:
        raise ValueError('Nežinomas profilis')
    return GAME / f'pbu_{code}.txt'


def cycle(code, installed):
    path = cycle_path(code)
    if not path.exists():
        path = Path('config') / path.name
    if not path.exists():
        return list(installed)
    valid = set(installed)
    return list(dict.fromkeys(m for m in path.read_text().splitlines() if m in valid))


def sync_cycle(code, names):
    if not names:
        raise ValueError('Profilis neturi įdiegtų žemėlapių')
    text = ''.join(m+'\n' for m in names)
    paths = [cycle_path(code)]
    if code == mode():
        paths.append(CFG/'maps.ini')
    for path in paths:
        if path.parent.is_dir() and (not path.exists() or path.read_bytes()!=text.encode()):
            atomic_save(path,text)


def save_cycle(code, names, installed):
    if (not isinstance(names,list) or not 1<=len(names)<=256 or
            not all(isinstance(m,str) and m in installed for m in names)
            or len(set(names)) != len(names)):
        raise ValueError('Pasirink 1–256 skirtingus įdiegtus žemėlapius')
    sync_cycle(code,names)


def profile(code, password, active, installed):
    if code not in PROFILES:
        raise ValueError('Nežinomas profilis')
    names = cycle(code,installed)
    if not names:
        raise ValueError('Profilis neturi įdiegtų žemėlapių')
    start = names[0]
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
    sync_cycle(code,names)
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
    return dict(players=players,chat=chat,active=active,profile=mode(),
                defaults={k:default_rules(k) for k in ('dm','gg')},fields=FIELDS,weapons=WEAPONS,defaultLevels=DEFAULT_LEVELS,
                installed=maps,cycles={k:cycle(k,maps) for k in PROFILES},rules={k:profile_rules(k) for k in ('dm','gg')},plugins=plugin_list(),
                bans=[dict(id=k,**v) for k,v in bans().items()],bots=bots(),
                language='lt' if CHAT.read_bytes()==Path('config/lt_chat.cfg').read_bytes() else 'en',
                missing=[m for m in maps if not (YAP/f'data/graph/{m}.graph').is_file()],
                total=len(maps))


def handle(arg,active,command,maps):
    op=arg.get('type','read')
    key=arg.get('key','')
    val=arg.get('value','')
    if op=='profile':
        start=profile(key,val,active,maps)
        if active:
            command('changelevel '+start)
    elif op=='cycle':
        save_cycle(key,val,maps)
    elif op=='rules':
        if not isinstance(val, dict):
            raise ValueError('Patikrink profilio laukus')
        profile_rules(key,val)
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
