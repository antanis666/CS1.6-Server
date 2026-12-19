#include <amxmodx>
#include <cstrike>
#include <fun>
#include <hamsandwich>
#include <engine>
#include <fakemeta>

#define PROFILE "addons/amxmodx/configs/pbu_mode.ini"
enum { CLASSIC, SMALL, AWP, DM, GG, PRIVATE }
new immunity=3, respawn=2, requiredKills=3, progress[33]
new dmGun[33]
new const cycles[][]={"pbu_classic.txt","pbu_small.txt","pbu_awp.txt","pbu_dm.txt","pbu_gg.txt","pbu_private.txt"}
new mode, stage[33], bool:finished
new topHud, centerHud
new const guns[][]={
    "weapon_glock18",
    "weapon_usp",
    "weapon_deagle",
    "weapon_mp5navy",
    "weapon_famas",
    "weapon_ak47",
    "weapon_m4a1",
    "weapon_awp",
    "weapon_knife",
    "weapon_p228",
    "weapon_elite",
    "weapon_fiveseven",
    "weapon_m3",
    "weapon_xm1014",
    "weapon_mac10",
    "weapon_tmp",
    "weapon_ump45",
    "weapon_p90",
    "weapon_galil",
    "weapon_aug",
    "weapon_sg552",
    "weapon_scout",
    "weapon_g3sg1",
    "weapon_sg550",
    "weapon_m249",
}
new const pistols[]={-1,0,1,2,9,10,11}
new const rules[][]={
    "mp_forcerespawn",
    "mp_round_infinite",
    "mp_give_player_c4",
    "mp_weapons_allow_map_placed",
    "mp_freezetime",
    "mp_buytime",
    "mp_respawn_immunitytime",
    "mp_respawn_immunity_effects",
    "mp_respawn_immunity_force_unset",
    "mp_dying_time",
    "mp_roundrespawn_time",
    "mp_free_armor",
    "mp_infinite_ammo",
    "mp_infinite_grenades",
    "mp_weapondrop",
    "mp_ammodrop",
    "mp_nadedrops",
    "mp_item_staytime",
    "mp_timelimit",
    "mp_roundtime",
    "mp_round_restart_delay",
    "mp_maxrounds",
    "mp_winlimit",
    "mp_fraglimit",
    "mp_c4timer",
    "pbu_rtv_percent",
    "pbu_rtv_cooldown",
    "mp_freeforall",
    "mp_friendlyfire",
    "mp_mirrordamage",
    "mp_team_flash",
    "mp_autoteambalance",
    "mp_limitteams",
    "mp_autokick",
    "mp_tkpunish",
    "mp_falldamage",
    "mp_assist_damage_threshold",
    "mp_knockback",
    "mp_buy_anywhere",
    "mp_startmoney",
    "mp_maxmoney",
    "sv_gravity",
    "sv_maxspeed",
    "mp_jump_height",
    "mp_stamina_restore_rate",
    "mp_footsteps",
    "mp_flashlight",
    "sv_voiceenable",
    "sv_alltalk",
    "mp_radio_timeout",
    "mp_radio_maxinround",
    "mp_show_radioicon",
    "mp_forcecamera",
    "mp_forcechasecam",
    "mp_fadetoblack",
    "mp_scoreboard_showhealth",
    "mp_scoreboard_showmoney",
    "mp_scoreboard_showdefkit",
    "mp_playerid_showhealth",
}
new original[sizeof rules][64], overrideValue[sizeof rules][16], bool:applied[sizeof rules]
new const options[][]={
    "nextmap",
    "win_delay",
    "restart_delay",
    "reset_progress",
    "lose_level",
    "level_hud",
    "count_bots",
    "headshots",
    "any_weapon",
    "t_gun",
    "t_pistol",
    "ct_gun",
    "ct_pistol",
    "health",
    "heal",
    "ammo",
    "awp_ammo",
    "equip_ms",
    "grenade",
    "flash",
    "smoke",
    "drop",
    "pickup",
    "level_sound",
    "dm_random",
    "dm_distance",
    "dm_hidden",
    "dm_death_distance",
    "dm_random_gun",
}
enum { OPT_NEXTMAP,
    OPT_WIN_DELAY,
    OPT_RESTART_DELAY,
    OPT_RESET_PROGRESS,
    OPT_LOSE_LEVEL,
    OPT_LEVEL_HUD,
    OPT_COUNT_BOTS,
    OPT_HEADSHOTS,
    OPT_ANY_WEAPON,
    OPT_T_GUN,
    OPT_T_PISTOL,
    OPT_CT_GUN,
    OPT_CT_PISTOL,
    OPT_HEALTH,
    OPT_HEAL,
    OPT_AMMO,
    OPT_AWP_AMMO,
    OPT_EQUIP_MS,
    OPT_GRENADE,
    OPT_FLASH,
    OPT_SMOKE,
    OPT_DROP,
    OPT_PICKUP,
    OPT_LEVEL_SOUND,
    OPT_DM_RANDOM,
    OPT_DM_DISTANCE,
    OPT_DM_HIDDEN,
    OPT_DM_DEATH_DISTANCE,
    OPT_DM_RANDOM_GUN }
