"""Start the local supervisor and open its private URL in the default browser."""
import http.client
import subprocess
import time
import webbrowser
import panel


def active():
    conn = http.client.HTTPConnection(panel.HOST, panel.PORT, timeout=1)
    try:
        conn.request("GET", "/status")
        return conn.getresponse().status == 200
    except OSError:
        return False
    finally:
        conn.close()


def launch():
    child = None
    if not active():
        child = subprocess.Popen(["./cs", "web"], stdout=subprocess.DEVNULL)
        for _ in range(60):
            if child.poll() is not None:
                raise SystemExit("Nepavyko paleisti CS Admin")
            if active():
                break
            time.sleep(.2)
        else:
            child.terminate()
            raise SystemExit("Panelė neatsako")
    url = f"http://{panel.ADDRESS}/#{panel.KEY.read_text().strip()}"
    if not webbrowser.open(url):
        print(url)
    if child:
        print("CS Admin veikia. Palik šį langą atidarytą. Ctrl+C sustabdys ir žaidimą.")
        try:
            child.wait()
        except KeyboardInterrupt:
            child.wait()


if __name__ == '__main__':
    launch()
