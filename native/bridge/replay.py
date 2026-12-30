"""Standalone replay of selected evidence and three original, idealized negative controls."""
from pathlib import Path
from hashlib import sha256
import runpy,json
R=Path(__file__).resolve().parent
api=runpy.run_path(str(R/'probe.py'))
need=api['need']
class Extract:
    def __init__(self,subject):
        name='Lantern-Desktop-'+subject+'-v1.0.0'
        self.base=R/'extracts'/name
        m=(self.base/'SHA256SUMS').read_bytes()
        ref=json.loads((R/'receipts'/(name+'-verification.json')).read_bytes())['archive']
        need(sha256(m).hexdigest()==ref['manifest_sha256'],subject)
        self.pins={name+'/'+v:k for k,v in (line.split(None,1)for line in m.decode().splitlines())}
    def read(self,filename):
        data=(self.base.parent/filename).read_bytes()
        need(sha256(data).hexdigest()==self.pins[filename],filename)
        return data

def controls():
    # Starlight. Use integer numerators for (|0> +/- |1>)/sqrt(2).
    states=[[1,1],[1,-1]]
    z=[[x*x,y*y]for x,y in states]
    hz=[[(x+y)**2,(x-y)**2]for x,y in states]
    need(z[0]==z[1] and hz==[[4,0],[0,4]],'basis')
    # Coherent real phasors are a special case of I/Q.
    powers=[[x*x,y*y]for x,y in states]
    p_sum=[(x+y)**2 for x,y in states]
    need(powers[0]==powers[1] and p_sum==[4,0],'coherent power')
    # Two words of length 35 and weight six. Zero-based support sets.
    base=set(range(6))
    b=[{0,1,2,6,7,8},{0,1,2,3,6,7}]
    dist=[len(base^t)for t in b]
    need(all(len(t)==len(base)==6 and max(t)<35 for t in b) and dist==[6,4],'distance')
    return dict(starlight={'Z_over_2':z,'after_H_over_4':hz},rf={'channels':powers,'sum_power':p_sum},neptune={'distance':dist,'at_least_six':[d>=6 for d in dist]})
results={'Factor':api['factor'](Extract('Factor')),'Centered':api['centered'](Extract('Centered')),'QForge':api['atlas']()}
need((json.dumps(results,sort_keys=True,indent=2)+'\n').encode()==(R/'results.json').read_bytes(),'output differs')
print('PASS selected archived calculations, exact JSON match')
print(json.dumps(controls(),sort_keys=True,indent=2))
