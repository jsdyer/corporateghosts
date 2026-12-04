"""Exercise the shipped application against its built distribution in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os, json
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
with ThreadingHTTPServer(("127.0.0.1",0), partial(SimpleHTTPRequestHandler,directory=root / "dist")) as server:
    Thread(target=server.serve_forever,daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
        page = browser.new_page(viewport={"width":390,"height":844})
        errors = []
        page.on('pageerror',lambda error: errors.append(str(error)))
        page.goto(base + '/provinces.html?province=ns&q=3057952')
        page.locator('#matches').get_by_text('ABC HOUSING CO-OPERATIVE LIMITED').wait_for()
        assert 'Dartmouth' in page.locator('#matches').inner_text()
        page.select_option('#province', 'bc')
        assert 'telegraph' in page.locator('#example').inner_text()
        assert page.locator('#history').input_value() == 'false'
        assert page.get_by_text('Canada’s Business Registries ↗').get_attribute('href').startswith('https://ised-isde')
        page.set_viewport_size({"width":320,"height":800})
        page.select_option('#province','ab')
        expect(page.locator('#filter')).to_be_visible(timeout=15000)
        page.click('#example')
        expect(page.locator('#matches')).to_contain_text('CURLING')
        page.select_option('#filter','Active')
        expect(page.locator('#matches')).to_contain_text('Active')
        assert 'status=Active' in page.url
        page.reload()
        expect(page.locator('#filter')).to_have_value('Active')
        page.goto(base+'/provinces.html?province=qc&q=habitation+Joliette')
        expect(page.locator('#matches')).to_contain_text('NEQ')
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.select_option('#province','on')
        expect(page.locator('#matches')).to_contain_text('FINTRAC status')
        page.click('#next')
        expect(page.locator('#page')).to_contain_text('Page 2')
        page.select_option('#province','yt')
        expect(page.locator('#submit')).to_have_text('Open federal search')
        page.fill('#term','Whitehorse')
        page.click('#submit')
        expect(page.locator('#region')).to_have_value('yt')
        expect(page.locator('#query')).to_have_value('Whitehorse')
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.set_viewport_size({"width":390,"height":844})
        # Simulate a reader following a shared link and searching before the
        # snapshot metadata arrives. Use an empty subset to avoid a full scan.
        slow = browser.new_page()
        held = []
        slow.route('**/data/manifest.json*', lambda route: held.append(route))
        with slow.expect_request('**/data/manifest.json*'):
            slow.goto(base + '/#q=old&group=sample')
        slow.locator('#query').fill('new search')
        slow.select_option('#sort', 'name')
        slow.locator('#query').press('Enter')
        held[0].fulfill(json={'version':1,'count':1,'sources':[],'types':[],
                              'groups':[{'id':'sample','label':'Sample','count':1,'shards':[]}]})
        expect(slow.locator('#group')).to_be_enabled()
        assert slow.locator('#query').input_value() == 'new search'
        assert slow.locator('#sort').input_value() == 'name'
        assert slow.locator('#group').input_value() == 'sample'
        expect(slow.locator('#records')).to_contain_text('No records match')
        slow.close()
        version = [0]
        requested_ids = []
        snapshot = json.loads((root/'dist/data/manifest.json').read_text())
        snapshot['business_numbers'] = {'version':1,'prefix_length':3,'shards':{'123':'business-numbers-123-abcdef0123456789.json.gz'}}
        page.route('**/data/manifest.json*', lambda route: route.fulfill(content_type='application/json',body=json.dumps(snapshot)))
        page.route('**/data/business-numbers-123-abcdef0123456789.json.gz', lambda route: route.fulfill(content_type='application/json',body=json.dumps({'123456789':['1234567']})))
        def federal(route):
            requested_ids.append(route.request.url.split('id=')[-1])
            director = 'Updated Director' if version[0] else 'Example Director <img>'
            data = {'id':'1234567','legalName':'Example Company <img>','status':'active','statusDetail':'intent_to_dissolve','legislation':'cbca','locality':'Halifax, NS','directors':[{'name':director,'changeType':''}],'annualReturns':[{'year':2025,'status':'filed'}],'controlStatements':[{'names':['Published Person'],'date':'2025-01-01','status':'closed','personType':'knownPerson'}],'filings':[{'type':'incorporation','effectiveDate':'2020-01-01','receivedDate':'2020-01-02','legalName':''}]}
            route.fulfill(content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps({'fetched_at':'2026-11-25T12:0'+str(version[0])+':00Z','data':data}))
        page.route('**/api/corporateghosts/corporation?*',federal)
        page.goto(base+'/')
        for width in (320,390,720,1024,1280):
            page.set_viewport_size({"width":width,"height":850})
            panel=page.locator('#current-record').bounding_box()
            number,kind,submit=[page.locator('#'+key).bounding_box() for key in ('live-id','live-kind','lookup')]
            assert all(box['x'] >= panel['x']+14 and box['x']+box['width'] <= panel['x']+panel['width']-14
                       and box['height'] >= 44 for box in (number,kind,submit))
            if width >= 1024:
                assert len({round(box['y']+box['height']) for box in (number,kind,submit)}) == 1
            if width <= 390:
                assert number['y'] < kind['y'] < submit['y']
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.set_viewport_size({"width":390,"height":844})
        examples=page.locator('#lookup-examples button')
        if examples.count():
            assert examples.count()==2
            assert not requested_ids
            examples.first.click()
            expect(page.locator('#live-kind')).to_have_value('corporation')
            expect(page.locator('#lookup')).to_be_enabled()
            assert requested_ids == [page.locator('#live-id').input_value()]
            examples.last.click()
            expect(page.locator('#live-kind')).to_have_value('business')
            expect(page.locator('#lookup')).to_be_enabled()
            assert len(requested_ids)==1  # No example BN in the simulated index.
            page.select_option('#live-kind','auto')
        page.locator('#live-id').fill('1234567')
        page.locator('#lookup').click()
        page.locator('#live-name').get_by_text('Example Company <img>',exact=True).wait_for()
        assert 'intent to dissolve' in page.locator('#live-fields').inner_text()
        assert '2020-01-01' in page.locator('#live-fields').inner_text()
        assert page.locator('img').count()==0
        page.locator('#save-capture').click()
        expect(page.locator('#live-status')).to_contain_text('Capture saved on this device')
        assert page.evaluate("JSON.parse(localStorage.getItem('coolcode:corporateghosts:captures')).length") == 1
        page.reload()
        expect(page.locator('#saved-count')).to_contain_text('1 saved captures')
        version[0] = 1
        page.locator('#live-id').fill('1234567')
        page.locator('#lookup').click()
        page.locator('#live-comparison').get_by_text('Selected: Updated Director',exact=True).wait_for()
        assert 'closed' in page.locator('#live-control').text_content()
        page.locator('#live-kind').select_option('auto')
        page.locator('#live-id').fill('123 456 789 RC0001')
        page.locator('#lookup').click()
        expect(page.locator('#live-status')).to_contain_text('CRA business number matched federal corporation 1234567')
        expect(page.locator('#lookup')).to_be_enabled()
        assert requested_ids[-1] == '1234567'
        assert '123456789' not in requested_ids
        # An absent federal BN must never be sent as a corporation number.
        before_calls = len(requested_ids)
        page.locator('#live-id').fill('987654321')
        page.locator('#lookup').click()
        expect(page.locator('#live-status')).to_contain_text('No federal match')
        assert len(requested_ids) == before_calls
        bc_link=page.locator('#live-matches a').first
        assert 'historical=false' in bc_link.get_attribute('href')
        assert 'q=987654321' in bc_link.get_attribute('href')
        # A provincial search starts with current registrations and exposes the BN.
        page.route('https://orgbook.gov.bc.ca/api/v4/search/topic?*',lambda route:route.fulfill(content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps({'total':1,'page_size':10,'results':[{'source_id':'BC0000001','inactive':False,'names':[{'type':'entity_name','text':'Example BC Company'},{'type':'business_number','text':'987654321'}],'attributes':[]}]})))
        with page.expect_navigation(): bc_link.click()
        expect(page.locator('#result-status')).to_contain_text('1 matching record')
        assert page.locator('#history').input_value() == 'false'
        assert 'CRA business number 987654321' in page.locator('#matches').inner_text()
        assert page.locator('#matches a').get_attribute('href') == 'https://orgbook.gov.bc.ca/entity/BC0000001'
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.goto(base+'/')
        page.locator('#current-record > details > summary').click()
        page.locator('#clear-saved').click()
        expect(page.locator('#saved-count')).to_contain_text('0 saved captures')
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not errors, errors
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        browser.close()
    server.shutdown()
