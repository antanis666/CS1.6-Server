"""Aggregate completed GoldSrc kill events from local game logs."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import re

PLAYER = r'"(.{1,64}?)<\d+><([^<>]*)><[^<>]*>"'
KILL = re.compile(r'^L (\d\d/\d\d/\d{4}) - (\d\d:\d\d:\d\d): ' + PLAYER +
                  ' killed ' + PLAYER + r' with "([^"]+)"')


@lru_cache(maxsize=256)
def parse(path, modified, size):
    kills, deaths, weapons = Counter(), Counter(), Counter()
    latest = ''
    with path.open(encoding='utf-8', errors='replace') as stream:
        for line in stream:
            if not line.endswith('\n') or not (match := KILL.match(line)):
                continue
            date, time, a, aid, b, bid, weapon = match.groups()
            month, day, year = date.split('/')
            latest = max(latest, f'{year}-{month}-{day} {time}')
            attacker = (a, aid == 'BOT')
            kills[attacker] += 1
            deaths[b, bid == 'BOT'] += 1
            weapons[attacker, weapon] += 1
    return kills, deaths, weapons, latest


def leaderboard(folder=Path('server/cstrike/logs')):
    kills, deaths, weapons = Counter(), Counter(), Counter()
    latest = ''
    for path in folder.glob('L*.log'):
        try:
            stat = path.stat()
            k, d, w, date = parse(path, stat.st_mtime_ns, stat.st_size)
        except FileNotFoundError:
            continue
        kills.update(k)
        deaths.update(d)
        weapons.update(w)
        latest = max(latest, date)
    arsenal = {p: {} for p in kills}
    for (p, weapon), count in weapons.most_common():
        arsenal[p][weapon] = count
    ranking = sorted(kills.keys() | deaths.keys(), key=lambda p: (-kills[p], deaths[p], p))
    return dict(latest=latest, players=[
        dict(name=p[0], bot=p[1], kills=kills[p], deaths=deaths[p], weapons=arsenal.get(p, {}))
        for p in ranking])
