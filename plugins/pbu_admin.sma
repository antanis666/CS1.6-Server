#include <amxmodx>
#include <fakemeta>
#define DATA "addons/amxmodx/data/pbu_admin.txt"
#define TMP "addons/amxmodx/data/pbu_admin.tmp"
#define BANS "addons/amxmodx/configs/pbu_bans.ini"

new bool:muted[33], messages[16][192], counter
public plugin_init() {
    register_plugin("PBU Admin", "1.2", "PBU")
    register_srvcmd("pbu_action","action")
    register_clcmd("say","chat")
    register_clcmd("say_team","chat")
    // YaPB can send public chat without passing through register_clcmd.
    register_logevent("bot_chat",3,"1=say","0&<BOT><")
    register_logevent("bot_chat",4,"1=say","0&<BOT><")
    register_forward(FM_Voice_SetClientListening,"voice")
    set_task(2.0,"snapshot",0,"",0,"b")
}
public client_disconnected(id) { muted[id]=false; }
public voice(receiver,sender,listen) {
    if(sender<1 || sender>32 || !muted[sender]) return FMRES_IGNORED
    engfunc(EngFunc_SetClientListening,receiver,sender,0)
    return FMRES_SUPERCEDE
}
public chat(id) {
    if(muted[id]) return PLUGIN_HANDLED
    if(is_user_bot(id)) return PLUGIN_CONTINUE
    new text[150],nick[32],cmd[16]
    read_args(text,charsmax(text))
    remove_quotes(text)
    read_argv(0,cmd,charsmax(cmd))
    if(!equal(cmd,"say") || text[0]=='/' || text[0]=='@') return PLUGIN_CONTINUE
    get_user_name(id,nick,charsmax(nick))
    record_chat(nick,text)
    return PLUGIN_CONTINUE
}
public bot_chat() {
    new actor[128], nick[32], text[128], auth[32], uid
    read_logargv(0,actor,charsmax(actor))
    if(actor[strlen(actor)-1]!='>') return
    parse_loguser(actor,nick,charsmax(nick),uid,auth,charsmax(auth))
    if(!equal(auth,"BOT")) return
    read_logargv(2,text,charsmax(text))
    if(!text[0] || text[0]=='/' || text[0]=='@') return
    record_chat(nick,text)
}
record_chat(const nick[],const text[]) {
    new pos=counter++%16
    formatex(messages[pos],191,"%s: %s",nick,text)
    replace_all(messages[pos],191,"^n"," ")
    replace_all(messages[pos],191,"^r"," ")
}
public action() {
    new op[16],uid[12],who
    read_argv(1,op,charsmax(op))
    read_argv(2,uid,charsmax(uid))
    who=str_to_num(uid)
    for(new id=1; id<=MaxClients; id++) {
        if(!is_user_connected(id) || get_user_userid(id)!=who) continue
        if(equal(op,"mute")) muted[id]=true
        else if(equal(op,"unmute")) muted[id]=false
        else if(equal(op,"slay") && is_user_alive(id)) user_kill(id,1)
        else if(equal(op,"kick")) server_cmd("kick #%d",who)
        break
    }
}
Trie:load_bans() {
    new Trie:bans=TrieCreate(), b=fopen(BANS,"rt")
    if (!b) return bans
    new line[320], key[65], until[16], now=get_systime()
    while (fgets(b,line,charsmax(line))) {
        if (parse(line,key,64,until,15)==2 && str_to_num(until)>now)
            TrieSetCell(bans,key,1)
    }
    fclose(b)
    return bans
}

public snapshot() {
    new f=fopen(TMP,"wt")
    if(!f) return
    new Trie:bans=Invalid_Trie, key[65]
    new nick[32], auth[48], kind[8]
    for(new id=1;id<=MaxClients;id++) {
        if(!is_user_connected(id) || is_user_hltv(id)) continue
        get_user_name(id,nick,charsmax(nick))
        replace_all(nick,charsmax(nick),"^n"," ")
        replace_all(nick,charsmax(nick),"^r"," ")
        copy(key,64,"-")
        copy(kind,7,"BOT")
        if(!is_user_bot(id)) {
            // Reload once per snapshot with humans, even after a bot-only period.
            if (bans==Invalid_Trie) bans=load_bans()
            get_user_authid(id,auth,charsmax(auth))
            copy(kind,7,"Steam")
            if(contain(auth,"STEAM_")!=0 || contain(auth,":")==-1) {
                get_user_ip(id,auth,charsmax(auth),1)
                copy(kind,7,"IP")
            }
            if(auth[0]) hash_string(auth,Hash_Sha256,key,64)
            if(TrieKeyExists(bans,key)) {
                server_cmd("kick #%d ^"PBU ban^"",get_user_userid(id))
                continue
            }
        }
        fprintf(f,"P %d %d %d %s %s %s^n",get_user_userid(id),get_user_team(id),muted[id],kind,key,nick)
    }
    if (bans!=Invalid_Trie) TrieDestroy(bans)
    for(new i=max(0,counter-16);i<counter;i++) fprintf(f,"C %s^n",messages[i%16])
    fclose(f)
    rename_file(TMP,DATA,1)
}
public plugin_end() { if(file_exists(DATA)) delete_file(DATA); }
