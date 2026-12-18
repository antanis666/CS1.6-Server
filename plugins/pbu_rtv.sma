#include <amxmodx>
#include <amxmisc>

new bool:requested[33], Float:available, ratio, cooldown
new bool:small_cycle
new Array:choices

public plugin_init() {
    register_plugin("PBU Rock the Vote", "1.0", "PBU")
    register_clcmd("say", "chat")
    register_clcmd("say_team", "chat")
    ratio = register_cvar("pbu_rtv_percent", "60")
    cooldown = register_cvar("pbu_rtv_cooldown", "120")
    choices = ArrayCreate(32)
    new path[160], map[64], current[64]
    get_configsdir(path, charsmax(path))
    add(path, charsmax(path), "/maps.ini")
    new cycle[64]
    get_cvar_string("mapcyclefile",cycle,charsmax(cycle))
    small_cycle=bool:equal(cycle,"pbu_small.txt")
    if (small_cycle) copy(path,charsmax(path),cycle)
    get_mapname(current, charsmax(current))
    new file = fopen(path, "rt")
    if (!file) return
    while (fgets(file, map, charsmax(map))) {
        trim(map)
        if (!map[0] || strlen(map)>31 || equali(map,current)) continue
        new i
        while (map[i] && (isalnum(map[i]) || map[i]=='_' || map[i]=='-')) i++
        if (!map[i] && is_map_valid(map) && ArrayFindString(choices,map)==-1)
            ArrayPushString(choices,map)
    }
    fclose(file)
}

public client_disconnected(id) {
    requested[id] = false
}

public chat(id) {
    new msg[64]
    read_args(msg, charsmax(msg))
    remove_quotes(msg)
    trim(msg)
    if (equali(msg,"/maps") || equali(msg,"/votemap")) {
        new direct = equali(msg,"/maps")
        if (!(get_user_flags(id) & (direct ? ADMIN_MAP : ADMIN_VOTE)))
            client_print(id, print_chat, "[PBU] Reikia administratoriaus teisiu. Naudok /rtv.")
        else if (direct) amxclient_cmd(id,"amx_mapmenu")
        else amxclient_cmd(id,"amx_votemapmenu")
        return PLUGIN_HANDLED
    }
    if (!equali(msg,"/rtv") && !equali(msg,"rtv") && !equali(msg,"!rtv"))
        return PLUGIN_CONTINUE
    if (is_user_bot(id) || is_user_hltv(id)) return PLUGIN_HANDLED
    new size = ArraySize(choices)
    new Float:now = get_gametime(), Float:last = get_cvar_float("amx_last_voting")
    new Float:ready = available
    if (last > 0.0) ready = floatmax(ready,last+get_cvar_float("amx_vote_delay"))
    if (!size) client_print(id,print_chat,"[RTV] Nera kitu zemelapiu.")
    else if (!small_cycle && get_cvar_float("mp_timelimit") > 0.0 && get_timeleft() <= 150)
        client_print(id, print_chat,"[RTV] Arteja zemelapio pabaiga. Palauk iprasto balsavimo.")
    else if (now < ready)
        client_print(id,print_chat,"[RTV] Palauk %d s.",floatround(ready-now,floatround_ceil))
    else {
        requested[id] = true
        new ids[32], count, votes
        get_players(ids,count,"ch")
        for (new i=0; i<count; i++) if (requested[ids[i]]) votes++
        new need = max(1,(count*clamp(get_pcvar_num(ratio),1,100)+99)/100)
        client_print(0,print_chat,"[RTV] %d/%d. Nori keisti zemelapi? Rasyk /rtv",votes,need)
        if (votes >= need) {
            new command[160]="amx_votemap", map[32]
            for (new i=0; i<min(4,size); i++) {
                ArraySwap(choices,i,random_num(i,size-1))
                ArrayGetString(choices,i,map,charsmax(map))
                add(command,charsmax(command)," ")
                add(command,charsmax(command),map)
            }
            arrayset(requested,false,sizeof requested)
            available = now + floatmax(10.0,get_pcvar_float(cooldown))
            server_cmd("%s",command)
        }
    }
    return PLUGIN_HANDLED
}
