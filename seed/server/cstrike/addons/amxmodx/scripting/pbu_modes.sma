#include <amxmodx>
#include <cstrike>
#include <fun>
#include <hamsandwich>
#include <engine>

#define PROFILE "addons/amxmodx/configs/pbu_mode.ini"
enum { CLASSIC, SMALL, AWP, DM, GG, PRIVATE }
new mode, stage[33], bool:finished
new const guns[][]={"weapon_glock18","weapon_usp","weapon_deagle","weapon_mp5navy","weapon_famas","weapon_ak47","weapon_m4a1","weapon_awp","weapon_knife"}
new const rules[][]={"mp_forcerespawn","mp_round_infinite","mp_give_player_c4","mp_weapons_allow_map_placed","mp_freezetime","mp_buytime","mp_respawn_immunitytime"}
new original[sizeof rules][32]
new bool:changed

public plugin_init() {
    register_plugin("PBU Modes","1.0","PBU")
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
    set_cvar_string("mapcyclefile",mode==SMALL ? "pbu_small.txt" : "mapcycle.txt")
    if(mode<AWP || mode>GG) return
    if(mode==AWP) RegisterHam(Ham_TakeDamage,"player","awp_damage")
    RegisterHam(Ham_Spawn,"player","spawned",1)
    register_event("DeathMsg","death","a")
    register_touch("weaponbox","player","deny")
    register_touch("armoury_entity","player","deny")
    register_touch("weapon_shield","player","deny")
    register_clcmd("buy","deny")
    register_clcmd("autobuy","deny")
    register_clcmd("rebuy","deny")
    register_clcmd("drop","deny")
    register_event("CurWeapon","check_gun","be","1=1")
}
public awp_damage(victim,inflictor,attacker,Float:damage,bits) {
    if(attacker>=1 && attacker<=MaxClients && attacker!=victim && is_user_connected(attacker)
        && get_user_weapon(attacker)!=CSW_AWP) return HAM_SUPERCEDE
    return HAM_IGNORED
}
public deny() { return PLUGIN_HANDLED; }
public plugin_cfg() {
    if(mode==SMALL) pause("ac","mapchooser.amxx")
    if(mode<AWP || mode>GG) return
    for(new i; i<sizeof rules; i++) get_cvar_string(rules[i],original[i],31)
    changed=true
    settings()
    set_task(1.0,"settings")
}
public settings() {
    set_cvar_num("mp_forcerespawn",mode==AWP ? 0 : 2)
    set_cvar_num("mp_round_infinite",mode==AWP ? 0 : 1)
    set_cvar_num("mp_give_player_c4",0)
    set_cvar_num("mp_weapons_allow_map_placed",0)
    set_cvar_num("mp_freezetime",0)
    set_cvar_float("mp_buytime",-1.0)
    set_cvar_num("mp_respawn_immunitytime",mode==AWP ? 0 : 2)
}
public plugin_end() {
    if(changed) for(new i; i<sizeof rules; i++) set_cvar_string(rules[i],original[i])
}
public client_disconnected(id) {
    remove_task(100+id)
    stage[id]=0
}
public spawned(id) {
    if(is_user_alive(id)) schedule(id)
}
schedule(id) {
    remove_task(100+id)
    set_task(0.15,"equip",100+id)
}
weapon_index(id) {
    if(mode==GG) return stage[id]
    if(mode==AWP) return 7
    return get_user_team(id)==1 ? 5 : 6
}
public check_gun(id) {
    if(!is_user_alive(id) || task_exists(100+id)) return
    new gun=read_data(2)
    if(gun!=CSW_KNIFE && gun!=get_weaponid(guns[weapon_index(id)])) schedule(id)
}
public equip(task) {
    new id=task-100
    if(!is_user_alive(id)) return
    strip_user_weapons(id)
    give_item(id,"weapon_knife")
    new i=weapon_index(id)
    if(i!=sizeof guns-1) {
        give_item(id,guns[i])
        cs_set_user_bpammo(id,get_weaponid(guns[i]),i==7 ? 30 : 90)
        engclient_cmd(id,guns[i])
    }
    if(mode==GG) client_print(id,print_center,"GunGame %d/%d: %s",i+1,sizeof guns,guns[i][7])
}
public death() {
    if(mode!=GG || finished) return
    new id=read_data(1),victim=read_data(2),gun[32]
    if(!id || id==victim || !is_user_connected(id) || get_user_team(id)==get_user_team(victim)) return
    read_data(4,gun,charsmax(gun))
    if(!equal(gun,guns[stage[id]][7])) return
    if(stage[id]<sizeof guns-1) {
        stage[id]++
        schedule(id)
    } else {
        finished=true
        new nick[32]
        get_user_name(id,nick,charsmax(nick))
        client_print(0,print_chat,"[GunGame] Laimejo %s!",nick)
        set_task(5.0,"new_game")
    }
}
public new_game() {
    arrayset(stage,0,sizeof stage)
    finished=false
    server_cmd("sv_restartround 1")
}
