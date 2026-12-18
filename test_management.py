import os
import shutil
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import management as m
import panel


class ManagementTest(unittest.TestCase):
    def setUp(self):
        self.home=Path.cwd()
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir,self.home)
        os.chdir(temp.name)
        for folder in (m.CFG,m.ROSTER.parent,m.AMX/'plugins',m.CHAT.parent,m.GAME/'maps'):
            folder.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(self.home/'server.cfg', m.GAME/'server.cfg')
        m.PLUGINS.write_text('pbu_rtv.amxx\n')
        (m.AMX/'plugins/pbu_rtv.amxx').touch()
        (m.YAP/'conf/yapb.cfg').write_text(''.join(
            f'{key} "{options[0]}"\n' for key, options in m.BOT_KEYS.items()))
        shutil.copyfile(self.home/'config/en_chat.cfg', m.CHAT)
        shutil.copytree(self.home/'config','config')
        for name in set(m.PROFILES.values()):
            (m.GAME/f'maps/{name}.bsp').touch()
        self.send=Mock()
        self.key='a'*64
        m.ROSTER.write_text(f'P 11 2 0 IP {self.key} Žmogus A\nC Hello\n')

    def op(self,kind,key='',value='',active=True,**args):
        return m.handle(dict(type=kind,key=key,value=value,**args),active,self.send,panel.maps())

    def test_players(self):
        result=self.op('read')
        self.assertNotIn(self.key,str(result))
        self.assertEqual(result['chat'],['Hello'])
        for action in ('mute','unmute','kick','slay'):
            self.op('player','11',action,name='Žmogus A')
            self.send.assert_called_with('pbu_action '+action+' 11')
        with self.assertRaises(ValueError):
            self.op('player','11','kick',name='someone else')
        bans=self.op('player','11','ban',name='Žmogus A',minutes=15)['bans']
        self.assertEqual(bans[0]['name'],'Žmogus A')
        self.assertEqual(self.op('unban',self.key)['bans'],[])
        self.op('chat',value='Labas!')
        self.send.assert_called_with('say "[Admin] Labas!"')
        with self.assertRaises(ValueError):
            self.op('chat',value='";quit')

    def test_modes(self):
        for mode,mapname in list(m.PROFILES.items())[:-1]:
            self.assertEqual(self.op('profile',mode)['profile'],mode)
            self.send.assert_called_with('changelevel '+mapname)
        with self.assertRaises(ValueError):
            self.op('profile','private','12345678')
        secret='testing-123'
        self.assertNotIn(secret,str(self.op('profile','private',secret,False)))
        self.assertIn(secret,(m.GAME/'server.cfg').read_text())
        self.op('profile','classic',active=False)
        self.assertNotIn(secret,(m.GAME/'server.cfg').read_text())

    def test_controls(self):
        self.assertFalse(self.op('toggle','pbu_rtv')['plugins']['pbu_rtv'])
        self.assertTrue(self.op('toggle','pbu_rtv')['plugins']['pbu_rtv'])
        with self.assertRaises(ValueError):
            self.op('toggle','admin')
        for key,options in m.BOT_KEYS.items():
            for value in options:
                self.assertEqual(self.op('bot',key,value)['bots'][key],value)
                self.send.assert_called_with(key+' '+value)
        for lang in ('en','lt'):
            self.assertEqual(self.op('language',lang,active=False)['language'],lang)

    def test_upload(self):
        # Minimal BSP header and entity lump for the upload validator.
        entities=b'worldspawn\0info_player_start\0info_player_deathmatch\0'
        data=struct.pack('<3i112x',30,124,len(entities))+entities
        m.upload('new_map.bsp',data)
        panel.sync_maps()
        self.assertIn('new_map',(m.CFG/'maps.ini').read_text().splitlines())
        with self.assertRaises(FileExistsError): m.upload('new_map.bsp',data)
        with self.assertRaises(ValueError): m.upload('../x.bsp',data)
        with self.assertRaises(ValueError): m.upload('x.bsp',data[:140])
