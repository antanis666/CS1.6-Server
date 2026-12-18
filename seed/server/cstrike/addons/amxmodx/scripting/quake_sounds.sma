#include <amxmodx>

#define PLUGIN_NAME    "Quake Announcer Sounds"
#define PLUGIN_VERSION "1.0.0"
#define PLUGIN_AUTHOR  "CS16 Server Project"

enum SoundEvent
{
    SOUND_FIRST_BLOOD = 0,
    SOUND_HEADSHOT,
    SOUND_DOUBLE_KILL,
    SOUND_TRIPLE_KILL,
    SOUND_MONSTER_KILL,
    SOUND_KILLING_SPREE,
    SOUND_GODLIKE,
    SOUND_PREPARE,
    SOUND_PLAY,
    SOUND_EVENT_COUNT
}

new const g_soundPath[SOUND_EVENT_COUNT][] =
{
    "quake/firstblood.wav",
    "quake/headshot.wav",
    "quake/doublekill.wav",
    "quake/triplekill.wav",
    "quake/monsterkill.wav",
    "quake/killingspree.wav",
    "quake/godlike.wav",
    "quake/prepare.wav",
    "quake/play.wav"
}

new const g_soundName[SOUND_EVENT_COUNT][] =
{
    "first blood",
    "headshot",
    "double kill",
    "triple kill",
    "monster kill",
    "killing spree",
    "godlike",
    "prepare",
    "play"
}

new bool:g_soundReady[SOUND_EVENT_COUNT]
new g_comboKills[33]
new Float:g_lastKillAt[33]
new g_killStreak[33]
new bool:g_firstBlood
new g_pcvarEnabled
new g_pcvarRoundSounds
new g_pcvarComboWindow
new g_pcvarSpreeKills
new g_pcvarGodlikeKills

public plugin_precache()
{
    new filePath[96]

    for (new event = 0; event < SOUND_EVENT_COUNT; event++)
    {
        formatex(filePath, charsmax(filePath), "sound/%s", g_soundPath[event])

        if (file_exists(filePath))
        {
            precache_sound(g_soundPath[event])
            g_soundReady[event] = true
        }
    }
}

public plugin_init()
{
    register_plugin(PLUGIN_NAME, PLUGIN_VERSION, PLUGIN_AUTHOR)

    g_pcvarEnabled = register_cvar("qs_enabled", "1")
    g_pcvarRoundSounds = register_cvar("qs_round_sounds", "1")
    g_pcvarComboWindow = register_cvar("qs_combo_window", "2.0")
    g_pcvarSpreeKills = register_cvar("qs_spree_kills", "5")
    g_pcvarGodlikeKills = register_cvar("qs_godlike_kills", "10")

    register_event("DeathMsg", "event_death", "a")
    register_event("HLTV", "event_new_round", "a", "1=0", "2=0")

    for (new event = 0; event < SOUND_EVENT_COUNT; event++)
    {
        if (!g_soundReady[event])
        {
            log_amx("Missing sound/%s (%s); that event is disabled", g_soundPath[event], g_soundName[event])
        }
    }
}

public plugin_cfg()
{
    server_cmd("exec addons/amxmodx/configs/quake_sounds.cfg")
    server_exec()
}

public event_new_round()
{
    g_firstBlood = true

    for (new id = 1; id <= 32; id++)
    {
        g_comboKills[id] = 0
        g_lastKillAt[id] = 0.0
        g_killStreak[id] = 0
    }

    if (!get_pcvar_num(g_pcvarEnabled) || !get_pcvar_num(g_pcvarRoundSounds))
    {
        return
    }

    play_sound(SOUND_PREPARE)

    new Float:freezeTime = get_cvar_float("mp_freezetime")
    if (freezeTime < 0.1)
    {
        freezeTime = 0.1
    }
    set_task(freezeTime, "task_play_round")
}

public task_play_round()
{
    if (get_pcvar_num(g_pcvarEnabled) && get_pcvar_num(g_pcvarRoundSounds))
    {
        play_sound(SOUND_PLAY)
    }
}

public event_death()
{
    if (!get_pcvar_num(g_pcvarEnabled))
    {
        return
    }

    new attacker = read_data(1)
    new victim = read_data(2)
    new headshot = read_data(3)

    if (victim < 1 || victim > 32)
    {
        return
    }

    g_killStreak[victim] = 0
    g_comboKills[victim] = 0
    g_lastKillAt[victim] = 0.0

    if (attacker < 1 || attacker > 32 || attacker == victim)
    {
        return
    }

    new Float:now = get_gametime()
    new Float:comboWindow = get_pcvar_float(g_pcvarComboWindow)

    if (g_lastKillAt[attacker] > 0.0 && now - g_lastKillAt[attacker] <= comboWindow)
    {
        g_comboKills[attacker]++
    }
    else
    {
        g_comboKills[attacker] = 1
    }

    g_lastKillAt[attacker] = now
    g_killStreak[attacker]++

    if (g_firstBlood)
    {
        g_firstBlood = false
        play_sound(SOUND_FIRST_BLOOD)
    }
    else if (g_comboKills[attacker] >= 4)
    {
        play_sound(SOUND_MONSTER_KILL)
    }
    else if (g_comboKills[attacker] == 3)
    {
        play_sound(SOUND_TRIPLE_KILL)
    }
    else if (g_comboKills[attacker] == 2)
    {
        play_sound(SOUND_DOUBLE_KILL)
    }
    else if (headshot)
    {
        play_sound(SOUND_HEADSHOT)
    }
    else if (g_killStreak[attacker] >= get_pcvar_num(g_pcvarGodlikeKills))
    {
        play_sound(SOUND_GODLIKE)
    }
    else if (g_killStreak[attacker] == get_pcvar_num(g_pcvarSpreeKills))
    {
        play_sound(SOUND_KILLING_SPREE)
    }
}

play_sound(SoundEvent:event)
{
    if (g_soundReady[event])
    {
        client_cmd(0, "spk ^"%s^"", g_soundPath[event])
    }
}