new opts[]={1, 5, 1, 0, 0, 1, 1, 0, 1, 5, 5, 6, 6, 100, 10, 90, 30, 150, 0, 0, 1, 0, 0, 1, 1, 600, 1, 250, 1}
new const low[]={0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}
new const high[]={1, 60, 60, 1, 1, 1, 1, 1, 1, 24, 6, 24, 6, 255, 255, 250, 250, 2000, 1, 2, 1, 1, 1, 3, 1, 2000, 1, 2000, 1}
new levels[32]={0,1,9,2,10,11,12,13,14,15,3,16,17,18,4,5,6,20,19,21,23,7,22,24,8}, levelCount=25

new Array:dmPoints
new Float:lastDeath[33][3], bool:hasDeath[33]

load_dm_points() {
    new map[32], path[128], line[96], x[20], y[20], z[20], Float:point[3]
    get_mapname(map,charsmax(map))
    formatex(path,charsmax(path),"addons/amxmodx/configs/dm_spawns/%s.ini",map)
    new file=fopen(path,"rt")
    if(!file) return
    dmPoints=ArrayCreate(3)
    while(fgets(file,line,charsmax(line))) {
        if(parse(line,x,19,y,19,z,19)!=3) continue
        point[0]=str_to_float(x)
        point[1]=str_to_float(y)
        point[2]=str_to_float(z)+2.0
        ArrayPushArray(dmPoints,point)
    }
    fclose(file)
}

bool:dm_ground(id,Float:pos[3],tr) {
    new Float:below[3], Float:normal[3], Float:fraction
    below=pos
    below[2]-=24.0
    engfunc(EngFunc_TraceHull,pos,below,DONT_IGNORE_MONSTERS,HULL_HUMAN,id,tr)
    if(get_tr2(tr,TR_StartSolid) || get_tr2(tr,TR_AllSolid) || get_tr2(tr,TR_pHit)>0) return false
    get_tr2(tr,TR_flFraction,fraction)
    get_tr2(tr,TR_vecPlaneNormal,normal)
    if(fraction>=1.0 || normal[2]<0.7) return false
    get_tr2(tr,TR_vecEndPos,pos)
    pos[2]+=1.0
    return bool:(engfunc(EngFunc_PointContents,pos)==CONTENTS_EMPTY)
}

bool:dm_clear(const Float:pos[3],const Float:enemies[32][3],count,tr) {
    new Float:eye[3], Float:fraction
    eye=pos
    eye[2]+=17.0
    for(new j; j<count; j++) {
        if(get_distance_f(pos,enemies[j])<float(opts[OPT_DM_DISTANCE])) return false
    }
    if(!opts[OPT_DM_HIDDEN]) return true
    for(new j; j<count; j++) {
        engfunc(EngFunc_TraceLine,enemies[j],eye,IGNORE_MONSTERS,0,tr)
        get_tr2(tr,TR_flFraction,fraction)
        if(fraction>=1.0) return false
    }
    return true
}

dm_spawn(id) {
    if(!dmPoints || !ArraySize(dmPoints)) return
    new ids[32], count, n, Float:enemies[32][3], Float:offset[3], Float:pos[3]
    new team=get_user_team(id), ffa=get_cvar_num("mp_freeforall")
    get_players(ids,count,"ah")
    for(new j; j<count; j++) {
        new other=ids[j]
        if(other==id || (!ffa && get_user_team(other)==team)) continue
        pev(other,pev_origin,enemies[n])
        pev(other,pev_view_ofs,offset)
        enemies[n][2]+=offset[2]
        n++
    }
    new tr=create_tr2(), size=ArraySize(dmPoints)
    for(new i; i<min(32,size); i++) {
        ArraySwap(dmPoints,i,random_num(i,size-1))
        ArrayGetArray(dmPoints,i,pos)
        if(hasDeath[id] && get_distance_f(pos,lastDeath[id])<float(opts[OPT_DM_DEATH_DISTANCE])) continue
        if(!dm_ground(id,pos,tr) || !dm_clear(pos,enemies,n,tr)) continue
        engfunc(EngFunc_SetOrigin,id,pos)
        break
    }
    free_tr2(tr)
}

