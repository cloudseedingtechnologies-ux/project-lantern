"""Synthetic research receiver. Prove a private JSON input or replay its complete proof.
Usage:
  python3 -IB lantern.py propose INPUT.json NEW_PROOF.json
  python3 -IBS lantern.py check INPUT.json PROOF.json
  python3 -IBS lantern.py demo
A successful replay can include honest HOLDs. A rejected transcript has nonzero exit.
"""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'weighted'),str(ROOT/'confirm'),str(ROOT/'study')]
from mass import Projection,partition,binding,block
from route import *
from receiver import trial
VERSION='lantern-pair-sums-1'
def seal(rs,poly):
    def choose(vs,st):
        if len(set(st.m))>1:
            pairs=partition(vs)
            if pairs and any(st.m[i]!=st.m[j] for i,j in pairs):
                return Projection(vs,st,4)
        return Half(vs,st,ordinary=3,paired=4,directional=True)
    st=Bank(rs,poly,'canonical','base',side=choose,upper=spectral_cap)
    if isinstance(st.side,Projection):
        st.arm='weighted4'
        return st,binding(st)
    reduce_geo(st)
    st.arm='precision'
    st.target=100
    _,meta=mark(st)
    return st,meta
def ask(st,meta,qs,evidence=None):
    ref=iter(evidence) if evidence is not None else None
    if meta['arm']=='weighted4':
        ans,trace,_=block(st,qs,meta,ref)
    else:
        single=meta['arm']=='angular'
        need(type(st.side) is Half and (single or meta['arm']=='precision200'),'unknown policy')
        engine=None
        if ref is None:
            if single:
                from angle_search import Pilot
                engine=Pilot(st)
            else:engine=Proposer(st)
        ans,trace=(one if single else trial)(st,qs,meta['seal'],engine,ref)
    if ref is not None:
        need(next(ref,None) is None and canonical(trace)==canonical(evidence),'unused or altered witness')
    need(len(ans)==len(qs),'query count')
    return ans,trace

def unique(tokens):
    d=dict(tokens)
    need(len(d)==len(tokens),'duplicate JSON key')
    return d
def parse(path):
    return json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique,
                      parse_constant=lambda token:need(False,'invalid constant'))
def ints(x,n):
    need(type(x) is list and len(x)==n and all(type(t) is int for t in x),'integer coordinate count')
    return tuple(x)
def inputs(doc):
    need(type(doc) is dict and set(doc)=={'rows','queries'},'top-level layout')
    need(type(doc['rows']) is list and 0<len(doc['rows'])<=512,'row count')
    need(type(doc['queries']) is list and doc['queries'],'need queries')
    rs=[];qs=[]
    for r in doc['rows']:
        need(type(r) is dict and set(r)=={'a','b','v','mass'},'row keys')
        rs.append((ints(r['a'],3),ints(r['b'],61),ints(r['v'],64),r['mass']))
    for i,t in enumerate(doc['queries']):
        need(type(t) is dict and set(t)=={'u','d','T','gain'},'query keys')
        u=ints(t['u'],3);d=ints(t['d'],61)
        T=t['T'];g=t['gain']
        need(type(T) is type(g) is int and T in (1,2) and g in (0,1,2,4,8,16),'question dimensions')
        need(sum(map(abs,u))<=4*T and max(map(abs,d))<=4,'question bounds')
        qs.append((('private','synthetic',len(rs),i,T,g),u,d))
    return rs,qs

def prove(doc,supplied=None):
    rs,qs=inputs(doc)
    poly=coeffs(ROOT/'sources')
    st,meta=seal(rs,poly)
    header=dict(schema=VERSION,synthetic=True,contract=[10,200],input_sha256=phash(doc),state=meta)
    if supplied is not None:
        need(type(supplied) is dict and set(supplied)==set(header)|{'outputs','evidence'},'transcript fields')
        need(canonical(header)==canonical({k:supplied[k] for k in header}),'input / state mismatch')
        need(type(supplied['evidence']) is list,'integer proof required')
    out,records=ask(st,meta,qs,None if supplied is None else supplied['evidence'])
    full=dict(header,outputs=out,evidence=records)
    if supplied is not None:need(canonical(full)==canonical(supplied),'altered decision or proof')
    return full
def abstract(obj):
    a=obj['outputs']
    return dict(status='verified' if all(x['hex'] is not None for x in a) else 'contains HOLD',
        arm=obj['state']['arm'],records=len(a),retained=sum(t['method']=='old' for t in a),
        corrected=sum(t['method'] not in ('old','HOLD') for t in a),
        refused=sum(t['method']=='HOLD' for t in a),sha256_normalized_transcript=phash(obj))
def run():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['demo','propose','check'])
    p.add_argument('files',type=Path,nargs='*')
    a=p.parse_args()
    if a.mode=='demo':
        need(not a.files,'demo takes no paths')
        first,second=ROOT/'integration/input.json',ROOT/'integration/proof.json'
    else:
        need(len(a.files)==2,'supply an input and proof path')
        first,second=a.files
    doc=parse(first)
    if a.mode=='propose':
        need(not second.exists() and not second.is_symlink(),'use a fresh proof file')
        proposal=prove(doc)
        # Never emit a transcript that fails its pure integer replay.
        prove(doc,json.loads(canonical(proposal)))
        dump(second,proposal)
    obj=prove(doc,parse(second))
    print(json.dumps(abstract(obj),sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    run()
