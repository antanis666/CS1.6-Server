#include <amxmodx>

#define PREF "addons/amxmodx/configs/pbu_names.ini"
#define LT "addons/yapb/conf/lang/lt_names.cfg"
#define EN "addons/yapb/conf/lang/en_names.cfg"

new Array:names
new language[3] = "en"

public plugin_init() {
    register_plugin("PBU Bot Names", "1.0", "PBU")
    register_srvcmd("pbu_bot_names", "select_language")
    new file = fopen(PREF, "rt"), code[16]
    if (file) {
        fgets(file, code, charsmax(code))
        fclose(file)
        trim(code)
        if (equal(code,"lt")) copy(language,charsmax(language),"lt")
    }
    if (!load_names(language)) set_fail_state("Missing bot names")
    set_task(2.0,"rename_bots")
}

bool:load_names(const code[]) {
    new file = fopen(equal(code,"lt") ? LT : EN, "rt")
    if (!file) return false
    new Array:list = ArrayCreate(32), line[128]
    while (fgets(file,line,charsmax(line))) {
        trim(line)
        if (!line[0] || line[0]==';' || strlen(line)>31) continue
        if (ArrayFindString(list,line)==-1) ArrayPushString(list,line)
    }
    fclose(file)
    if (!ArraySize(list)) {
        ArrayDestroy(list)
        return false
    }
    if (names) ArrayDestroy(names)
    names=list
    return true
}

public select_language() {
    new code[16]
    read_argv(1,code,charsmax(code))
    if (!equal(code,"lt") && !equal(code,"en")) {
        server_print("pbu_bot_names <lt|en> : %s",language)
        return PLUGIN_HANDLED
    }
    if (!load_names(code)) {
        server_print("[PBU] Missing names file")
        return PLUGIN_HANDLED
    }
    copy(language,charsmax(language),code)
    new file = fopen(PREF, "wt")
    if (file) {
        fprintf(file,"%s^n",language)
        fclose(file)
    } else server_print("[PBU] Cannot save name language")
    rename_bots()
    server_print("[PBU] Bot names: %s (%d)",language,ArraySize(names))
    return PLUGIN_HANDLED
}

public client_putinserver(id) {
    if (is_user_bot(id) && !is_user_hltv(id)) {
        remove_task(77)
        set_task(0.7,"rename_bots",77)
    }
}

public rename_bots() {
    if (!names) return
    new ids[32], count, nick[32], total=ArraySize(names)
    get_players(ids,count,"h")
    new Array:used=ArrayCreate(32)
    for (new i; i<count; i++) {
        get_user_name(ids[i],nick,charsmax(nick))
        ArrayPushString(used,nick)
    }
    for (new i; i<count; i++) {
        new id=ids[i]
        if (!is_user_bot(id)) continue
        get_user_name(id,nick,charsmax(nick))
        if (ArrayFindString(names,nick)!=-1) continue
        new start=random_num(0,total-1)
        for (new j; j<total; j++) {
            ArrayGetString(names,(start+j)%total,nick,charsmax(nick))
            if (ArrayFindString(used,nick)!=-1) continue
            ArrayPushString(used,nick)
            set_user_info(id,"name",nick)
            break
        }
    }
    ArrayDestroy(used)
}
