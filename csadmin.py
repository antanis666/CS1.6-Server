"""Private HTTPS front end. Only the local supervisor receives the panel key."""
import argparse
from collections import deque
from getpass import getpass
import hashlib
import http.client
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import threading
import time
from urllib.parse import parse_qs

HOME = Path('.csadmin')
ACCOUNT = HOME/'account.json'
COOKIE = '__Host-csadmin'
TTL = 8*3600
LOCAL = '127.0.0.1:8765'
PRIVATE = tuple(map(ipaddress.ip_network, ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')))
FILES = {'/':'index.html','/ui.js':'ui.js','/admin.js':'admin.js','/style.css':'style.css',
         '/live':'live.html','/live.js':'live.js','/live.css':'live.css'}
MIME = {'.html':'text/html','.js':'text/javascript','.css':'text/css'}


def networks(host, lan, vpn):
    ip = ipaddress.IPv4Address(host)
    nets = [ipaddress.IPv4Network(n) for n in (lan,vpn)]
    if ip not in nets[0] or not all(any(n.subnet_of(p) for p in PRIVATE) for n in nets):
        raise ValueError('Naudok privatų NAS adresą ir privačius LAN bei VPN potinklius')
    return nets


def digest(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**17,
                          r=8, p=1, maxmem=256*1024**2, dklen=32).hex()


def setup(host):
    HOME.mkdir(mode=0o700,exist_ok=True)
    name = input('CS Admin naudotojo vardas: ').strip()
    password = getpass('Naujas slaptažodis (15–256 simboliai): ')
    if not 1<=len(name)<=64 or not 15<=len(password)<=256 or password!=getpass('Pakartok slaptažodį: '):
        raise SystemExit('Patikrink vardą, slaptažodžio ilgį ir pakartojimą')
    cert, key = HOME/'cert.pem', HOME/'tls.key'
    if not cert.exists() and not key.exists():
        subprocess.run(['openssl','req','-x509','-newkey','rsa:3072','-nodes',
                        '-keyout',str(key),'-out',str(cert),'-days','365',
                        '-subj','/CN=CS Admin','-addext',f'subjectAltName=IP:{host}',
                        '-addext','basicConstraints=critical,CA:FALSE'],check=True)
    salt = secrets.token_hex(16)
    tmp = HOME/'account.tmp'
    tmp.write_text(json.dumps(dict(name=name,salt=salt,hash=digest(password,salt))))
    tmp.replace(ACCOUNT)
    print('Paskyra išsaugota. Patikrink HTTPS sertifikatą prieš prisijungdamas.')
    subprocess.run(['openssl','x509','-in',str(cert),'-noout','-fingerprint','-sha256','-checkip',host], check=True)


class Auth:
    def __init__(self):
        self.sessions = {}
        self.attempts = deque()
        self.lock = threading.Lock()
        self.busy = threading.BoundedSemaphore(1)

    def login(self, ip, name, password):
        now = time.monotonic()
        with self.lock:
            while self.attempts and self.attempts[0][0] <= now-60:
                self.attempts.popleft()
            if len(self.attempts)>=30 or sum(addr==ip for _,addr in self.attempts)>=5:
                return 429, ''
            if not self.busy.acquire(False):
                return 429, ''
            self.attempts.append((now,ip))
        try:
            account = ACCOUNT.read_bytes()
            user = json.loads(account)
            ok = secrets.compare_digest(digest(password,user['salt']),user['hash'])
            if not ok or name!=user['name']:
                return 401, ''
            sid = secrets.token_urlsafe(32)
            with self.lock:
                if len(self.sessions)>=64:
                    self.sessions.pop(next(iter(self.sessions)))
                self.sessions[sid] = (now+TTL,account)
            return 303, sid
        finally:
            self.busy.release()

    def valid(self, sid, logout=False):
        with self.lock:
            expires, account = self.sessions.get(sid,(0,None))
            if logout or time.monotonic()>=expires or ACCOUNT.read_bytes()!=account:
                self.sessions.pop(sid,None)
                return False
            return True


class Gateway(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def send(self, code, body=b'', mime='text/plain', location=None, cookie=None):
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        parent = "'self'" if self.path=='/live' else "'none'"
        self.send_header('Content-Security-Policy',f"default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors {parent}")
        if location:
            self.send_header('Location',location)
        if cookie is not None:
            self.send_header('Set-Cookie',f'{COOKIE}={cookie}; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age={TTL if cookie else 0}')
        self.end_headers()
        self.wfile.write(body)

    def login_page(self,code=200):
        body=Path('login.html').read_bytes()
        if code!=200:
            msg='Per daug bandymų. Palauk minutę.' if code==429 else 'Neteisingas vardas arba slaptažodis.'
            body=body.replace(b'<!--error-->',f'<p role="alert">{msg}</p>'.encode())
        self.send(code,body,'text/html')

    def allowed(self):
        return (self.headers.get_all('Host')==[self.server.authority] and
                any(ipaddress.ip_address(self.client_address[0]) in n for n in self.server.nets))

    def sid(self):
        try:
            item=SimpleCookie(self.headers.get('Cookie','')).get(COOKIE)
            return item.value if item else ''
        except CookieError:
            return ''

    def do_GET(self):
        if not self.allowed():
            return self.send(403)
        if self.path=='/login':
            return self.login_page()
        if self.path!='/style.css' and not self.server.auth.valid(self.sid()):
            return self.send(303,location='/login') if self.path=='/' else self.send(401)
        if self.path=='/status':
            return self.forward(None)
        if self.path not in FILES:
            return self.send(404)
        path=Path(FILES[self.path])
        data=path.read_bytes()
        if self.path=='/':
            data=data.replace(b'id="signOut" hidden',b'id="signOut"')
        self.send(200,data,MIME[path.suffix])

    def do_POST(self):
        if not self.allowed() or self.headers.get_all('Origin')!=['https://'+self.server.authority]:
            return self.send(403)
        if self.path=='/logout':
            self.server.auth.valid(self.sid(),logout=True)
            return self.send(204,cookie='')
        if self.path not in ('/login','/api','/upload'):
            return self.send(404)
        if self.path!='/login' and not self.server.auth.valid(self.sid()):
            return self.send(401,b'{"error":"Prisijunkite dar karta"}','application/json')
        try:
            length=int(self.headers.get('Content-Length','0'))
        except ValueError:
            return self.send(400)
        limit={'/login':4096,'/api':16384,'/upload':32*1024*1024}[self.path]
        if not 0<length<=limit or self.headers.get('Transfer-Encoding'):
            return self.send(400)
        body=self.rfile.read(length)
        if len(body)!=length:
            return self.send(400)
        if self.path=='/login':
            if self.headers.get_content_type()!='application/x-www-form-urlencoded':
                return self.send(415)
            try:
                fields=parse_qs(body.decode(),strict_parsing=True,max_num_fields=2)
                name,password=fields['username'][0],fields['password'][0]
            except (KeyError,ValueError):
                return self.login_page(401)
            code,sid=self.server.auth.login(self.client_address[0],name,password)
            if code!=303:
                return self.login_page(code)
            return self.send(303,location='/',cookie=sid)
        self.forward(body)

    def forward(self,body):
        conn=http.client.HTTPConnection(LOCAL,timeout=20)
        try:
            headers={'Origin':'http://'+LOCAL}
            if body is not None:
                headers['Authorization']='Bearer '+Path('.run/key').read_text().strip()
            if self.path=='/upload':
                headers['X-Map']=self.headers.get('X-Map','')
            conn.request('GET' if body is None else 'POST',self.path,body,headers)
            res=conn.getresponse()
            self.send(res.status,res.read(),'application/json')
        except (OSError,http.client.HTTPException):
            self.send(502,b'{"error":"Nepasiekiama vietine CS panele"}','application/json')
        finally:
            conn.close()


class Server(ThreadingHTTPServer):
    def verify_request(self,request,address):
        return any(ipaddress.ip_address(address[0]) in n for n in self.nets)

    def finish_request(self,request,client_address):
        request.settimeout(15)
        try:
            with self.tls.wrap_socket(request,server_side=True) as secure:
                super().finish_request(secure,client_address)
        except (ssl.SSLError,TimeoutError,ConnectionError):
            pass


if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['setup','serve'])
    parser.add_argument('--host',default='192.168.0.211')
    parser.add_argument('--lan',default='192.168.0.0/24')
    parser.add_argument('--vpn',default='10.5.5.0/24')
    parser.add_argument('--port',type=int,default=9443)
    args=parser.parse_args()
    nets=networks(args.host,args.lan,args.vpn)
    if args.action=='setup':
        setup(args.host)
    else:
        if not ACCOUNT.is_file():
            raise SystemExit('Pirmiausia paleisk ./cs admin setup')
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version=ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(HOME/'cert.pem',HOME/'tls.key')
        with Server((args.host,args.port),Gateway) as server:
            server.tls,server.nets,server.auth=context,nets,Auth()
            server.authority=f'{args.host}:{args.port}' if args.port!=443 else args.host
            print('https://'+server.authority,flush=True)
            server.serve_forever()
