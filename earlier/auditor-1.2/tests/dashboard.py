from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse,os,json,itertools
ap=argparse.ArgumentParser()
ap.add_argument('input',type=Path)
ap.add_argument('path',type=Path)
ap.add_argument('--print',action='store_true')
args=ap.parse_args()
root=args.path
root.mkdir()
doc=args.input.read_text()
sizes=[(1344,920),(845,920),(768,900),(390,844),(320,740)]
tests=[]
errors=[]
with sync_playwright() as lib:
    br=lib.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--disable-gpu','--disable-webgl','--disable-dev-shm-usage','--disable-background-networking','--disable-component-update','--no-first-run','--disable-default-apps','--disable-sync','--disable-features=MediaRouter,OptimizationHints,NetworkServiceInProcess2'])
    for w,h in sizes:
        c=br.new_context(viewport={'width':w,'height':h},device_scale_factor=1,offline=True)
        page=c.new_page()
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.on('request',lambda req:errors.append(req.url))
        page.set_content(doc,wait_until='load')
        if w in (1344,390):
            page.screenshot(path=str(root/f'desktop-{w}.png'))
            for link in ['#router','#boundary','#findings','#heads','#study','#time','#review']:
                page.locator(link).screenshot(path=str(root/f'{link[1:]}-{w}.png'))
        anchors=[]
        if w in (1344,390):
            values=json.loads(page.locator('#pairs').text_content())
            for q,ref,proof in itertools.product(['q0','q1','q4'],['wide','conflict'],['proof','none']):
                page.select_option('#head',q)
                page.select_option('#ref',ref)
                page.select_option('#proof',proof)
                selection=values[f'{q}.{ref}.{proof}']
                a=selection['actual']
                assert page.locator('#cert').inner_text()==a['certificate']
                assert page.locator('#old').inner_text()==selection['v11_recorded']
                assert page.locator('#accepted').inner_text()==('YES' if a['accepted'] else 'NO')
                assert page.locator('#verification').inner_text()==a['proof_verification']
                assert page.locator('#consistency').inner_text()==a['reference_consistency']
                anchors.append([q,ref,proof,a['certificate']])
        routecheck=0
        if w in (1344,390):
            routecheck=page.evaluate("""()=>{
                let items=JSON.parse(document.getElementById('route-data').textContent),n=0;
                for(let [k,v] of Object.entries(items)){
                  const [test,mode,fb]=k.split('/'), el=id=>document.getElementById(id);
                  el('fixture').value=test;el('mode').value=mode;el('selective').value=fb;
                  el('mode').dispatchEvent(new Event('change',{bubbles:true}));
                  if(el('case-context').textContent!==v.title || el('route-note').textContent!==v.note)throw new Error(k);
                  v.items.forEach((obs,i)=>Object.entries(obs).forEach(([letter,val])=>{
                     if(el('r'+i+letter).textContent!==val)throw new Error(k+'/'+letter)
                  }));
                  if(document.documentElement.scrollWidth>window.innerWidth)throw new Error('overflow '+k);
                  n++;
                }
                return n;
            }""")
            assert routecheck==180
        before=page.evaluate("document.documentElement.scrollWidth")
        page.evaluate("document.querySelectorAll('details').forEach(x=>x.open=true)")
        after=page.evaluate("document.documentElement.scrollWidth")
        if before>w or after>w:errors.append(f'layout overflow {w} {before} {after}')
        if w==1344 and args.print:
            page.reload()
            page.set_content(doc,wait_until='load')
            page.pdf(path=str(root/'field-note.pdf'),print_background=True,prefer_css_page_size=True)
        tests.append(dict(width=w,height=h,scroll_width=[before,after],pairs=len(anchors),route_selections=routecheck))
        c.close()
    print(br.version)
    br.close()
(root/'visual-check.json').write_text(json.dumps(dict(viewports=tests,errors=errors),indent=2))
print(tests,errors)
if errors:raise SystemExit(1)

