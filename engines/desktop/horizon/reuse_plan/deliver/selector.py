"""Whole-stream selector. The optional prefix probe can only reject the projected reader."""
BUDGET=65536
RAW=20480
FEE=57972
HIST=1040
PROBE=384
GUARD=4
PROBE_FEE=PROBE*31+1024
BANK=7122

def valid(H,B):
    if type(H)is not int or not 1<=H<=544:raise ValueError('expected integer horizon of 1 to 544')
    if type(B)is not int or not 0<=B<=2**20:raise ValueError('budget')

def admit(J,M,P,H,B=BUDGET):
    valid(H,B)
    if not (type(J)is int and 1<=J<=2048 and type(M)is int and 1<=M<=min(J,257)
            and type(P)is int and 1<=P<=J):raise ValueError('support')
    return J<=558 and 11*J+49*P+1706<=24576 and H*J<=B+544*M

def prefix(data):
    # Counts use seven-byte fields with 128 bias intact. Single-limb score reads.
    if type(data)is not bytes or len(data)!=PROBE*7:raise ValueError('prefix length')
    xmask=bytearray(257);ymask=bytearray(257);slots=[0]*259
    nx=ny=j=0
    for i in range(0,PROBE*7,7):
        z=int.from_bytes(data[i:i+7],'little')
        x=z&511;y=(z>>9)&511
        if x>256 or y>256:raise ValueError('invalid key')
        at=x*257+y
        p=at>>8;bit=1<<(at&255)
        if (slots[p]&bit)==0:
            slots[p]+=bit;j+=1
            if not xmask[x]:nx+=1;xmask[x]=1
            if not ymask[y]:ny+=1;ymask[y]=1
    return j,min(nx,ny)

def early(j,m,H,B=BUDGET):
    valid(H,B)
    if type(j)is not int or type(m)is not int or not(1<=j<=PROBE and 1<=m<=min(257,j)):raise ValueError('prefix support')
    return H*(j-m)>B+(544-H)*257

def counted(rows):
    # Same two stable counting passes and cluster sums as Orbit.combine.
    widths=[]
    for col in (1,0):
        bins=[[]for _ in range(257)]
        for r in rows:bins[r[col]+128].append(r)
        widths.append(sum(bool(b) for b in bins))
        rows=[r for b in bins for r in b]
    groups=[]
    for x,y,*v in rows:
        if groups and (x,y)==groups[-1][:2]:
            c=groups[-1][2]
            c[0]+=1
            for i,z in enumerate(v,1):c[i]+=z
        else:groups.append((x,y,[1,*v]))
    return min(widths),groups

def prepare(raw,H,Orbit,Split,optional=False,B=BUDGET):
    """Example for trusted modules, without switching the module-level clock or inspecting query contents.
    Returns route, trusted state, preparation bill and read bytes, all before pricing each request.
    Supply independent query binding and a budgeted signed correction for any Split delivery.
    """
    valid(H,B)
    if type(raw)is not bytes or len(raw)!=RAW or type(optional)is not bool:raise ValueError('stream')
    debit=GUARD if optional else 0
    reads=0
    stop=False
    if optional and H>=512:
        stop=early(*prefix(raw[:PROBE*7]),H,B)
        debit+=PROBE_FEE
        reads+=6*512
    if not stop:
        rows=Orbit.unpack(raw)
        # Logical implementation counts both occupancy histograms during the paid radix passes.
        m,sites=counted(rows)
        j=len(sites);p,ok=Orbit.eligibility(sites)
        # Structural analogue of the frozen seal constructor. Work is performed once.
        pk,n=Orbit.encode(sites) if j<=558 else (b'',0)
        s=Orbit._Seal(pk,Orbit.sha(raw),Orbit.sha(pk),j,n,Orbit.estimate(j),ok,p,j<=558)
        debit+=s.setup+HIST
        reads+=RAW
        if ok and H*j<=B+544*m:
            if not s.plan:raise ValueError('invalid reserve')
            return 'Orbit',s,debit+BANK,reads
        del s,sites,rows,pk
    session=Split.prepare_wire(raw)
    d=Split.describe(session)
    return 'Split',session,debit+d['setup'],reads+d['raw_reads']+d['public_reads']