public plugin_init() {
    register_plugin("PBU Modes","1.7","PBU")
    new file=fopen(PROFILE,"rt"),name[32]
    if(file) {
        fgets(file,name,charsmax(name))
        fclose(file)
        trim(name)
        if(equal(name,"small")) mode=SMALL
        if(equal(name,"awp")) mode=AWP
        if(equal(name,"dm")) mode=DM
        if(equal(name,"gg")) mode=GG
        if(equal(name,"private")) mode=PRIVATE
    }
    set_cvar_string("mapcyclefile",cycles[mode])
    if(mode<AWP || mode>GG) return
    if(mode==GG || mode==DM) load_rules()
    if(mode==DM && opts[OPT_DM_RANDOM]) load_dm_points()
    if(mode==GG && opts[OPT_LEVEL_HUD]) {
        topHud=CreateHudSyncObj()
        centerHud=CreateHudSyncObj()
        set_task(1.0,"update_standings",0,"",0,"b")
    }
    if(mode==AWP) RegisterHam(Ham_TakeDamage,"player","awp_damage")
    RegisterHam(Ham_Spawn,"player","spawned",1)
    register_event("DeathMsg","death","a")
    if(!opts[OPT_PICKUP]) {
        register_touch("weaponbox","player","deny")
        register_touch("weapon_shield","player","deny")
    }
    if(!str_to_num(overrideValue[3])) register_touch("armoury_entity","player","deny")
    if(!str_to_num(overrideValue[5])) {
        register_clcmd("buy","deny")
        register_clcmd("autobuy","deny")
        register_clcmd("rebuy","deny")
    }
    if(!opts[OPT_DROP]) register_clcmd("drop","deny")
    if(!opts[OPT_PICKUP] && !str_to_num(overrideValue[3]) && !str_to_num(overrideValue[5]))
        register_event("CurWeapon","check_gun","be","1=1")
}
load_rules() {
    new file=fopen(mode==GG ? "addons/amxmodx/configs/pbu_gg.ini" : "addons/amxmodx/configs/pbu_dm.ini","rt")
    if(!file) return
    new line[128], key[48], value[32], c[8], count
    fgets(file,line,charsmax(line))
    if(parse(line,key,47,value,31,c,7)==(mode==GG ? 3 : 2)) {
        immunity=clamp(str_to_num(key),0,30)
        respawn=clamp(str_to_num(value),1,30)
        if(mode==GG) requiredKills=clamp(str_to_num(c),1,20)
    }
    while(fgets(file,line,charsmax(line))) {
        if(parse(line,key,47,value,31)!=2) continue
        if(equal(key,"level") && mode==GG && count<sizeof levels) {
            for(new i; i<sizeof guns; i++) {
                if(equal(value,guns[i][7])) {
                    levels[count++]=i
                    break
                }
            }
            continue
        }
        if(mode==DM && equal(key,"mp_randomspawn")) copy(key,47,"dm_random")
        for(new i; i<sizeof options; i++) {
            if(equal(key,options[i])) opts[i]=clamp(str_to_num(value),low[i],high[i])
        }
        for(new i=1; i<sizeof rules; i++) {
            if(equal(key,rules[i])) {
                copy(overrideValue[i],15,value)
                break
            }
        }
    }
    if(count) levelCount=count
    fclose(file)
}
public awp_damage(victim,inflictor,attacker,Float:damage,bits) {
    if(attacker>=1 && attacker<=MaxClients && attacker!=victim && is_user_connected(attacker)
        && get_user_weapon(attacker)!=CSW_AWP) return HAM_SUPERCEDE
    return HAM_IGNORED
}
public deny() { return PLUGIN_HANDLED; }
public plugin_cfg() {
    if(mode==SMALL || mode==AWP) pause("ac","mapchooser.amxx")
    if(mode<AWP || mode>GG) return
    num_to_str(mode==AWP ? 0 : respawn,overrideValue[0],15)
    if(!overrideValue[1][0]) num_to_str(mode==AWP ? 0 : 1,overrideValue[1],15)
    for(new i=2; i<=5; i++) {
        if(!overrideValue[i][0]) num_to_str(0,overrideValue[i],15)
    }
    num_to_str(mode==AWP ? 0 : immunity,overrideValue[6],15)
    for(new i; i<sizeof rules; i++) {
        if(!overrideValue[i][0] || !cvar_exists(rules[i])) continue
        get_cvar_string(rules[i],original[i],63)
        applied[i]=true
    }
    settings()
    set_task(1.0,"settings")
}
public settings() {
    for(new i; i<sizeof rules; i++) if(applied[i]) set_cvar_string(rules[i],overrideValue[i])
}
public plugin_end() {
    if(dmPoints) ArrayDestroy(dmPoints)
    for(new i; i<sizeof rules; i++) if(applied[i]) set_cvar_string(rules[i],original[i])
}
public client_disconnected(id) {
    hasDeath[id]=false
    remove_task(100+id)
    stage[id]=0
    progress[id]=0
    dmGun[id]=-1
}
public spawned(id) {
    if(!is_user_alive(id)) return
    if(mode==DM) {
        dmGun[id]=opts[OPT_DM_RANDOM_GUN] ? random_num(0,23) : -1
        if(dmGun[id]>=8) dmGun[id]++
        if(opts[OPT_DM_RANDOM]) dm_spawn(id)
    }
    if(mode!=AWP) set_user_health(id,opts[OPT_HEALTH])
    schedule(id)
}
schedule(id) {
    remove_task(100+id)
    set_task(float(opts[OPT_EQUIP_MS])/1000.0,"equip",100+id)
}
weapon_index(id) {
    if(mode==GG) return levels[stage[id]]
    if(mode==AWP) return 7
    if(mode==DM && opts[OPT_DM_RANDOM_GUN] && dmGun[id]>=0) return dmGun[id]
    return get_user_team(id)==1 ? opts[OPT_T_GUN] : opts[OPT_CT_GUN]
}
secondary(id) {
    if(mode!=DM) return -1
    return pistols[get_user_team(id)==1 ? opts[OPT_T_PISTOL] : opts[OPT_CT_PISTOL]]
}
public check_gun(id) {
    if(!is_user_alive(id) || task_exists(100+id)) return
    new gun=read_data(2), extra=secondary(id)
    if(gun==CSW_KNIFE || gun==get_weaponid(guns[weapon_index(id)])) return
    if(extra>=0 && gun==get_weaponid(guns[extra])) return
    if((gun==CSW_HEGRENADE && opts[OPT_GRENADE]) || (gun==CSW_FLASHBANG && opts[OPT_FLASH])
        || (gun==CSW_SMOKEGRENADE && opts[OPT_SMOKE]) || (gun==CSW_C4 && str_to_num(overrideValue[2]))) return
    if(!opts[OPT_DROP]) schedule(id)
}
give_gun(id,i) {
    if(i<0 || i==8) return
    give_item(id,guns[i])
    cs_set_user_bpammo(id,get_weaponid(guns[i]),i==7 ? opts[OPT_AWP_AMMO] : opts[OPT_AMMO])
}
public equip(task) {
    new id=task-100
    if(!is_user_alive(id)) return
    new bomb=user_has_weapon(id,CSW_C4)
    strip_user_weapons(id)
    give_item(id,"weapon_knife")
    if(bomb && str_to_num(overrideValue[2])) {
        give_item(id,"weapon_c4")
        cs_set_user_plant(id,1,1)
    }
    new i=weapon_index(id), extra=secondary(id)
    give_gun(id,i)
    if(extra!=i) give_gun(id,extra)
    if(opts[OPT_GRENADE]) give_item(id,"weapon_hegrenade")
    if(opts[OPT_SMOKE]) give_item(id,"weapon_smokegrenade")
    for(new j; j<opts[OPT_FLASH]; j++) give_item(id,"weapon_flashbang")
    engclient_cmd(id,guns[i])
    if(mode==GG && !finished) show_progress(id)
}

