#include <amxmodx>
#include <engine>

#define SNAP "addons/amxmodx/data/pbu_perf.txt"
#define TEMP "addons/amxmodx/data/pbu_perf.tmp"

new frames

public plugin_init() {
    register_plugin("PBU Performance", "1.0", "PBU")
    set_task(3.0, "sample", 0, "", 0, "b")
}

public server_frame() {
    frames++
}

public sample() {
    new file = fopen(TEMP, "wt")
    if (!file) return
    new ids[32], count, nick[32], ping, loss
    get_players(ids, count, "ch")
    fprintf(file, "%d^n", frames)
    for (new i; i < count; i++) {
        new id = ids[i]
        if (!get_user_ping(id, ping, loss)) continue
        get_user_name(id, nick, charsmax(nick))
        replace_all(nick, charsmax(nick), "^n", " ")
        replace_all(nick, charsmax(nick), "^r", " ")
        fprintf(file, "%d %d %s^n", ping, loss, nick)
    }
    fclose(file)
    rename_file(TEMP, SNAP, 1)
}

public plugin_end() {
    if (file_exists(SNAP)) delete_file(SNAP)
}
