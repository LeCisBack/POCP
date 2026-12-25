"""Bitcoin Core is responsible for validation. No signing or broadcast RPCs."""
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import time
import zlib
from indexer.canonical import digest
from indexer.core_regtest import _decode_block,mainnet_rarity
from indexer.prototype import Asset,State,transition
from protocol.rarity_reference import RULE_SHA256,verify_table_scores

ROOT=Path(__file__).resolve().parents[1]
HOME=ROOT/".local/core-mainnet-982000"
CLI=ROOT/".local/core/30.2/bitcoin-30.2/bin/bitcoin-cli"
GENESIS="000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
H=981612
SCOPE="main"  # Local canonical comparison label, never a marker.
ALLOWED={"getblockchaininfo","getblockhash","getblock","getnetworkinfo","getchainstates"}

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def rpc(method,*args):
    require(method in ALLOWED and all(type(x) is int and x>=0 or
           isinstance(x,str) and re.fullmatch('[a-f0-9]{64}',x) for x in args),"RPC request denied")
    require(HOME.resolve()==HOME and HOME.stat().st_uid==os.getuid() and not HOME.stat().st_mode&0o077
            and (HOME/"pocp.conf").resolve()==HOME/"pocp.conf" and (HOME/"pocp.conf").read_bytes()==(ROOT/"mainnet/pocp.conf").read_bytes(),
            "Local configuration mismatch")
    p=subprocess.run([CLI,"-chain=main",f"-datadir={HOME}","-conf=pocp.conf",
        "-rpcconnect=127.0.0.1","-rpcport=39832","-rpcclienttimeout=120",method,*map(str,args)],
        capture_output=True,timeout=125)
    require(p.returncode==0,"Bitcoin Core unavailable for "+method)
    if method=="getblockhash":
        h=p.stdout.decode().strip()
        require(re.fullmatch("[0-9a-f]{64}",h),"Invalid hash")
        return h
    return json.loads(p.stdout)

def status(call):
    info=call("getblockchaininfo")
    require(info["chain"]=="main" and call("getblockhash",0)==GENESIS,"Wrong network")
    net=call("getnetworkinfo")
    h=info["blocks"]
    synced=(not info["initialblockdownload"] and h==info["headers"] and net["networkactive"]
            and net["connections"]>0 and -7200<=time.time()-info["time"]<86400
            and any(c["validated"] and c["bestblockhash"]==info["bestblockhash"]
                    for c in call("getchainstates")["chainstates"]))
    return dict(network="main",genesis=GENESIS,start=H,blocks=h,headers=info["headers"],
                block_hash=info["bestblockhash"],peers=net["connections"],synced=synced,
                progress=info["verificationprogress"],pruneheight=info.get("pruneheight",0),
                remaining=max(0,H-h) if synced else None,observed=int(time.time()))

def pack(state):
    data=[state.scores,[[tx,n,a.origin] for (tx,n),a in state.carriers.items()],state.destroyed]
    return zlib.compress(json.dumps(data,separators=(',',':')).encode())

def unpack(blob):
    scores,points,lost=json.loads(zlib.decompress(blob))
    return State(set(scores),{(t,n):Asset(o,scores[o]) for t,n,o in points},
                 {o:tuple(v) for o,v in lost.items()},scores)

def load(db,h):
    if h<H:return State()
    data=db.execute("SELECT body FROM blocks WHERE height<=? AND body IS NOT NULL ORDER BY height DESC LIMIT 1",(h,)).fetchone()
    state=unpack(data[0]) if data else State()
    block,expected=db.execute("SELECT hash,digest FROM blocks WHERE height=?",(h,)).fetchone()
    require(digest(state,GENESIS,SCOPE,h,block)==expected,"Inconsistent local state")
    return state

def snapshot(db,h,state,tip):
    if h<H:return None
    block,sha=db.execute("SELECT hash,digest FROM blocks WHERE height=?",(h,)).fetchone()
    return dict(height=h,block=block,digest=sha,origins=len(state.origins),destroyed=len(state.destroyed),
        carriers=[dict(origin=a.origin[4:],score_centi_bits=a.score,txid=t,vout=n,
                       still_current=tip.carriers.get((t,n))==a)
                  for (t,n),a in sorted(state.carriers.items())])

def sync(db,call):
    info=status(call)
    require(info["synced"],"Bitcoin synchronization incomplete")
    high=info["blocks"]
    db.execute("CREATE TABLE IF NOT EXISTS blocks(height INTEGER PRIMARY KEY,hash TEXT UNIQUE,digest TEXT,body BLOB)")
    db.execute("CREATE TABLE IF NOT EXISTS scope(id TEXT PRIMARY KEY)")
    with db:
        db.execute("BEGIN IMMEDIATE")
        key=f"{GENESIS}/{H}/{RULE_SHA256}/v1"
        db.execute("INSERT OR IGNORE INTO scope VALUES (?)",(key,))
        require(db.execute("SELECT id FROM scope").fetchall()==[(key,)],"Incompatible registry")
        last,count=db.execute("SELECT max(height),count(*) FROM blocks").fetchone()
        require(not count or last-H+1==count and db.execute("SELECT min(height) FROM blocks").fetchone()[0]==H,"Incomplete history")
        cursor=min(last or H-1,high)
        while cursor>=H:
            if db.execute("SELECT hash FROM blocks WHERE height=?",(cursor,)).fetchone()[0]==call("getblockhash",cursor):break
            cursor-=1
        db.execute("DELETE FROM blocks WHERE height>?",(cursor,))
        require(cursor+1>info["pruneheight"] or cursor==high,"Required history pruned. Reindex with full history.")
        current=load(db,cursor)
        parent=call("getblockhash",cursor)
        for h in range(cursor+1,high+1):
            block=call("getblockhash",h)
            raw=call("getblock",block,3)
            require(raw["height"]==h and raw["hash"]==block and raw["previousblockhash"]==parent
                    and raw["confirmations"]>0 and raw["nTx"]==len(raw["tx"]) and raw["tx"]
                    and "coinbase" in raw["tx"][0]["vin"][0],"Inconsistent block")
            before=current.copy()
            for tx in _decode_block(raw).transactions:
                transition(current,tx,mainnet_rarity)
            db.execute("INSERT INTO blocks VALUES(?,?,?,?)",(h,block,digest(current,GENESIS,SCOPE,h,block),
                       pack(current) if before!=current else None))
            parent=block
        require(parent==info["block_hash"]==call("getblockhash",high),"Chain branch changed")
        final=status(call)
        require(final["synced"] and final["block_hash"]==parent and final["blocks"]==high,"Chain tip changed")
        return dict(**final,current=snapshot(db,high,current,current),
                    confirmed=snapshot(db,high-5,load(db,high-5),current))

def main():
    import argparse
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--watch",action="store_true",help="Refresh every 30 seconds")
    group.add_argument("--index",action="store_true",help="Replay the chain once")
    args=parser.parse_args()
    os.umask(0o077)
    require(verify_table_scores()==8727,"Invalid rarity table")
    if args.index or args.watch:
        db=sqlite3.connect(HOME/"registry-v1.sqlite")
        try:
            while True:
                result=sync(db,rpc)
                if not args.watch:break
                print(json.dumps(result,separators=(",",":")),flush=True)
                time.sleep(30)
        finally:db.close()
    else:result=status(rpc)
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
