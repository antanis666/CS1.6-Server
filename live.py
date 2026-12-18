import os
from settings import read_settings
import time
from pathlib import Path

SNAP = Path("server/cstrike/addons/amxmodx/data/pbu_status.txt")


def status(path=SNAP):
    base = dict(online=False, address=os.getenv("CS_CONNECT", "127.0.0.1:27015"),
                playerlist=[])
    try:
        with path.open(encoding="utf-8", errors="replace") as stream:
            stamp = os.fstat(stream.fileno()).st_mtime
            if abs(time.time() - stamp) > 12:
                return base
            header, current, following, name, *rows = stream.read(8192).splitlines()
        maximum, seconds = map(int, header.split())
        players = []
        for line in rows:
            team, score, bot, nick = line.split(" ", 3)
            players.append(dict(name=nick, team={"1":"T","2":"CT"}.get(team,"SPEC"),
                                score=int(score), bot=bot == "1"))
        if not current or not len(players) <= maximum <= 32:
            return base
    except (OSError, ValueError):
        return base
    bots = sum(p["bot"] for p in players)
    return dict(online=True, showBots=read_settings()["yb_show_latency"] == "1", name=name, address=base["address"], map=current,
                nextmap=following, seconds=seconds, timestamp=stamp,
                timeleft="∞" if seconds < 0 else f"{seconds//60:02}:{seconds%60:02}",
                players_bots=f"{len(players)}/{maximum} ({bots} bot.)", playerlist=players)


def publish(folder=Path("public-state"), snapshot=SNAP):
    """Export a single read-only snapshot for the isolated public site."""
    import json
    target = folder / "status.json"
    data = status(snapshot)
    data["address"] = os.getenv("PUBLIC_GAME_ADDRESS", "").strip()
    content = json.dumps(data).encode()
    if target.exists() and target.read_bytes() == content:
        return
    temp = folder / "status.json.tmp"
    temp.write_bytes(content)
    temp.chmod(0o644)
    temp.replace(target)
