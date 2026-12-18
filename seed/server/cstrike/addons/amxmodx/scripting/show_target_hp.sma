#include <amxmodx>

#define PLUGIN_NAME    "Show Target HP"
#define PLUGIN_VERSION "1.0.0"
#define PLUGIN_AUTHOR  "CS16 Server Project"

new g_enabled

public plugin_init()
{
    register_plugin(PLUGIN_NAME, PLUGIN_VERSION, PLUGIN_AUTHOR)
    g_enabled = register_cvar("show_target_hp", "1")

    // Damage event is sent to the player who was hit. HP has already been reduced.
    register_event("Damage", "event_damage", "b", "2!0")
}

public event_damage(victim)
{
    if (!get_pcvar_num(g_enabled) || !is_user_alive(victim))
    {
        return
    }

    new attacker = get_user_attacker(victim)
    if (attacker < 1 || attacker > 32 || attacker == victim || !is_user_connected(attacker))
    {
        return
    }

    client_print(attacker, print_center, "Liko HP: %d", get_user_health(victim))
}
