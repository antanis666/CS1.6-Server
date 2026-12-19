"""Measure an isolated Linux HLDS copy with 0, 8, 16, 24 and 32 YaPB bots."""
import argparse
import json
import hashlib
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import tempfile
import time

from performance import Monitor

SCENARIOS = (0, 8, 16, 24, 32)


def configure(game, bots):
    cfg = game / 'addons/yapb/conf/yapb.cfg'
    text = cfg.read_bytes().decode('latin1')
    for key, value in dict(yb_quota_mode='normal', yb_quota=bots,
                           yb_autovacate=0, yb_autovacate_keep_slots=0,
                           yb_join_after_player=0).items():
        text, count = re.subn(rf'(?m)^{key}[ \t]+[^\n]*', f'{key} "{value}"', text)
        if not count:
            raise ValueError(f'Missing {key}')
    cfg.write_bytes(text.encode('latin1'))


def sample(child, data, bots, seconds):
    monitor = Monitor()
    deadline = time.monotonic() + 120
    ready = None
    cpu, ram, peaks = [], [], []
    slow = total = 0
    last_time = None
    while True:
        if child.poll() is not None:
            raise RuntimeError(f'HLDS exited ({child.returncode})')
        now = time.monotonic()
        monitor.sample(child.pid, data / 'pbu_perf.txt')
        try:
            path = data / 'pbu_status.txt'
            header, level, _, _, *rows = path.read_text(errors='replace').splitlines()
            valid = (abs(time.time() - path.stat().st_mtime) < 10
                     and header.split()[0] == '32' and level == 'de_dust2'
                     and len(rows) == bots and all(r.split()[2] == '1' for r in rows))
        except (OSError, ValueError, IndexError):
            valid = False
        if not valid:
            if ready is not None or now > deadline:
                raise RuntimeError(f'Expected {bots} bots on de_dust2 with 32 slots')
        elif ready is None:
            ready = now + 15
        elif now >= ready:
            if not cpu:
                monitor.history.clear()
                monitor.frame = None
            if monitor.cpu is None:
                raise RuntimeError('Missing /proc CPU sample')
            cpu.append(monitor.cpu)
            ram.append(monitor.ram)
            try:
                with (data / 'lab_time.txt').open() as stream:
                    stamp = os.fstat(stream.fileno()).st_mtime
                    peak, over, count = stream.read(100).split()
                if stamp != last_time and abs(time.time()-stamp) < 10:
                    if last_time is not None and stamp - last_time > 5:
                        raise RuntimeError('Missing frame time interval')
                    if now - ready >= 3 and 0 < float(peak) < 60000 and 0 <= int(over) <= int(count) > 0:
                        peaks.append(float(peak))
                        slow += int(over)
                        total += int(count)
                    last_time = stamp
            except (OSError, ValueError):
                pass
            if now - ready >= seconds:
                break
        time.sleep(1)
    fps = [value for _, value in monitor.history]
    if len(fps) < seconds // 4:
        raise RuntimeError('Insufficient pbu_perf samples')
    if len(peaks) < seconds // 4:
        raise RuntimeError('Insufficient frame_time samples')
    return dict(peak_engine_frame_ms=max(peaks), frames_over_20ms=slow,
                frames_observed=total, bots=bots, seconds=seconds, fps_samples=len(fps),
                median_fps=median(fps), min_3s_fps=min(fps),
                median_cpu_pct=median(cpu), peak_rss_mib=max(ram))


ADMIN = Path('cstrike/addons/amxmodx/plugins/pbu_admin.amxx')


def run(bots, seconds, variant='server'):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'server'
        shutil.copytree('server', root, symlinks=True)
        for link in root.rglob('*'):
            if link.is_symlink() and not link.resolve().is_relative_to(root):
                raise ValueError('External symlink in server copy')
        game = root / 'cstrike'
        data = game / 'addons/amxmodx/data'
        if variant == 'seed':
            shutil.copyfile(Path('seed/server') / ADMIN, root / ADMIN)
        digest = hashlib.sha256((root / ADMIN).read_bytes()).hexdigest()
        shutil.copyfile('lab/frame_time.amxx', data.parent / 'plugins/frame_time.amxx')
        with (data.parent / 'configs/plugins.ini').open('a') as config:
            config.write('\nframe_time.amxx\n')
        for name in ('lab_time.txt', 'pbu_status.txt', 'pbu_perf.txt', 'pbu_admin.txt'):
            (data / name).unlink(missing_ok=True)
        configure(game, bots)
        args = ['./hlds_linux', '-game', 'cstrike', '-console', '-nomaster',
                '-ip', '127.0.0.1', '-port', '27065', '+sv_lan', '1',
                '+maxplayers', '32', '+map', 'de_dust2']
        with subprocess.Popen(args, cwd=root, env={**os.environ, 'HOME': tmp,
                              'LD_LIBRARY_PATH': '.'}, stdin=subprocess.PIPE,
                              stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT) as child:
            try:
                result = sample(child, data, bots, seconds)
                roster = data / 'pbu_admin.txt'
                if not roster.exists() or abs(time.time() - roster.stat().st_mtime) > 8:
                    raise RuntimeError('No fresh pbu_admin snapshot')
                return dict(result, admin=variant, admin_sha256=digest)
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', default=60, type=int)
    parser.add_argument('--compare-admin', action='store_true',
                        help='Also test the seed admin plugin in a fresh server copy')
    args = parser.parse_args()
    if not 20 <= args.seconds <= 600:
        parser.error('Use 20–600 seconds')
    for bots in SCENARIOS:
        for variant in (('server', 'seed') if args.compare_admin else ('server',)):
            try:
                print(json.dumps(run(bots, args.seconds, variant)), flush=True)
            except (OSError, RuntimeError, ValueError) as exc:
                parser.exit(1, f'{variant}, {bots} bots: {exc}\n')
