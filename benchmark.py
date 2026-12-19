"""Reproducible CPU benchmark using synthetic GoldSrc logs."""
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import process_time_ns

from leaderboard import leaderboard

EVENT = ('L 12/18/2026 - 12:00:00: "Alpha<1><BOT><TERRORIST>" killed '
         '"Bravo<2><BOT><CT>" with "ak47"\n')


def measure(folder, expected):
    start = process_time_ns()
    rows = leaderboard(folder)['players']
    elapsed = (process_time_ns() - start) / 1e6
    if sum(p['kills'] for p in rows) != expected:
        raise RuntimeError("Incorrect kill count")
    return elapsed


def main():
    for count in (29, 300):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for i in range(count):
                path = folder / f'L{i}.log'
                path.write_text(EVENT * 500)
            total = count * 500
            cold = measure(folder, total)
            warm, changed = [], []
            for n in range(10):
                warm.append(measure(folder, total))
                with path.open('a') as stream:
                    stream.write(EVENT)
                total += 1
                changed.append(measure(folder, total))
            print(f'{count} logs, CPU ms: cold={cold:.2f} '
                  f'warm={median(warm):.2f} one_changed={median(changed):.2f}')


if __name__ == '__main__':
    main()
