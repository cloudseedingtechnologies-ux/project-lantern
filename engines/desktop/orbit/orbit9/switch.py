"""Single reader chosen at build time from the original wire and a bound on projected support."""
from pathlib import Path
from collections import namedtuple
import sys,importlib.util
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import reader
from reader import need,sha
HOME=HERE.parent/'orbit_split'/'deliver'
need(sha((HOME/'SHA256SUMS').read_bytes())=='7e5a413408761a114795d11ec549f9ff032fd2c3c76e82fee5bbd1203b2b7bbb','Split pin')
for s in (HOME/'SHA256SUMS').read_text().splitlines():
    h,k=s.split('  ',1)
    need(sha((HOME/k).read_bytes())==h,'Split member '+k)
spec=importlib.util.spec_from_file_location('prior_split',HOME/'baseline.py')
split=importlib.util.module_from_spec(spec)
spec.loader.exec_module(split)

Record=namedtuple("Record","route state raw screen")
def start(raw):
    s=reader.prepare(raw)
    if s.plan:return Record('Orbit',s,s.raw_sha,s.setup)
    # Release the site summary before initializing the original reader.
    info=(s.raw_sha,s.setup)
    del s
    return Record('Split',split.prepare_wire(raw),*info)
def ask(r,a,b,cap=reader.PRICE):
    need(type(r)is Record and type(a)is int and type(b)is int and 1<=abs(a)+abs(b)<=16,'record or request')
    need(type(cap)is int and 0<=cap<=reader.PRICE,'cap')
    if r.route=='Orbit':return reader.ask(r.state,a,b,'Orbit',cap)
    need(r.route=='Split','route')
    return split.ask(r.state,a,b,cap)
def plain(r,a,b):
    if r.route=='Orbit':return reader.plain(r.state,a,b,'Orbit')
    return split.ask_plain(r.state,a,b)
def describe(r):
    if r.route=='Orbit':
        z=r.state
        return dict(setup=r.screen,payload=reader.SIZE,packet=z.packet_sha,raw_reads=reader.RAW,public_reads=0,
                    route=r.route,logical_payload=z.used,init=7122)
    v=split.describe(r.state)
    return dict(setup=r.screen+v['setup'],payload=v['payload'],packet=v['packet'],raw_reads=reader.RAW+v['raw_reads'],
                public_reads=v['public_reads'],route=r.route,logical_payload=v['logical_payload'],init=0)
def receipt(r):
    return dict(format='Orbit-Switch-1',route=r.route,raw=r.raw,packet=sha(r.state.packet))
def receive(raw,packet,pin):
    need(type(packet)is bytes and type(pin)is dict,'envelope')
    r=start(raw)
    need(receipt(r)==pin and packet==r.state.packet,'hybrid binding')
    return r
