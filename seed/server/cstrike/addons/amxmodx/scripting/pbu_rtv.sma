#include <amxmodx>
#include <amxmisc>

new bool:requested[33], Float:available, ratio, cooldown
new bool:small_cycle, bool:voted[33]
new preview, ballot, totals[256], bool:voting, Float:ends
new Array:choices

public plugin_init() {
    register_plugin("PBU Rock the Vote", "1.1", "PBU")
    register_clcmd("say", "chat")
    register_clcmd("say_team", "chat")
    ratio = register_cvar("pbu_rtv_percent", "60")
    cooldown = register_cvar("pbu_rtv_cooldown", "120")
    choices = ArrayCreate(32)
    new path[64], map[64], current[64]
    get_cvar_string("mapcyclefile",path,charsmax(path))
    small_cycle=bool:(equal(path,"pbu_small.txt") || equal(path,"pbu_awp.txt"))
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
    preview = menu_create("Profilio zemelapiai (laukiama RTV)", "browse")
    ballot = menu_create("RTV: rinkis kita zemelapi", "cast_vote")
    for(new i; i<ArraySize(choices) && i<sizeof totals; i++) {
        ArrayGetString(choices,i,map,charsmax(map))
        menu_additem(preview,map)
        menu_additem(ballot,map)
    }
}

public browse(id,menu,item) {
    return PLUGIN_HANDLED
}

public cast_vote(id,menu,item) {
    if (!voting || item<0 || item>=sizeof totals || voted[id] || get_gametime()>=ends)
        return PLUGIN_HANDLED
    voted[id]=true
    totals[item]++
    new name[32]
    ArrayGetString(choices,item,name,charsmax(name))
    client_print(id,print_chat,"[RTV] Balsavai uz %s.",name)
    return PLUGIN_HANDLED
}

public finish_vote() {
    voting=false
    new best, votes, ties, count
    for(new i; i<min(ArraySize(choices),sizeof totals); i++) {
        count+=totals[i]
        if(totals[i]>votes) {
            votes=totals[i]
            best=i
            ties=1
        } else if(votes && totals[i]==votes) {
            ties++
            if(random_num(1,ties)==1) best=i
        }
    }
    if(!votes || votes<floatround(get_cvar_float("amx_votemap_ratio")*count,floatround_ceil)) {
        client_print(0,print_chat,"[RTV] Nepakanka balsu. Zemelapis nesikeicia.")
        return
    }
    new name[32]
    ArrayGetString(choices,best,name,charsmax(name))
    client_print(0,print_chat,"[RTV] Laimejo %s (%d/%d).",name,votes,count)
    server_cmd("changelevel %s",name)
}

public client_disconnected(id) {
    requested[id] = false
    voted[id] = false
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
    if(voting) {
        if(!voted[id] && ends>now) menu_display(id,ballot,0,floatround(ends-now,floatround_ceil))
        return PLUGIN_HANDLED
    }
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
            arrayset(requested,false,sizeof requested)
            arrayset(voted,false,sizeof voted)
            arrayset(totals,0,sizeof totals)
            new duration=clamp(get_cvar_num("amx_vote_time")+2,30,90)
            ends=now+float(duration)
            voting=true
            available = now + floatmax(10.0,get_pcvar_float(cooldown))
            set_cvar_float("amx_last_voting",ends)
            set_task(float(duration),"finish_vote")
            for(new i; i<count; i++) menu_display(ids[i],ballot,0,duration)
        } else {
            menu_display(id,preview,0,15)
        }
    }
    return PLUGIN_HANDLED
}
