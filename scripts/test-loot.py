"""Loot contracts against a disposable HTTP/PostgreSQL deployment only."""
import concurrent.futures
import importlib.util
import json
import os
from pathlib import Path
import secrets
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parents[1]

class LootContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.environ.get('COFFEE_ISOLATED_TEST')=='1'
        cls.base=os.environ.get('COFFEE_UI_URL','http://127.0.0.1:8786').rstrip('/')+'/api/'
        spec=importlib.util.spec_from_file_location('loot_fixture',ROOT/'scripts/test-native-pipe.py')
        fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
        cls.doc=fixture.document(False)
        cls.doc.pop('stages-seen.v1.pipe-qa-0')
        cls.cid=json.loads(cls.doc['characters.v1'])[0]['id']
        cls.name='lootqa'+secrets.token_hex(4);cls.password=secrets.token_hex(16)
        status,cls.account=cls.call('register',dict(name=cls.name,password=cls.password,doc=cls.doc))
        assert status==200,cls.account
        cls.token=cls.account['token']

    @classmethod
    def call(cls,action,body=None,token=None,method=None):
        headers={'Content-Type':'application/json'}
        if token:headers['x-session']=token
        req=Request(cls.base+action,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
        try:
            with urlopen(req,timeout=30) as r:return r.status,json.load(r)
        except HTTPError as e:
            with e:return e.code,json.load(e)

    def snapshot(self):
        status,value=self.call('save',token=self.token);self.assertEqual(status,200,value);return value

    def start(self,stage='prontera'):
        key='loot-'+secrets.token_hex(12)
        status,value=self.call('run',dict(stage=stage,char=self.cid,key=key,mult=1),self.token)
        self.assertEqual(status,200,value);return key

    def test_01_summon_gear_card_atomic_replay_and_relogin(self):
        before=self.snapshot();key=self.start()
        body=dict(op='loot',key=key,secs=1,kills={'poring':2,'dragon_fly':1,'chonchon':6},dr={'poring':[1,1],'dragon_fly':[1,0]})
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda _:self.call('op',body,self.token),range(2)))
        self.assertTrue(all(s==200 for s,r in results),results)
        first=next(r for s,r in results if not r.get('again'));again=next(r for s,r in results if r.get('again'))
        self.assertEqual(first['granted'],again['granted']);self.assertEqual(len(first['granted']['gear']),2)
        self.assertEqual(len(first['granted']['cards']),1)
        self.assertEqual(first['rev'],before['rev']+1)
        account=json.loads(first['doc']['account.v1']);ids={g['uid'] for g in first['granted']['gear']}
        self.assertTrue(ids<={g['uid'] for g in account['inventory']})
        card=str(first['granted']['cards'][0]);self.assertEqual(account['cards'][card],1)
        self.assertEqual(self.snapshot()['doc'],first['doc'])
        self.assertEqual(self.call('op',body|{'secs':2},self.token)[0],409)
        self.assertEqual(self.call('save',dict(doc=first['doc'],rev=first['rev'],wid='loot-save-'+secrets.token_hex(8)),self.token,'PUT')[0],200)
        self.assertEqual(self.call('logout',{},self.token)[0],200)
        self.assertEqual(self.call('save',token=self.token)[0],401)
        status,login=self.call('login',dict(name=self.name,password=self.password));self.assertEqual(status,200,login)
        type(self).token=login['token'];self.assertEqual(login['doc'],first['doc'])

    def test_02_other_original_summon_registries(self):
        for stage,mobs in [('byalan',{'kraken_leg':1}),('geffen',{'argiope_egg':1,'kobold_banner':1,'kobold_runner':1})]:
            with self.subTest(stage=stage):
                status,value=self.call('op',dict(op='loot',key=self.start(stage),secs=0,kills=mobs,dr={}),self.token)
                self.assertEqual(status,200,value)

    def test_03_rejections_do_not_grant_or_write(self):
        for kills,dr,seconds in [({'kraken_leg':1},{},0),({'unknown':1},{},0),({'chonchon':-1},{},0),({'poring':1},{'poring':[2,0]},0),({'poring':1},{},900)]:
            with self.subTest(kills=kills,seconds=seconds):
                key=self.start();before=self.snapshot()
                self.assertEqual(self.call('op',dict(op='loot',key=key,secs=seconds,kills=kills,dr=dr),self.token)[0],400)
                self.assertEqual(self.snapshot()['doc'],before['doc']);self.assertEqual(self.snapshot()['rev'],before['rev'])
        body=dict(op='loot',key=self.start(),secs=0,kills={},dr={})
        self.assertEqual(self.call('op',body)[0],401)
        status,other=self.call('register',dict(name='lootqa'+secrets.token_hex(4),password=secrets.token_hex(16),doc={}))
        self.assertEqual(status,200);self.assertEqual(self.call('op',body,other['token'])[0],403)

    def test_04_visible_drop_run_reuses_seed_and_settles_without_pickup(self):
        key='loot-'+secrets.token_hex(12)
        start=dict(stage='prontera',char=self.cid,key=key,mult=1,localVisibleDrops=1)
        status,first=self.call('run',start,self.token)
        self.assertEqual(status,200,first)
        self.assertGreater(first['seed'],0)
        status,reopened=self.call('run',start,self.token)
        self.assertEqual(status,200,reopened)
        self.assertEqual((reopened['run'],reopened['seed']),(first['run'],first['seed']))

        body=dict(op='loot',key=key,secs=0,kills={'poring':1},dr={'poring':[1,1]})
        status,receipt=self.call('op',body,self.token)
        self.assertEqual(status,200,receipt)
        self.assertEqual(len(receipt['granted']['gear']),1)
        self.assertEqual(receipt['granted']['cards'],[4001])
        status,again=self.call('op',body,self.token)
        self.assertEqual(status,200,again)
        self.assertTrue(again['again'])
        self.assertEqual(again['granted'],receipt['granted'])
        self.assertEqual(again['rev'],receipt['rev'])

    def test_05_new_runs_remove_equipment_caps_but_keep_roll_and_card_limits(self):
        key='loot-'+secrets.token_hex(12)
        start=dict(stage='prontera',char=self.cid,key=key,mult=1,localVisibleDrops=3)
        status,run=self.call('run',start,self.token)
        self.assertEqual(status,200,run)
        self.assertTrue(run['cap']['unlimitedGear'])
        self.assertTrue(run['cap']['raisedDrops'])
        before=self.snapshot()
        body=dict(op='loot',key=key,secs=2,kills={'poring':101,'dragon_fly':3})
        self.assertEqual(self.call('op',body|{'dr':{'poring':[102,0]}},self.token)[0],400)
        self.assertEqual(self.call('op',body|{'dr':{'poring':[0,5]}},self.token)[0],400)
        self.assertEqual(self.snapshot()['rev'],before['rev'])
        status,receipt=self.call('op',body|{'dr':{'poring':[101,0],'dragon_fly':[3,0]}},self.token)
        self.assertEqual(status,200,receipt)
        self.assertEqual(len(receipt['granted']['gear']),104)
        self.assertEqual(receipt['rev'],before['rev']+1)

    def test_06_gear_discovery_requires_one_value_per_drop(self):
        key='loot-'+secrets.token_hex(12)
        start=dict(stage='prontera',char=self.cid,key=key,mult=1,localVisibleDrops=4)
        status,run=self.call('run',start,self.token)
        self.assertEqual(status,200,run)
        self.assertTrue(run['cap']['discoveryGear'])
        before=self.snapshot()
        body=dict(op='loot',key=key,secs=0,kills={'poring':2})
        for invalid in ([2,0],[2,0,0,[3000]],[2,0,0,[0,-1]]):
            self.assertEqual(self.call('op',body|{'dr':{'poring':invalid}},self.token)[0],400)
        self.assertEqual(self.snapshot()['rev'],before['rev'])
        body['dr']={'poring':[2,0,0,[0,3000]]}
        status,receipt=self.call('op',body,self.token)
        self.assertEqual(status,200,receipt)
        self.assertEqual(len(receipt['granted']['gear']),2)
        status,again=self.call('op',body,self.token)
        self.assertEqual(status,200,again)
        self.assertTrue(again['again'])
        self.assertEqual(again['granted'],receipt['granted'])

if __name__=='__main__':unittest.main(verbosity=2)
