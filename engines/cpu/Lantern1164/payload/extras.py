"""Secondary arithmetic controls. No wire qualification or rc1 credit."""
import sys,struct,subprocess,json,io,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from stream import parse,parse_row,sha,check
import stress,gate

def main(folder,exe=None):
    records=list(stress.samples())
    payload=struct.pack('<I',len(records))+b''.join(o[1] for o in records)
    if exe:
        b=subprocess.check_output([str(exe.resolve()),'--stored-tests'],input=payload)
        if (folder/'extras.zlib').exists():check(b==zlib.decompress((folder/'extras.zlib').read_bytes()),'extra capture')
        else:
            with (folder/'extras.zlib').open('xb') as file:file.write(zlib.compress(b,6))
    else:b=zlib.decompress((folder/'extras.zlib').read_bytes())
    f=io.BytesIO(b);ix=iter(range(len(records)))
    def evaluate(raw):
        i=next(ix)
        proof,pkey=parse(f,i,raw)
        for j in range(6):
            row=parse_row(f.readline(),j)
            check(gate.verify(raw,row,proof),'extra numerical verdict')
            yield row
    results=stress.run(evaluate)
    check(not f.read(),'trailing control records')
    results.update(input=sha(payload),capture=sha(b))
    file=folder/'extras.json'
    data=json.dumps(results,indent=2,sort_keys=True)+'\n'
    if file.exists():check(file.read_text()==data,'extra verdicts')
    else:
        check(exe is not None,'missing extra verdicts')
        with file.open('x') as out:out.write(data)
    print('Exploratory',results['calls'],'accepted',sum(results['accepted_by_mode'].values()),'excluded',results['format_excluded'],'feasible refusals',len(results['feasible_declines']))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
