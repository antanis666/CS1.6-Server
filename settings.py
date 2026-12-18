"""Persist settings in the game configuration, not a second store."""
import os
import re
import tempfile
from pathlib import Path

GAME = Path("server/cstrike")
NAMES = GAME/"addons/amxmodx/configs/pbu_names.ini"
OPTIONS = {
    "sv_lan": (GAME/"server.cfg", ("1", "0")),
    "yb_show_latency": (GAME/"addons/yapb/conf/yapb.cfg", ("1", "0", "2")),
}


def pattern(key):
    return re.compile(r'(?im)^([ \t]*' + re.escape(key) + r'[ \t]+)"?([0-9]+)"?(?=[ \t\r]|$)')


def read_settings():
    result = {}
    for key, (path, allowed) in OPTIONS.items():
        matches = pattern(key).findall(path.read_bytes().decode("latin1")) if path.exists() else []
        value = matches[-1][1] if matches else allowed[0]
        result[key] = value if value in allowed else allowed[0]
    code = NAMES.read_bytes().strip() if NAMES.exists() else b"en"
    result["pbu_bot_names"] = "lt" if code == b"lt" else "en"
    return result


def save_setting(key, value):
    if key == "pbu_bot_names":
        if value not in ("en", "lt"):
            raise ValueError("Naudok pbu_bot_names lt arba en")
        if not (GAME/f"addons/yapb/conf/lang/{value}_names.cfg").is_file():
            raise ValueError("Nerastas botų vardų sąrašas")
        atomic_save(NAMES, value + "\n")
        return
    path, allowed = OPTIONS[key]
    if value not in allowed:
        raise ValueError("Netinkama nustatymo reikšmė")
    old = path.read_bytes().decode("latin1")
    new, count = pattern(key).subn(lambda m: m[1] + value, old)
    if not count:
        new += f"\n{key} {value}\n"
    if new == old:
        return
    atomic_save(path, new)


def atomic_save(path, new):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(new.encode("latin1"))
            f.flush()
            os.fchmod(f.fileno(), path.stat().st_mode & 0o777 if path.exists() else 0o644)
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def launch_args(map_name):
    lan = read_settings()["sv_lan"]
    args = ["./hlds_linux", "-game", "cstrike", "-console", "-port", "27015"]
    if lan == "1":
        args += ["-nomaster"]
    args += ["+maxplayers", "16", "+sv_lan", lan, "+map", map_name]
    if lan == "0":
        args += ["+setmaster", "enable", "+heartbeat"]
    return args
