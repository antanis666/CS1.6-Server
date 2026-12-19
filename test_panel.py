import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

import panel


class PanelTest(unittest.TestCase):
    def request(self, op, arg="", token="test", origin="http://" + panel.ADDRESS):
        body = json.dumps(dict(op=op, arg=arg)).encode()
        raw = (f"POST /api HTTP/1.0\r\nHost: {panel.ADDRESS}\r\nOrigin: {origin}\r\n"
               f"Authorization: Bearer {token}\r\nContent-Length: {len(body)}\r\n\r\n")
        sock = Mock()
        sock.makefile.return_value = io.BytesIO(raw.encode() + body)
        panel.Handler(sock, ("127.0.0.1", 1), Mock())
        response = b"".join(call.args[0] for call in sock.sendall.call_args_list)
        head, data = response.split(b"\r\n\r\n", 1)
        return int(head.split()[1]), json.loads(data)

    def test_control(self):
        panel.token = "test"
        self.assertEqual(self.request("state", token="bad")[0], 403)
        self.assertEqual(self.request("state", origin="http://example.org")[0], 403)
        with tempfile.TemporaryDirectory() as tmp:
            old = Path.cwd()
            os.chdir(tmp)
            try:
                Path("server/cstrike/maps").mkdir(parents=True)
                Path("server/cstrike/maps/fy_pool_day.bsp").touch()
                for path, code in [("cs", "exit 0"), ("server/hlds_linux",
                        'while read -r line; do echo "received $line"; [ "$line" = quit ] && exit 0; done')]:
                    Path(path).write_text("#!/bin/sh\n" + code + "\n")
                    Path(path).chmod(0o700)
                self.assertEqual(self.request("start", "../bad")[0], 400)
                self.assertTrue(self.request("start", "fy_pool_day")[1]["active"])
                self.assertEqual(self.request("start", "fy_pool_day")[0], 400)
                self.assertEqual(self.request("cmd", "status\nquit")[0], 400)
                self.assertEqual(self.request("sv_lan", "0")[0], 400)
                cfg = Path("server/cstrike/addons/yapb/conf/yapb.cfg")
                cfg.parent.mkdir(parents=True)
                cfg.write_text('yb_show_latency "2"\n')
                self.assertEqual(self.request("yb_show_latency", "1")[0], 200)
                self.assertEqual(self.request("cmd", "status")[0], 200)
                for _ in range(100):
                    if "received status" in panel.logs:
                        break
                    time.sleep(.01)
                self.assertIn("received status", panel.logs)
                self.assertIn("received yb_show_latency 1", panel.logs)
                self.assertFalse(self.request("stop")[1]["active"])
                self.assertEqual(panel.process.returncode, 0)
            finally:
                panel.stop()
                os.chdir(old)

    def test_stats(self):
        panel.token = "test"
        self.assertEqual(self.request("stats", token="bad")[0], 403)
        with tempfile.TemporaryDirectory() as tmp:
            old = Path.cwd()
            os.chdir(tmp)
            try:
                path = Path("server/cstrike/logs/L1218000.log")
                path.parent.mkdir(parents=True)
                self.assertEqual(self.request("stats")[1]["players"], [])
                event = ('L 12/18/2026 - 09:51:50: "A<4><STEAM_ID_LAN><CT>" '
                         'killed "A<5><BOT><TERRORIST>" with "deagle"\n')
                path.write_text(event + event[:-1])
                stats = self.request("stats")[1]
                self.assertEqual(stats, self.request("stats")[1])
                human, bot = stats["players"]
                self.assertFalse(human["bot"])
                self.assertTrue(bot["bot"])
                self.assertEqual(human["weapons"], {"deagle": 1})
                self.assertEqual(bot["deaths"], 1)
                with path.open('a') as f:
                    f.write('\n')
                self.assertEqual(self.request("stats")[1]["players"][0]["kills"], 2)
            finally:
                os.chdir(old)

    def test_status(self):
        from live import status
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"snap"
            self.assertFalse(status(path)["online"])
            path.write_text("16 488\nawp_lego_2\nde_dust2\nPalangos Butu Ukis\n2 16 1 Briedis Ant Extasy\n1 -1 0 Test\n")
            data = status(path)
            self.assertTrue(data["online"])
            self.assertEqual(data["timeleft"], "08:08")
            self.assertEqual(data["players_bots"], "2/16 (1 bot.)")
            self.assertEqual(data["playerlist"][0]["team"], "CT")
            self.assertEqual(data["playerlist"][1]["score"], -1)
            os.utime(path, (1,1))
            self.assertFalse(status(path)["online"])
            self.assertEqual(status(path)["playerlist"], [])
            path.write_text("16 -1\nde_dust2\n\nCS\n")
            self.assertEqual(status(path)["timeleft"], "∞")
            path.write_text("16 5\n")
            self.assertFalse(status(path)["online"])

    def test_map_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = Path.cwd()
            os.chdir(tmp)
            try:
                maps = Path("server/cstrike/maps")
                maps.mkdir(parents=True)
                ini = maps.parent / "addons/amxmodx/configs/maps.ini"
                ini.parent.mkdir(parents=True)
                ini.write_text("; keep\nde_dust2")
                for name in ("de_dust2", "fy_pool_day", "bad;cmd"):
                    (maps / (name + ".bsp")).touch()
                panel.sync_maps()
                panel.sync_maps()
                self.assertEqual(ini.read_text(), "; keep\nde_dust2\nfy_pool_day\n")
            finally:
                os.chdir(old)

    def test_performance(self):
        from performance import Monitor, errors
        from unittest.mock import patch
        panel.token = "test"
        self.assertEqual(self.request("performance", token="bad")[0], 403)
        self.assertEqual(self.request("performance")[0], 200)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"snap"
            monitor = Monitor()
            monitor.wall = 0
            start = int(time.time()) - 20
            for i in range(7):
                stamp = start + i*3
                frames = i*300 if i<6 else 1650
                path.write_text(f"{frames}\n110 2 Test Player\n")
                os.utime(path, (stamp, stamp))
                with patch("performance.time.time", return_value=stamp):
                    monitor.sample(os.getpid(), path)
                    monitor.sample(os.getpid(), path)
            data = monitor.report(True)
            self.assertEqual(data["fps"], 50)
            self.assertEqual(len(data["history"]), 6)
            self.assertGreater(data["ram"], 0)
            self.assertEqual(data["players"][0]["loss"], 2)
            self.assertTrue(any("FPS" in line for line in data["warnings"]))
            self.assertTrue(any("Test Player" in line for line in data["warnings"]))
            self.assertIsNone(monitor.report(False)["fps"])
            os.utime(path,(1,1))
            monitor.sample(os.getpid(), path)
            self.assertIsNone(monitor.report(True)["players"])
            self.assertIsNone(monitor.report(True)["fps"])
            (Path(tmp)/"L.log").write_text("CRC mismatch\nRun time error 10\n")
            self.assertEqual(errors(Path(tmp)), ["L.log  Run time error 10"])

    def test_public_export(self):
        from live import publish
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, PUBLIC_GAME_ADDRESS=""):
            folder = Path(tmp)
            snap = folder / "game"
            out = folder / "status.json"
            publish(folder, snap)
            self.assertFalse(json.loads(out.read_bytes())["online"])
            snap.write_text("16 488\nde_dust2\ncs_office\nTest\n2 1 0 Test Player\n")
            publish(folder, snap)
            payload = json.loads(out.read_bytes())
            self.assertEqual(payload["address"], "")
            self.assertEqual(payload["name"], "Test")
            self.assertNotIn("lines", payload)
            self.assertEqual(out.stat().st_mode & 0o777, 0o644)
            os.environ["PUBLIC_GAME_ADDRESS"] = "game.example.org:27015"
            publish(folder, snap)
            self.assertEqual(json.loads(out.read_bytes())["address"], os.environ["PUBLIC_GAME_ADDRESS"])
            os.utime(snap,(1,1))
            publish(folder, snap)
            self.assertEqual(json.loads(out.read_bytes())["playerlist"], [])

    def test_persistent_modes(self):
        from settings import launch_args, OPTIONS
        panel.token = "test"
        with tempfile.TemporaryDirectory() as tmp:
            old = Path.cwd()
            os.chdir(tmp)
            try:
                for key, (path, _) in OPTIONS.items():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(f'// Keep\n{key} "1"\n')
                self.assertIn("-nomaster", launch_args("cs_office"))
                self.assertEqual(self.request("sv_lan", "0", token="bad")[0], 403)
                self.assertEqual(self.request("sv_lan", "0")[0], 200)
                args = launch_args("cs_office")
                self.assertNotIn("-nomaster", args)
                self.assertNotIn("+setmaster", args)
                self.assertNotIn("+heartbeat", args)
                self.assertEqual(args[-2:], ["+map", "cs_office"])
                self.assertEqual(args[args.index("+sv_lan")+1], "0")
                self.assertEqual(self.request("cmd", "sv_lan 1")[0], 200)
                self.assertEqual(self.request("yb_show_latency", "2")[0], 200)
                self.assertEqual(self.request("state")[1]["settings"]["yb_show_latency"], "2")
                self.assertEqual(self.request("yb_show_latency", "3")[0], 400)
                self.assertEqual(self.request("cmd", "yb_show_latency 1")[0], 200)
                self.assertTrue(OPTIONS["yb_show_latency"][0].read_text().startswith("// Keep"))
            finally:
                os.chdir(old)

    def test_bot_names(self):
        from settings import GAME, NAMES
        from unittest.mock import patch
        panel.token = "test"
        with tempfile.TemporaryDirectory() as tmp:
            old = Path.cwd()
            os.chdir(tmp)
            try:
                NAMES.parent.mkdir(parents=True)
                lang = GAME / "addons/yapb/conf/lang"
                lang.mkdir(parents=True)
                for code in ("lt", "en"):
                    (lang / f"{code}_names.cfg").write_text("Bot Name")
                self.assertEqual(self.request("pbu_bot_names", "lt", token="bad")[0], 403)
                self.assertEqual(self.request("cmd","pbu_bot_names LT")[1]["settings"]["pbu_bot_names"],"lt")
                self.assertEqual(NAMES.read_text(), "lt\n")
                self.assertEqual(self.request("pbu_bot_names","lt;quit")[0],400)
                with patch("panel.running",return_value=True), patch("panel.command") as cmd:
                    self.assertEqual(self.request("pbu_bot_names", "en")[0],200)
                    cmd.assert_called_once_with("pbu_bot_names en")
                self.assertEqual(NAMES.read_text(),"en\n")
            finally:
                os.chdir(old)
