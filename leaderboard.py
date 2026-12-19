"""Aggregate completed GoldSrc kill events from local game logs."""
from collections import Counter
from threading import Lock
from pathlib import Path
import re

PLAYER = r'"(.{1,64}?)<\d+><([^<>]*)><[^<>]*>"'
KILL = re.compile(r'^L (\d\d/\d\d/\d{4}) - (\d\d:\d\d:\d\d): ' + PLAYER +
                  ' killed ' + PLAYER + r' with "([^"]+)"')


def parse(path):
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


# Keep only the latest version of each log in the current directory.
_cache = {}
_lock = Lock()


def summaries(folder):
    global _cache
    current = {}
    with _lock:
        for path in folder.absolute().glob('L*.log'):
            try:
                stat = path.stat()
                version = (stat.st_dev, stat.st_ino, stat.st_mtime_ns,
                           stat.st_ctime_ns, stat.st_size)
                entry = _cache.get(path)
                if entry is None or entry[0] != version:
                    entry = version, parse(path)
                current[path] = entry
            except FileNotFoundError:
                continue  # Rotated during the scan.
        _cache = current
    return current.values()


def leaderboard(folder=Path('server/cstrike/logs')):
    kills, deaths, weapons = Counter(), Counter(), Counter()
    latest = ''
    for _, (k, d, w, date) in summaries(folder):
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
