"""Reproduce the fixed route for each prefix without consulting a reference verdict."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sketch as s,contrast as ct,certify as cf
def run(v22,adaptive,dest):
    s.load(v22);s.Bank=ct.bank_class()
    inf=adaptive.open();out=dest.open('x')
    for bank,block in s.blocks():
        ctx,_,_=cf.context(bank,block)
        _,_,dm,tm=ct.split(bank,ctx)
        for key,(z,*_) in block:
            ident,vec,n,p=json.loads(next(inf))
            s.need(ident==list(key) and vec==''.join(map(s.hexword,z)) and n==len(bank.hist),'binding')
            p.update(split_preferred=(100*tm<=dm and dm>0),lambda_minus=dm,lambda_plus=tm)
            out.write(json.dumps([ident,vec,n,p],separators=(',',':'))+'\n')
    s.need(not inf.read(1),'extra');out.close();inf.close()
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
