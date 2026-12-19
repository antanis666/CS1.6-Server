#include <amxmodx>
#include <engine>

#define TEMP "addons/amxmodx/data/lab_time.tmp"
#define SNAP "addons/amxmodx/data/lab_time.txt"

new Float:peak
new slow, total

public plugin_init() {
    register_plugin("Lab frame time", "1.0", "PBU")
    set_task(3.0, "sample", 0, "", 0, "b")
}

public server_frame() {
    new Float:dt = get_global_float(GL_frametime)
    if (dt > peak) peak = dt
    if (dt > 0.020) slow++
    total++
}

public sample() {
    new file = fopen(TEMP, "wt")
    if (!file) return
    fprintf(file, "%.3f %d %d^n", peak * 1000.0, slow, total)
    fclose(file)
    rename_file(TEMP, SNAP, 1)
    peak = 0.0
    slow = total = 0
}