// Keep repeat notifications on the same HUD channel, separate from the standings.
show_progress(id) {
    if(!opts[OPT_LEVEL_HUD] || is_user_bot(id) || is_user_hltv(id)) return
    new gun=levels[stage[id]]
    set_hudmessage(193,250,99,-1.0,0.35,0,0.0,1.8,0.0,0.2)
    ShowSyncHudMsg(id,centerHud,"GunGame %d/%d: %s [%d/%d]",stage[id]+1,levelCount,guns[gun][7],progress[id],requiredKills)
}

public update_standings() {
    new ids[32], count, active, score[33], topIds[3], bool:selected[33]
    arrayset(topIds,0,sizeof topIds)
    get_players(ids,count,"h")
    for(new i; i<count; i++) {
        new id=ids[i], team=get_user_team(id)
        if(team!=1 && team!=2) continue
        ids[active++]=id
        score[id]=stage[id]*requiredKills+progress[id]
    }
    for(new slot; slot<3 && slot<active; slot++) {
        new best=-1, bestId
        for(new j; j<active; j++) {
            new candidate=ids[j]
            if(!selected[candidate] && score[candidate]>best) {
                best=score[candidate]
                bestId=candidate
            }
        }
        if(!bestId) break
        selected[bestId]=true
        topIds[slot]=bestId
    }
    for(new i; i<active; i++) {
        new id=ids[i]
        if(is_user_bot(id)) continue
        new rank=1, gun=levels[stage[id]]
        for(new j; j<active; j++) {
            if(score[ids[j]]>score[id]) rank++
        }
        new top[128], entry[48], nick[32]
        for(new slot; slot<3 && topIds[slot]; slot++) {
            get_user_name(topIds[slot],nick,charsmax(nick))
            if(strlen(nick)>14) nick[14]=0
            formatex(entry,charsmax(entry),"%s%d. %s (L%d)",slot?"  ":"",slot+1,nick,stage[topIds[slot]]+1)
            add(top,charsmax(top),entry)
        }
        set_hudmessage(220,240,255,-1.0,0.05,0,0.0,1.1,0.0,0.0)
        ShowSyncHudMsg(id,topHud,"GunGame %d/%d - %s [%d/%d]^nTOP 3: %s^nTavo vieta: %d/%d",stage[id]+1,levelCount,guns[gun][7],progress[id],requiredKills,top,rank,active)
    }
}
public death() {
    if(mode==AWP || finished) return
    new id=read_data(1),victim=read_data(2),gun[32]
    if(mode==DM && opts[OPT_DM_RANDOM]) {
        pev(victim,pev_origin,lastDeath[victim])
        hasDeath[victim]=true
    }
    if(mode==GG) {
        if(opts[OPT_RESET_PROGRESS] || opts[OPT_LOSE_LEVEL]) progress[victim]=0
        if(opts[OPT_LOSE_LEVEL] && stage[victim]>0) stage[victim]--
    }
    if(!id || id==victim || !is_user_connected(id)) return
    if(get_user_team(id)==get_user_team(victim) && !get_cvar_num("mp_freeforall")) return
    if(opts[OPT_HEAL] && is_user_alive(id) && get_user_health(id)<opts[OPT_HEALTH])
        set_user_health(id,min(opts[OPT_HEALTH],get_user_health(id)+opts[OPT_HEAL]))
    if(mode!=GG || (!opts[OPT_COUNT_BOTS] && is_user_bot(victim))) return
    read_data(4,gun,charsmax(gun))
    new i=weapon_index(id)
    if((!opts[OPT_ANY_WEAPON] || i==8) && !equal(gun,guns[i][7])) return
    if(opts[OPT_HEADSHOTS] && !equal(gun,"knife") && !read_data(3)) return
    if(++progress[id]<requiredKills) {
        show_progress(id)
        return
    }
    if(stage[id]<levelCount-1) {
        progress[id]=0
        stage[id]++
        // Stock GoldSrc sounds, only for the player who earned a new weapon.
        if(!is_user_bot(id) && !is_user_hltv(id)) {
            switch(opts[OPT_LEVEL_SOUND]) {
                case 1: client_cmd(id,"spk buttons/bell1")
                case 2: client_cmd(id,"spk buttons/blip1")
                case 3: client_cmd(id,"spk items/suitchargeok1")
            }
        }
        schedule(id)
    } else {
        finished=true
        show_progress(id)
        new nick[32]
        get_user_name(id,nick,charsmax(nick))
        client_print(0,print_chat,"[GunGame] Laimejo %s!",nick)
        set_task(float(opts[OPT_WIN_DELAY]),"new_game")
    }
}
public new_game() {
    if(opts[OPT_NEXTMAP]) {
        new file=fopen("pbu_gg.txt","rt")
        if(file) {
            new current[32], first[32], map[64], bool:found
            get_mapname(current,31)
            while(fgets(file,map,63)) {
                trim(map)
                new j=0
                while(map[j] && (isalnum(map[j]) || map[j]=='_' || map[j]=='-')) j++
                if(!j || j>31 || map[j] || !is_map_valid(map)) continue
                if(equali(map,current)) {
                    found=true
                    continue
                }
                if(!first[0] || found) copy(first,31,map)
                if(found) break
            }
            fclose(file)
            if(first[0]) {
                server_cmd("changelevel %s",first)
                return
            }
        }
    }
    arrayset(stage,0,sizeof stage)
    arrayset(progress,0,sizeof progress)
    finished=false
    server_cmd("sv_restartround %d",opts[OPT_RESTART_DELAY])
}
