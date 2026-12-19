"""Private HLDS process and game telemetry. Keep ten minutes in memory."""
from functools import lru_cache
import os
import re
import time
from collections import deque
from pathlib import Path
from statistics import median

AMXX = Path("server/cstrike/addons/amxmodx")
SNAP = AMXX / "data/pbu_perf.txt"
ERROR = re.compile(r"\b(error|exception|fatal|failed|invalid native|bad load|debug)\b|\[AMXX\]", re.I)


@lru_cache(maxsize=32)
def _error_tail(path, inode, modified, changed, size):
    with path.open("rb") as f:
        f.seek(max(0, size - 65536))
        lines = f.read(65536).decode(errors="replace").splitlines()
    return [f"{path.name}  {line[:400]}" for line in lines
            if path.name.lower().startswith("error") or ERROR.search(line)][-30:]


def errors(folder=AMXX / "logs"):
    lines = []
    try:
        paths = [(p, p.stat()) for p in folder.absolute().glob("*.log")]
        paths.sort(key=lambda item: item[1].st_mtime_ns)
        for path, st in paths[-12:]:
            lines.extend(_error_tail(path, st.st_ino, st.st_mtime_ns,
                                     st.st_ctime_ns, st.st_size))
    except OSError:
        return ["Nepavyko perskaityti AMXX žurnalų"]
    return lines[-30:]


def process_usage(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    seconds = (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")
    mib = int(fields[21]) * os.sysconf("SC_PAGE_SIZE") / 1048576
    return seconds, round(mib, 1)


class Monitor:
    def __init__(self):
        self.history = deque(maxlen=240)
        self.started = time.monotonic()
        self.wall = time.time()
        self.previous = self.frame = self.cpu = self.ram = self.players = None

    def sample(self, pid, path=SNAP):
        now = time.monotonic()
        try:
            seconds, self.ram = process_usage(pid)
            if self.previous and now > self.previous[0]:
                self.cpu = round(100 * (seconds-self.previous[1]) / (now-self.previous[0]), 1)
            self.previous = now, seconds
        except (OSError, ValueError, IndexError):
            self.cpu = self.ram = self.previous = None
        try:
            with path.open(encoding="utf-8", errors="replace") as f:
                stamp = os.fstat(f.fileno()).st_mtime
                if stamp < self.wall or abs(time.time()-stamp) > 10:
                    raise ValueError
                if self.frame and stamp == self.frame[0]:
                    return
                head, *rows = f.read(4096).splitlines()
            frames = int(head)
            players = []
            for row in rows:
                ping, loss, name = row.split(" ", 2)
                players.append(dict(name=name, ping=int(ping), loss=int(loss)))
            self.players = players
            if self.frame:
                dt = stamp-self.frame[0]
                delta = frames-self.frame[1]
                if 0 < dt <= 10 and delta > 0:
                    self.history.append([stamp, round(delta/dt, 1)])
            self.frame = stamp, frames
        except (OSError, ValueError):
            self.players = self.frame = None

    def report(self, active):
        now = time.time()
        history = [p for p in self.history if now-600 <= p[0] <= now]
        fps = history[-1][1] if active and history and self.frame and history[-1][0] == self.frame[0] else None
        warnings = []
        uptime = int(time.monotonic()-self.started) if active else 0
        if active:
            if self.players is None and uptime >= 12:
                warnings.append("Nėra naujų AMXX matavimų. Patikrink pbu_perf.amxx.")
            if fps is not None and len(history) >= 6 and fps < .7*median(p[1] for p in history[-21:-1]):
                warnings.append("FPS nukrito daugiau nei 30 % nuo ankstesnių matavimų medianos.")
            if self.cpu is not None and self.cpu >= 90:
                warnings.append("HLDS naudoja bent 90 % vieno CPU branduolio.")
            for p in self.players or []:
                if p['loss'] > 0 or p['ping'] >= 100:
                    warnings.append(f"{p['name']} · {p['ping']} ms · prarasta {p['loss']} %")
        return dict(now=now, active=active, uptime=uptime, cpu=self.cpu if active else None,
                    ram=self.ram if active else None, fps=fps, history=history,
                    players=self.players if active else None, warnings=warnings, errors=errors())


class RustMonitor:
    """Optional local worker. Keep disk writes off the HTTP server thread."""
    def __init__(self, binary=Path("monitor/target/release/cs16-monitor"),
                 folder=Path(".run/monitor")):
        import subprocess
        import threading
        self.latest = None
        self.last = None
        self.child = subprocess.Popen([binary, folder], stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, bufsize=0)
        os.set_blocking(self.child.stdin.fileno(), False)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        import json
        with self.child.stdout as stream:
            for line in stream:
                self.latest = json.loads(line)

    def send(self, monitor):
        if self.child.poll() is not None:
            raise BrokenPipeError("cs16-monitor")
        if monitor.cpu is None or monitor.ram is None:
            return
        point = monitor.history[-1] if monitor.history else None
        stamp = int(time.time())
        if point and monitor.frame and point[0] == monitor.frame[0]:
            key, fps = point
        else:
            key, fps = stamp // 3, -1
        if key == self.last:
            return
        line = f"{stamp} {monitor.cpu} {monitor.ram} {fps}\n".encode()
        if self.child.stdin.write(line) == len(line):
            self.last = key

    def summary(self):
        result = self.latest
        if result and self.child.poll() is None and abs(time.time()-result['stamp']) < 10:
            return result

    def close(self):
        import subprocess
        self.child.stdin.close()
        try:
            self.child.wait(timeout=1)
        except subprocess.TimeoutExpired:
            self.child.kill()
            self.child.wait()
