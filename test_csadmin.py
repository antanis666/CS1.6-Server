import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import urlencode

import csadmin as c


class GatewayTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        account=Path(tmp.name)/'account'
        salt='81'*16
        account.write_text(json.dumps(dict(name='tester',salt=salt,hash=c.digest('test secret 1234',salt))))
        self.account=account
        change=patch.object(c,'ACCOUNT',account)
        change.start()
        self.addCleanup(change.stop)
        self.server=Mock(authority='192.168.0.211:9443',auth=c.Auth(),
                         nets=c.networks('192.168.0.211','192.168.0.0/24','10.5.5.0/24'))

    def request(self,path,body=None,cookie='',ip='10.5.5.12',origin=None):
        host=self.server.authority
        method='GET' if body is None else 'POST'
        data=(body or '').encode()
        raw=(f'{method} {path} HTTP/1.0\r\nHost: {host}\r\nCookie: {cookie}\r\n'
             f'Origin: {origin or "https://"+host}\r\nContent-Type: application/x-www-form-urlencoded\r\n'
             f'Content-Length: {len(data)}\r\n\r\n')
        sock=Mock()
        sock.makefile.return_value=io.BytesIO(raw.encode()+data)
        c.Gateway(sock,(ip,4321),self.server)
        result=b''.join(call.args[0] for call in sock.sendall.call_args_list).decode()
        return int(result.split()[1]),result

    def login(self):
        status,raw=self.request('/login',urlencode(dict(username='tester',password='test secret 1234')))
        self.assertEqual(status,303)
        self.assertIn('Secure; HttpOnly; SameSite=Strict',raw)
        return raw.split('Set-Cookie: ')[1].split(';')[0]

    def test_network_and_login(self):
        self.assertEqual(self.request('/')[0],303)
        self.assertEqual(self.request('/login',ip='192.168.0.20')[0],200)
        self.assertEqual(self.request('/login',ip='10.5.6.1')[0],403)
        self.assertEqual(self.request('/login',ip='203.0.113.8')[0],403)
        self.assertIn('autocomplete="current-password"',self.request('/login')[1])
        self.assertEqual(self.request('/api','{}')[0],401)
        self.assertEqual(self.request('/login','username=tester&password=bad')[0],401)
        cookie=self.login()
        self.assertIn('id="signOut">',self.request('/',cookie=cookie)[1])
        self.assertEqual(self.request('/api','{}',cookie,origin='https://invalid.local')[0],403)
        with patch.object(c.http.client,'HTTPConnection') as conn, patch.object(Path,'read_text',return_value='local-key'):
            conn.return_value.getresponse.return_value.status=200
            conn.return_value.getresponse.return_value.read.return_value=b'{}'
            code,body=self.request('/api','{}',cookie)
            self.assertEqual(code,200)
            self.assertNotIn('local-key',body)
            self.assertEqual(conn.return_value.request.call_args.args[3]['Authorization'],'Bearer local-key')
        self.assertEqual(self.request('/logout','',cookie)[0],204)
        self.assertEqual(self.request('/',cookie=cookie)[0],303)

    def test_expiry_and_password_reset(self):
        cookie=self.login()
        with patch.object(c.time,'monotonic',return_value=c.time.monotonic()+c.TTL+1):
            self.assertEqual(self.request('/',cookie=cookie)[0],303)
        cookie=self.login()
        self.account.write_text('{}')
        self.assertEqual(self.request('/upload','abc',cookie)[0],401)

    def test_limit(self):
        with patch.object(c,'digest',return_value='wrong'):
            for _ in range(5):
                self.assertEqual(self.request('/login','username=tester&password=no')[0],401)
            self.assertEqual(self.request('/login','username=tester&password=no')[0],429)
