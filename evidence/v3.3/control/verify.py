"""Check body selection, boundaries, identities and contents in all EE3.3 packets."""
from fields import WIDTHS,check,digest,decode,fields,fee
from struct import unpack_from
from collections import Counter
from math import ceil

G=64
P=G*8
N=P*32
TOP=72+36*G
LEAF=8*34
def costs(group):
    """Compute all lengths from raw fields. Include mode and length bytes."""
    check(len(group)==32,'page length')
    correction=[0]
    for r in group:correction.append(correction[-1]+fee(r))
    records={}
    for n in WIDTHS:
        h=ceil(13*n/8)
        bodies=[min(6*n,h+correction[k+n]-correction[k]) for k in range(0,32,n)]
        records[n]=(len(bodies)+sum(bodies),bodies)
    return records
def opt(s):
    return min(WIDTHS,key=lambda n:(s[n][0],-n))
def tagged(view,fmt,off,size):
    check(0<=off<=off+size<=len(view),'truncated')
    return unpack_from(fmt,view,off)
def readpage(b,group,prices,policy,counts):
    check(len(b)>0,'page')
    n=b[0]
    check(n in WIDTHS,'width')
    size,lens=prices[n]
    table=32//n
    sizes=list(b[1:table])
    sizes.append(len(b)-table-sum(sizes))
    check(len(b)==size and sizes==lens,'length law')
    decoded=[]
    start=table
    for length in sizes:
        chunk=b[start:start+length];start+=length
        rec=decode(chunk,n)
        counts['dense' if length==n*6 else 'sparse']+=1
        decoded.extend(rec)
    check(start==len(b),'interior')
    check(decoded==group,'fields differ')
    check(n==(policy or opt(prices)),'wrong width selection')
    counts['w'+str(n)]+=1
    counts['pages']+=1
    counts['records']+=len(decoded)
    counts['fields']+=len(decoded)*8
    counts['descriptor']+=table
    counts['payload']+=len(b)-table

def checkpacket(wire,pin,source_id,seed,policy,groups,prices):
    check(policy in (0,)+WIDTHS,'policy')
    header=tagged(wire,'>4sBBH32s32s',0,72)
    check(header==(b'EE33',1,policy,G,source_id,seed),'header context')
    check(len(wire)>=TOP and digest(wire[:TOP])==pin,'top pin')
    c=Counter()
    left=TOP
    for h in range(G):
        end,leaf_pin=tagged(wire,'>I32s',72+36*h,36)
        right=end+TOP
        check(left+LEAF<right<=len(wire),'leaf extent')
        leaf=wire[left:left+LEAF]
        check(digest(leaf)==leaf_pin,'leaf pin')
        zero=left+LEAF
        start=zero
        for k in range(8):
            stop,body_pin=tagged(leaf,'>H32s',34*k,34)
            end=zero+stop
            check(start<end<=right,'body extent')
            data=wire[start:end]
            check(digest(data)==body_pin,'body pin')
            j=h*8+k
            readpage(data,groups[j],prices[j],policy,c)
            start=end
        check(start==right,'trailing leaf')
        left=right
    check(left==len(wire),'trailing wire')
    c['directory']=TOP+LEAF*G
    c['wire']=len(wire)
    check(c['wire']==c['directory']+c['descriptor']+c['payload'],'partition')
    check(c['pages']==P and c['records']==N,'inventory')
    return dict(c)

def records(raw):
    check(len(raw)==6*N,'source bytes')
    plain=fields(raw)
    groups=[plain[a:a+32]for a in range(0,N,32)]
    return groups,list(map(costs,groups))
