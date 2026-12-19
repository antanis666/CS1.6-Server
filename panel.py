"""Local supervisor for a single CS 1.6 process."""
import errno
import management
import time
from performance import Monitor, RustMonitor
from settings import OPTIONS, launch_args, read_settings, save_setting

from leaderboard import leaderboard
from live import status, publish
import http.client
import json
import os
import pty
import re
import secrets
import signal
import subprocess
import sys
import threading
import tty
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

monitor = Monitor()
worker = None
HOST = "127.0.0.1"
PORT = 8765
ADDRESS = f"{HOST}:{PORT}"
KEY = Path(".run/key")
logs = deque(maxlen=400)
process = None
console = None


def maps():
    return sorted(p.stem for p in Path("server/cstrike/maps").glob("*.bsp")
                  if re.fullmatch(r"[a-zA-Z0-9_-]{1,31}", p.stem))


def profile_maps():
    return management.cycle(management.mode(), maps())


def sync_maps():
    code = management.mode()
    if management.cycle_path(code).exists() or (Path('config') / f'pbu_{code}.txt').exists():
        names = profile_maps()
        if names:
            management.sync_cycle(code,names)
        return
    path = Path("server/cstrike/addons/amxmodx/configs/maps.ini")
    if not path.parent.is_dir():
        return
    old = path.read_text(errors="replace") if path.exists() else ""
    existing = {line.split()[0] for line in old.splitlines() if line.strip()}
    missing = [m for m in maps() if m not in existing]
    if missing:
        with path.open("a") as out:
            if old and not old.endswith("\n"):
                out.write("\n")
            out.writelines(m + "\n" for m in missing)


def running():
    return process is not None and process.poll() is None


def read_output(child, fd):
    pending = b""
    try:
        while chunk := os.read(fd, 4096):
            *lines, pending = (pending + chunk).split(b"\n")
            logs.extend(line.decode(errors="replace").rstrip() for line in lines)
            pending = pending[-4096:]
    except OSError as exc:
        if exc.errno != errno.EIO:
            logs.append(str(exc))
    finally:
        if pending:
            logs.append(pending.decode(errors="replace"))
        os.close(fd)
        logs.append(f"HLDS baigė darbą (kodas {child.wait()})")


def command(value):
    if not running() or not value.strip() or len(value.encode()) > 240 or not value.isprintable():
        raise ValueError("Patikrink komandą ir serverio būseną")
    os.write(console, (value + "\n").encode())


def close_worker():
    global worker
    if worker:
        worker.close()
        worker = None


def stop():
    close_worker()
    if running():
        try:
            command("quit")
            process.wait(timeout=5)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def action(op, arg):
    global process, console, monitor
    if op == "manage":
        return management.handle(arg,running(),command,maps())
    if op == "performance":
        report = monitor.report(running())
        report["rust"] = worker.summary() if worker and report["active"] else None
        return report
    if op == "stats":
        return leaderboard()
    if op == "start":
        if running():
            raise ValueError("Serveris jau veikia")
        profile = management.mode()
        names = profile_maps()
        if not names:
            raise ValueError("Profilis neturi įdiegtų žemėlapių")
        arg = arg or names[0]
        if arg not in names:
            raise ValueError("Žemėlapis nepriklauso aktyviam profiliui")
        subprocess.run(["./cs", "check"], check=True, stdout=subprocess.DEVNULL)
        sync_maps()
        master, slave = pty.openpty()
        try:
            tty.setraw(slave)
            process = subprocess.Popen(
                launch_args(arg),
                cwd="server", stdin=slave, stdout=slave, stderr=slave,
                env={**os.environ, "LD_LIBRARY_PATH": "."}, start_new_session=True)
        except BaseException:
            os.close(master)
            raise
        finally:
            os.close(slave)
        close_worker()
        monitor = Monitor()
        console = master
        logs.append(f"HLDS • {arg}")
        threading.Thread(target=read_output, args=(process, master), daemon=True).start()
    elif op == "stop":
        stop()
    elif op in OPTIONS or op == "pbu_bot_names":
        if op == "sv_lan" and running():
            raise ValueError("Prieš keičiant tinklo režimą sustabdyk žaidimo serverį.")
        save_setting(op, arg)
        if running():
            command(f"{op} {arg}")
    elif op == "cmd":
        parts = arg.split()
        if parts and parts[0].lower() in ('changelevel','amx_map','amx_votemap','map'):
            allowed = profile_maps()
            if len(parts)<2 or any(name not in allowed for name in parts[1:]):
                raise ValueError("Žemėlapis nepriklauso aktyviam profiliui")
        names_cmd = re.fullmatch(r'(?i)\s*pbu_bot_names(?:\s+"?(\w+)"?)?\s*',arg)
        if names_cmd:
            if names_cmd[1]:
                return action("pbu_bot_names", names_cmd[1].lower())
            logs.append("pbu_bot_names " + read_settings()["pbu_bot_names"])
            return action("state","")
        match = re.fullmatch(r'(?i)\s*(sv_lan|yb_show_latency)\s+"?(\d+)"?\s*', arg)
        if match:
            return action(match[1].lower(), match[2])
        command(arg)
    elif op == "backup":
        logs.append(subprocess.check_output(["./cs", "backup"], text=True).strip())
    elif op != "state":
        raise ValueError("Nežinomas veiksmas")
    return dict(active=running(), profile=management.mode(), settings=read_settings(), maps=profile_maps(), lines=list(logs)[-180:])


