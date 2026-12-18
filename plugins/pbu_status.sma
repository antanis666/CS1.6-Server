#include <amxmodx>

#define SNAP "addons/amxmodx/data/pbu_status.txt"
#define TEMP "addons/amxmodx/data/pbu_status.tmp"

public plugin_init() {
    register_plugin("PBU Live Status", "1.0", "PBU")
    set_task(3.0, "snapshot", 0, "", 0, "b")
}

public snapshot() {
    new file = fopen(TEMP, "wt")
    if (!file) return
    new host[128], map[64], next[64], ids[32], count, name[32]
    get_cvar_string("hostname", host, charsmax(host))
    get_mapname(map, charsmax(map))
    get_cvar_string("amx_nextmap", next, charsmax(next))
    new left = get_cvar_float("mp_timelimit") > 0.0 ? get_timeleft() : -1
    fprintf(file, "%d %d^n%s^n%s^n%s^n", get_maxplayers(), left, map, next, host)
    get_players(ids, count, "h")
    for (new i = 0; i < count; i++) {
        new id = ids[i]
        get_user_name(id, name, charsmax(name))
        replace_all(name, charsmax(name), "^n", " ")
        replace_all(name, charsmax(name), "^r", " ")
        fprintf(file, "%d %d %d %s^n", get_user_team(id), get_user_frags(id), is_user_bot(id), name)
    }
    fclose(file)
    rename_file(TEMP, SNAP, 1)
}

public plugin_end() {
    if (file_exists(SNAP)) delete_file(SNAP)
}
