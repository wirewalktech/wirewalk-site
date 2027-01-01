"""Offline browser test of rendered library. All non-site requests are blocked."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse,mimetypes
from playwright.sync_api import sync_playwright
ap=argparse.ArgumentParser()
ap.add_argument('--build',type=Path,required=True);ap.add_argument('--chrome',required=True)
a=ap.parse_args();root=a.build.resolve();site='https://www.wirewalk.com'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=a.chrome,args=['--no-sandbox'])
    for width in (360,390,768,1280):
        c=browser.new_context(viewport={'width':width,'height':900})
        c.add_init_script("Object.defineProperty(navigator,'globalPrivacyControl',{get:()=>true})")
        def route(r):
            req=r.request
            if not req.url.startswith(site+'/') or req.method!='GET':r.abort();return
            target=(root/urlsplit(req.url).path.lstrip('/')).resolve()
            if not target.is_relative_to(root):r.abort();return
            if target.is_dir():target=target/'index.html'
            if target.is_file():r.fulfill(status=200,body=target.read_bytes(),content_type=mimetypes.guess_type(target)[0] or 'application/octet-stream')
            else:r.fulfill(status=404,body='Not found')
        c.route('**/*',route);page=c.new_page();errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        for path in ['/library/','/library/themes/schedulers/','/library/themes/applications/','/library/themes/networking/','/library/themes/os-kernel/','/library/themes/hardware/']:
            assert page.goto(site+path).status==200,path
            assert page.locator('h1').count()==1,path
            assert page.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth+2'),(width,path)
        page.goto(site+'/library/',wait_until='domcontentloaded')
        rows=page.locator('#reference-results [data-reference]');shown=page.locator('#reference-results [data-reference]:visible')
        n=rows.count();assert n>200 and shown.count()==48,(n,shown.count())
        page.locator('#reference-more').click();assert shown.count()==96
        page.locator('#reference-search').fill('mpi4py');assert 0<shown.count()<20
        assert all('mpi4py' in x.lower() for x in shown.evaluate_all('(xs)=>xs.map(x=>x.dataset.search)'))
        page.locator('#reference-theme').select_option('applications');assert shown.count()>0
        page.locator('#reference-search').fill('no-such-resource-9d69');assert shown.count()==0 and page.locator('#reference-empty').is_visible()
        page.locator('#reference-clear').click();assert shown.count()==48
        page.locator('#reference-kind').select_option('Downloadable tool');assert shown.count()>=6
        page.locator('#reference-category').select_option('Benchmarking');assert shown.count()>=2
        assert all(x=='Benchmarking' for x in shown.evaluate_all('(xs)=>xs.map(x=>x.dataset.category)'))
        page.locator('#reference-clear').click()
        assert 'Ansys HFSS' in page.locator('#reference-application option').all_text_contents()
        page.locator('#reference-application').select_option('Ansys HFSS');assert shown.count()>0
        assert all(x=='Ansys HFSS' for x in shown.evaluate_all('(xs)=>xs.map(x=>x.dataset.application)'))
        assert not errors,errors
        print(f'{width}px PASS: {n} cards, search/theme/type/application intersections, reset, empty, more, 6 routes, no page errors')
        c.close()
    c=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900})
    c.route('**/*',route);page=c.new_page();page.goto(site+'/library/')
    assert page.locator('[data-reference]:visible').count()==n
    print('No-JavaScript PASS: all reference cards remain readable')
    c.close();browser.close()
