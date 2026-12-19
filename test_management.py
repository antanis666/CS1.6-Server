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

    def test_rules(self):
        old = self.op('read')['rules']
        self.assertEqual(old['gg']['nextmap'],1)
        self.assertEqual(old['gg']['levels'],m.DEFAULT_LEVELS)
        self.assertEqual(old['gg']['kills'],3)
        (m.CFG/'pbu_gg.ini').write_text('0 5 4\n')
        gg = dict(old['gg'],immunity=0,respawn=5,kills=4)
        self.assertEqual(self.op('read')['rules']['gg'],gg)
        gg.update(levels=['usp','awp','knife'],mp_roundtime=2.5,win_delay=7)
        self.assertEqual(self.op('rules','gg',gg)['rules']['gg'],gg)
        dm = dict(old['dm'],immunity=8,respawn=1,t_gun=3,mp_freeforall=1)
        self.assertEqual(self.op('rules','dm',dm)['rules'],dict(gg=gg,dm=dm))
        text=(m.CFG/'pbu_gg.ini').read_text()
        self.assertTrue(text.startswith('0 5 4\n'))
        self.assertTrue(text.endswith('level usp\nlevel awp\nlevel knife\n'))
        self.assertIn('nextmap 1\n',text)
        self.assertNotIn('mp_timelimit',text)
        self.send.assert_not_called()
        for code,invalid in [('dm',gg),('gg',dm),('gg',dict(gg,kills=0)),
                             ('gg',dict(gg,kills=True)),('gg',dict(gg,levels=[])),
                             ('gg',dict(gg,levels=['usp']*33)),('gg',dict(gg,levels=['quit'])),
                             ('gg',dict(gg,nextmap=2)),('gg',dict(gg,mp_roundtime=2.55)),
                             ('dm',dict(dm,sv_password=1)),('dm',dict(dm,t_gun=500)),('classic',dm),
                             ('dm',dict(dm,respawn=0)),('dm',dict(dm,immunity=31))]:
            with self.assertRaises(ValueError):
                self.op('rules',code,invalid)
        self.assertEqual(self.op('read')['rules'],dict(gg=gg,dm=dm))

    def test_random_spawn_only_dm(self):
        gg=m.profile_rules('gg')
        self.assertNotIn('mp_randomspawn',gg)
        self.assertFalse(any(k.startswith('dm_') for k in gg))
        with self.assertRaises(ValueError):
            m.profile_rules('gg',dict(gg,dm_random=1))
        (m.CFG/'pbu_gg.ini').write_text('2 2 3\nmp_randomspawn 1\n')
        self.assertNotIn('mp_randomspawn',m.profile_rules('gg'))
        self.assertEqual(m.profile_rules('dm')['dm_random'],1)
        (m.CFG/'pbu_dm.ini').write_text('2 2\nmp_randomspawn 0\n')
        self.assertEqual(m.profile_rules('dm')['dm_random'],0)
        folder=self.home/'seed'/m.CFG/'dm_spawns'
        for name in (self.home/'config/pbu_dm.txt').read_text().split():
            rows=(folder/(name+'.ini')).read_text().splitlines()
            self.assertGreaterEqual(len(rows),32)
            for row in rows:
                point=list(map(float,row.split()))
                self.assertEqual(len(point),3)
                self.assertTrue(all(abs(v)<8192 for v in point))

    def test_level_sound(self):
        (m.CFG/'pbu_gg.ini').write_text('2 2 3\n')
        rules=m.profile_rules('gg')
        self.assertEqual(rules['level_sound'],1)
        self.assertNotIn('level_sound',m.profile_rules('dm'))
        for sound in (0,1,2,3):
            m.profile_rules('gg',dict(rules,level_sound=sound))
            self.assertEqual(m.profile_rules('gg')['level_sound'],sound)
        with self.assertRaises(ValueError):
            m.profile_rules('gg',dict(rules,level_sound=4))

    def test_every_profile_setting(self):
        source=(self.home/'plugins/pbu_modes.sma').read_text()
        for code in ('dm','gg'):
            rules=m.profile_rules(code)
            for key,field in m.rule_schema(code).items():
                if key not in ('immunity','respawn','kills'):
                    self.assertIn('"'+key+'"',source)
                rules[key]=field['max']
            self.assertEqual(self.op('rules',code,rules)['rules'][code],rules)
            for key,field in m.rule_schema(code).items():
                rules[key]=field['min']
            self.assertEqual(self.op('rules',code,rules)['rules'][code],rules)
            self.assertEqual(self.op('rules',code,dict(rules,sv_gravity=None))['rules'][code]['sv_gravity'],None)
        for weapon in m.WEAPONS:
            self.assertIn('"weapon_'+weapon+'"',source)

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

    def test_profile_cycles(self):
        (m.GAME/'maps/gg_test.bsp').touch()
        self.op('cycle','gg',['gg_test','gg_minidust2'])
        self.assertNotIn('gg_test',panel.profile_maps())
        self.op('profile','gg')
        self.send.assert_called_with('changelevel gg_test')
        self.assertEqual(panel.profile_maps(),['gg_test','gg_minidust2'])
        self.assertEqual((m.CFG/'maps.ini').read_text(),'gg_test\ngg_minidust2\n')
        for command in ('changelevel de_dust2','amx_votemap gg_test de_dust2'):
            with self.assertRaises(ValueError): panel.action('cmd',command)
        for invalid in ([],['gg_test','gg_test'],['../bad'],['nonexistent']):
            with self.assertRaises(ValueError): self.op('cycle','gg',invalid)
        self.op('profile','dm')
        self.assertNotIn('gg_test',panel.profile_maps())
        self.assertNotIn('gg_test',(m.CFG/'maps.ini').read_text())
        self.assertEqual(self.op('read')['cycles']['gg'][0],'gg_test')

    def test_upload(self):
        # Minimal BSP header and entity lump for the upload validator.
        entities=b'worldspawn\0info_player_start\0info_player_deathmatch\0'
        data=struct.pack('<3i112x',30,124,len(entities))+entities
        m.upload('new_map.bsp',data)
        panel.sync_maps()
        self.assertNotIn('new_map',(m.CFG/'maps.ini').read_text().splitlines())
        self.op('cycle','classic',['de_dust2','new_map'])
        self.assertIn('new_map',(m.CFG/'maps.ini').read_text().splitlines())
        with self.assertRaises(FileExistsError): m.upload('new_map.bsp',data)
        with self.assertRaises(ValueError): m.upload('../x.bsp',data)
        with self.assertRaises(ValueError): m.upload('x.bsp',data[:140])