class PanelServer(HTTPServer):
    next_sample = 0
    next_export = 0
    next_worker = 0

    def service_actions(self):
        global worker
        now = time.monotonic()
        if now >= self.next_export:
            self.next_export = now + 2
            try:
                publish()
            except OSError as exc:
                self.next_export = now + 60
                logs.append(f"Būsenos eksportas nepavyko: {exc}")
        if not running():
            self.next_worker = 0
            close_worker()
            return
        if now >= self.next_sample:
            self.next_sample = now + 1
            monitor.sample(process.pid)
            try:
                if worker is None and now >= self.next_worker:
                    if Path("monitor/target/release/cs16-monitor").is_file():
                        worker = RustMonitor()
                    else:
                        self.next_worker = now + 30
                if worker:
                    worker.send(monitor)
            except OSError as exc:
                logs.append(f"cs16-monitor neveikia: {exc}")
                close_worker()
                self.next_worker = now + 30


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        ancestor = "'self'" if self.path == "/live" else "'none'"
        self.send_header("Content-Security-Policy", f"default-src 'self'; frame-ancestors {ancestor}; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/status" and self.headers.get("Host") == ADDRESS:
            return self.reply(json.dumps(status()).encode())
        files = {"/admin.js": ("admin.js", "text/javascript"), "/live": ("live.html", "text/html"), "/live.css": ("live.css", "text/css"),
                 "/live.js": ("live.js", "text/javascript"), "/": ("index.html", "text/html"), "/ui.js": ("ui.js", "text/javascript"),
                 "/style.css": ("style.css", "text/css")}
        if self.headers.get("Host") != ADDRESS or self.path not in files:
            return self.send_error(404)
        path, mime = files[self.path]
        self.reply(Path(path).read_bytes(), mime)

    def do_POST(self):
        if (self.path not in ("/api","/upload") or self.headers.get("Host") != ADDRESS
                or self.headers.get("Origin", "http://" + ADDRESS) != "http://" + ADDRESS
                or not secrets.compare_digest(self.headers.get("Authorization", "").encode(),
                                              ("Bearer " + token).encode())):
            return self.reply(b'{"error":"Prisijunk per terminalo nuoroda"}', status=403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if self.path == "/upload":
                if not 124 <= size <= 32*1024*1024:
                    raise ValueError("Netinkamas BSP dydis")
                self.connection.settimeout(10)
                blob = self.rfile.read(size)
                if len(blob)!=size:
                    raise ValueError("Nebaigtas įkėlimas")
                management.upload(self.headers.get("X-Map",""),blob)
                return self.reply(b'{"ok":true}')
            if not 0 < size <= 16384:
                raise ValueError("Netinkamas dydis")
            data = json.loads(self.rfile.read(size))
            result = action(data["op"], data.get("arg", ""))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
            return self.reply(json.dumps(dict(error=str(exc))).encode(), status=400)
        self.reply(json.dumps(result).encode())


if __name__ == "__main__":
    if len(sys.argv) > 1:
        try:
            conn = http.client.HTTPConnection(HOST, PORT, timeout=15)
            conn.request("POST", "/api", json.dumps(dict(op=sys.argv[1], arg=" ".join(sys.argv[2:]))),
                         {"Authorization": "Bearer " + KEY.read_text()})
            reply = json.load(conn.getresponse())
        except OSError:
            sys.exit("Pirmiausia paleisk ./cs web")
        if "error" in reply:
            sys.exit(reply["error"])
        print("Komanda perduota. Atsakymą žiūrėk naršyklėje.")
    else:
        os.umask(0o077)
        with PanelServer((HOST, PORT), Handler) as server:
            KEY.parent.mkdir(exist_ok=True)
            token = secrets.token_urlsafe(32)
            KEY.write_text(token)
            print(f"http://{ADDRESS}/#{token}", flush=True)
            signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                stop()
                KEY.unlink(missing_ok=True)
