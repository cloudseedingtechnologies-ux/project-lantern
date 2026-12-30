"""Per-call replay. Optionally verify an uncompressed CSV against the delivered table."""
import csv,io,hashlib

def table(data,pairs,compute):
    names=('Ladder','Plain54','Guard','Shared','Single','Double')
    b=io.StringIO(newline='')
    w=csv.writer(b,lineterminator='\n')
    fields=('path','order','products','divmods')
    w.writerow(['panel','index','family','input_sha256','a','k','terminal','nearest','verdict','rule','words_sha256',
                *[m+'_'+k for m in names for k in fields],'guard_threshold_reduction_bits','guard_proof_sha256'])
    def digest(v):
        import json
        return hashlib.sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()
    for label,dataset in [('saved',data),('paired',pairs)]:
        for d in dataset:
            r=[label,d['index'],d['label'],d['case'],d['a'],d['k'],d['m'],int(d['near']),
               d['status'],d['rule'],digest(d['words'])]
            for m in names:
                rec,path,prod,divs,j=compute(m,d)
                r.extend((path,rec[-1][0]if rec else 0,prod,divs))
                if m=='Guard':
                    proof=rec
                    cut=0
                    if any(g[0]==54<d['m'] for g in rec):
                        h=6*d['a'];k=h.bit_length()
                        cut=((1<<k)-h)*64//(1<<k)
            w.writerow([*r,cut,digest(proof)])
    return b.getvalue().encode('ascii')
