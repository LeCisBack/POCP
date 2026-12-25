import sqlite3
import tempfile
import unittest
from pathlib import Path
from mainnet.registry import H,GENESIS,load,sync,rpc

ORIGIN="0014e33eeaee9f836013b78bc5f35f8917cb519bbd05"
OTHER="0014"+"00"*20
CREATE="6a06504f43502a01"
BURN="6a06504f43502101"

def tx(n,prev,script,*outputs):
    return dict(txid=f"{n:064x}",vin=[dict(txid=f"{prev:064x}",vout=0,
        prevout=dict(scriptPubKey=dict(hex=script)))],
        vout=[dict(scriptPubKey=dict(hex=o)) for o in outputs])

class Chain:
    high=H-1
    fork=H+100
    network="main"
    stale=False
    prune=0
    def __init__(self):
        self.txs={H:[tx(1,0,ORIGIN,OTHER,CREATE)]}
    def block(self,h):
        if h==0:return GENESIS
        return f"{h+(10000000 if h>=self.fork else 0):064x}"
    def __call__(self,method,*args):
        import time
        if method=="getblockchaininfo":
            return dict(chain=self.network,blocks=self.high,headers=self.high,initialblockdownload=self.stale,
                bestblockhash=self.block(self.high),time=time.time(),verificationprogress=1,pruneheight=self.prune)
        if method=="getnetworkinfo":return dict(networkactive=True,connections=2)
        if method=="getchainstates":return dict(chainstates=[dict(validated=True,bestblockhash=self.block(self.high))])
        if method=="getblockhash":return self.block(args[0])
        if method!="getblock":raise AssertionError(method)
        h=int(args[0],16)%10000000
        assert h>=H and args[1]==3
        rows=[dict(txid='ff'*32,vin=[dict(coinbase='00')],vout=[])]+self.txs.get(h,[])
        return dict(height=h,hash=self.block(h),previousblockhash=self.block(h-1),confirmations=self.high-h+1,
                    nTx=len(rows),tx=rows)

class Checks(unittest.TestCase):
    def setUp(self):
        self.c=Chain()
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
    def run_chain(self,h):
        self.c.high=h
        return sync(self.db,self.c)
    def test_start_and_depth(self):
        self.assertIsNone(self.run_chain(H-1)['current'])
        self.assertEqual(self.run_chain(H)['current']['carriers'][0]['score_centi_bits'],4008)
        self.assertIsNone(self.run_chain(H+4)['confirmed'])
        self.assertEqual(self.run_chain(H+5)['confirmed']['height'],H)
    def test_pending_spend(self):
        self.c.txs[H+1]=[tx(2,1,OTHER,'6a',OTHER)]
        view=self.run_chain(H+5)
        self.assertFalse(view['confirmed']['carriers'][0]['still_current'])
        self.assertEqual(view['current']['carriers'][0]['vout'],1)
    def test_same_block_and_reorg(self):
        self.c.txs[H]+=[tx(2,1,OTHER,OTHER),tx(3,2,OTHER,BURN),tx(4,0,ORIGIN,OTHER,CREATE)]
        self.assertEqual(self.run_chain(H+5)['confirmed']['destroyed'],1)
        self.c.fork=H
        self.c.txs={}
        self.assertEqual(self.run_chain(H+5)['confirmed']['origins'],0)
        self.assertIsNone(self.run_chain(H-2)['current'])
        self.assertEqual(self.db.execute("select count(*) from blocks").fetchone()[0],0)
    def test_bad_network_or_lag(self):
        self.c.network='signet'
        with self.assertRaises(ValueError):self.run_chain(H)
        self.c.network='main'
        self.c.stale=True
        with self.assertRaises(ValueError):self.run_chain(H)
        with self.assertRaises(ValueError):rpc("sendrawtransaction")
    def test_missing_undo(self):
        self.c.prune=H
        with self.assertRaises(ValueError):self.run_chain(H+1)
    def test_atomic_failure(self):
        self.run_chain(H)
        self.c.txs[H+2]=[dict(txid='00'*32,vin=[{}],vout=[])]
        with self.assertRaises(KeyError):self.run_chain(H+3)
        self.assertEqual(self.db.execute("select max(height) from blocks").fetchone()[0],H)
    def test_reopen_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"state"
            self.c.high=H+5
            db=sqlite3.connect(path)
            result=sync(db,self.c)
            db.close()
            db=sqlite3.connect(path)
            self.addCleanup(db.close)
            self.assertEqual(sync(db,self.c)['confirmed'],result['confirmed'])
            db.execute("update blocks set digest='bad'")
            db.commit()
            with self.assertRaises(ValueError):sync(db,self.c)

    def test_reorg_during_read(self):
        def change(method,*args):
            value=self.c(method,*args)
            if method=='getblock':self.c.fork=H
            return value
        self.c.high=H
        with self.assertRaises(ValueError):sync(self.db,change)
        self.assertEqual(self.db.execute('select count(*) from blocks').fetchone()[0],0)
    def test_mainnet_wrong_genesis(self):
        def wrong(method,*args):
            if method=='getblockhash' and args==(0,):return '00'*32
            return self.c(method,*args)
        with self.assertRaises(ValueError):sync(self.db,wrong)
    def test_score_zero(self):
        self.c.txs[H]=[tx(1,0,OTHER,OTHER,CREATE)]
        self.assertEqual(self.run_chain(H+5)['confirmed']['origins'],0)
    def test_ordinary_multiple_data(self):
        self.c.txs[H+1]=[tx(2,1,OTHER,'6a','6a',OTHER,BURN)]
        self.assertEqual(self.run_chain(H+6)['confirmed']['carriers'][0]['vout'],2)
    def test_unsupported_version_is_ordinary(self):
        self.c.txs[H+1]=[tx(2,1,OTHER,OTHER,BURN[:-2]+'02')]
        self.assertEqual(self.run_chain(H+6)['confirmed']['carriers'][0]['txid'],f'{2:064x}')
    def test_burn_lost_carrier(self):
        self.c.txs[H+1]=[tx(2,1,OTHER,'6a')]
        self.run_chain(H+6)
        self.assertEqual(load(self.db,H+1).destroyed[ORIGIN][1],'excess')
    def test_replay_stable(self):
        self.c.txs[H+1]=[tx(2,1,OTHER,OTHER)]
        result=self.run_chain(H+8)
        self.c.fork=H
        self.run_chain(H+8)
        self.c.fork=H+100
        self.assertEqual(self.run_chain(H+8)['confirmed'],result['confirmed'])
    def test_creation_after_anchor_only(self):
        self.c.txs={H-1:[tx(1,0,ORIGIN,OTHER,CREATE)],H:[tx(2,1,OTHER,OTHER)]}
        self.assertEqual(self.run_chain(H+5)['confirmed']['origins'],0)
    def test_incomplete_block(self):
        def bad(method,*args):
            result=self.c(method,*args)
            if method=='getblock':result['nTx']+=1
            return result
        self.c.high=H
        with self.assertRaises(ValueError):sync(self.db,bad)
    def test_rollback_under_h_after_burn(self):
        self.c.txs[H+1]=[tx(2,1,OTHER,BURN)]
        self.assertEqual(self.run_chain(H+6)['confirmed']['destroyed'],1)
        self.run_chain(H-1)
        self.c.txs.pop(H+1)
        self.assertEqual(self.run_chain(H+6)['confirmed']['destroyed'],0)
