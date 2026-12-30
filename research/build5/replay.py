"""Astra's private offline replay. Requires Python 3.12/3.13, plus Node 24 for --desktop."""
import argparse,hashlib,json,os,sys,subprocess,tempfile,zipfile
from pathlib import Path
D=Path(__file__).resolve().parent
I=D/'inputs'
H=lambda b:hashlib.sha256(b).hexdigest()
def check(v,msg):
    if not v:raise ValueError(msg)
def manifest(folder,expected):
    lines=(folder/'SHA256SUMS').read_text().splitlines()
    check(len(lines)==expected,str(folder))
    for line in lines:
        digest,p=line.split('  ',1)
        check(H((folder/p).read_bytes())==digest,p)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--desktop',action='store_true',help='Also run the original reviewed Desktop Python / Node readback')
    full=parser.parse_args().desktop
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix='astra-rc2-') as work:
        T=Path(work);out=T/'out';out.mkdir();inp=T/'inputs';inp.mkdir()
        zipname=I/'Lantern-rc2-resume.1.zip'
        receipt=I/'Lantern-rc2-resume.1-verification.json'
        check(H(receipt.read_bytes())=='4c0c5ee72350028fa16d3ec76ea7df6872811406e745d0439a03da3f23452a36','observed receipt hash')
        meta=json.loads(receipt.read_bytes())
        check(H(zipname.read_bytes())==meta['sha256']=='1ce6408ca17d787ced2d14df8c85470f4105c0e30d0034298294f500b9090616','Desktop zip')
        side=Path(str(zipname)+'.sha256').read_bytes()
        check(H(side)==meta['sidecar_sha256'] and side.decode().split()==[meta['sha256'],zipname.name],'sidecar')
        with zipfile.ZipFile(zipname) as z:
            check(len(z.namelist())==len(set(z.namelist()))==163,'outer members')
            z.extractall(T)
        R=T/'Lantern-rc2-resume.1'
        manifest(R,162)
        check(meta['in_package_verification_sha256']==H((R/'VERIFICATION.json').read_bytes()),'detached receipt binding')
        for name,rule in meta['internal_manifests'].items():
            check(H((R/name/'SHA256SUMS').read_bytes())==rule['sha256'],'pin '+name)
            manifest(R/name,rule['records'])
        p=next((R/'preserved-reconstruction').glob('*.zip'))
        check(H(p.read_bytes())=='d9c810b2a6c77dc72b07253abcdba6cbeb74d2b7903c4afda1e9787dacc65095','reconstructed zip')
        with zipfile.ZipFile(p) as z:
            check(len(z.namelist())==39,'inner count')
            z.extractall(T/'pre')
        pre=T/'pre'/p.stem
        manifest(pre,38);manifest(pre/'checkpoints/rc2-preflight-000001',6)
        check(H((pre/'receiver.cjs').read_bytes())=='237425693992cf62c2f406dcdbd5ed9274adc679cab1b99ec31da0e85c2e1b47','receiver')
        check(H((pre/'RECEIPT.json').read_bytes())=='87d233cfaabab7f31ad1d92b5f138a29bce9dfa01a6c93021973680e88423ee8','receipt')
        for key,mask in [('builders.zip','LanternInputs-*.zip'),('rc1.zip','*-rc1.zip')]:
            (inp/key).write_bytes(next((R/'inputs').glob(mask)).read_bytes())
        probe=I/'credit_probe.py'
        with zipfile.ZipFile(next((R/'inputs').glob('LanternReview*.zip'))) as z:
            check(probe.read_bytes()==z.read('payload/credit_note/credit_probe.py') and H(probe.read_bytes())=='39312b6a0b4f925d84a3a6cf31624a0c68b9d7238841f81fd7829ab048fc38c7','orientation probe')
        def run(program,*args,save=None):
            print('Checking',program.name,flush=True)
            data=subprocess.check_output([sys.executable,'-IBS',str(program),*map(str,args)],cwd=T)
            if save:(out/save).write_bytes(data)
        run(D/'routes_headers.py',R,save='routes_headers.json')
        run(D/'normalization.py',R,save='normalization.json')
        run(D/'control.py','--inputs',inp,'--out',out/'certificates')
        run(D/'tail_guard.py',inp/'builders.zip',out/'certificates/controls.csv',save='tail_guard.json')
        run(D/'reconcile.py',R,out,save='joins.json')
        run(probe,save='probe.json')
        def names(root):return {p.relative_to(root) for p in root.rglob('*') if p.is_file()}
        check(names(out)==names(D/'results'),'output set')
        for p in names(out):
            check((out/p).read_bytes()==(D/'results'/p).read_bytes(),str(p))
        print('PASS',len(names(out)),'independent outputs. All pins and manifests matched.',flush=True)
        if full:
            run(R/'verify_offline.py',T/'desktop')
            a=json.loads((T/'desktop/REPLAY-RECEIPT.json').read_bytes())
            b=json.loads((D/'REPLAY-RECEIPT.json').read_bytes())
            for k,v in b.items():
                if k not in ['python','node']:check(a[k]==v,'Desktop '+k)
            print('PASS Desktop comparison and replay')
if __name__=='__main__':main()
