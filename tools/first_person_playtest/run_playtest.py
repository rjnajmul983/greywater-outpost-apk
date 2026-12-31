import asyncio, json, math
from pathlib import Path
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'screenshots/gameplay'; OUT.mkdir(parents=True,exist_ok=True)
async def main():
    checks=[]; errors=[]
    async with async_playwright() as p:
        browser=await p.chromium.launch(headless=True, executable_path='/usr/bin/chromium', args=['--no-sandbox','--disable-dev-shm-usage','--hide-scrollbars'])
        context=await browser.new_context(viewport={'width':1280,'height':720},device_scale_factor=1,is_mobile=True,has_touch=True)
        page=await context.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append('console error: '+m.text) if m.type=='error' else None)
        await page.goto('about:blank')
        html=(ROOT/'tools/first_person_playtest'/'index.html').read_text()
        css=(ROOT/'tools/first_person_playtest'/'style.css').read_text()
        js=(ROOT/'tools/first_person_playtest'/'playtest.js').read_text()
        html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+css+'</style>')
        html=html.replace('<script src="playtest.js"></script>','<script>'+js+'</script>')
        await page.set_content(html,wait_until='load'); await page.wait_for_timeout(250)
        assert await page.locator('#view').count()==1
        checks.append('Chromium mobile landscape launch + canvas: PASS')
        await page.locator('#deploy').click(); await page.wait_for_timeout(250)
        state0=await page.evaluate('window.GWO_TEST.getState()'); assert state0['started']
        checks.append('Match initialization: PASS')
        cdp=await context.new_cdp_session(page)
        async def touch_start(x,y,tid=1):
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y,'id':tid,'radiusX':5,'radiusY':5,'force':1}]})
        async def touch_move(x,y,tid=1):
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y,'id':tid,'radiusX':5,'radiusY':5,'force':1}]})
        async def touch_end():
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        async def tap(locator,tid=2):
            b=await page.locator(locator).bounding_box(); x=b['x']+b['width']/2; y=b['y']+b['height']/2
            await touch_start(x,y,tid); await page.wait_for_timeout(60); await touch_end(); await page.wait_for_timeout(100)
        # Actual emulated touchscreen joystick drag.
        jb=await page.locator('#joystick').bounding_box(); jx=jb['x']+jb['width']/2; jy=jb['y']+jb['height']/2
        await touch_start(jx,jy,1); await touch_move(jx,jy-35,1); await page.wait_for_timeout(900); await touch_end(); await page.wait_for_timeout(180)
        state1=await page.evaluate('window.GWO_TEST.getState()')
        moved=math.hypot(state1['position'][0]-state0['position'][0],state1['position'][1]-state0['position'][1])
        assert moved>.5, f'touch joystick movement too small: {moved}'
        checks.append(f'Real touch joystick movement: PASS ({moved:.2f} world units)')
        # Touch-look drag aligns the first-person view toward the nearest AI.
        e=state1['enemies'][0]; px,py=state1['position']; target=math.atan2(e['y']-py,e['x']-px)
        delta=(target-state1['player']['a']+math.pi)%(2*math.pi)-math.pi
        lb=await page.locator('#look').bounding_box(); lx=lb['x']+lb['width']*.55; ly=lb['y']+lb['height']*.45
        dx=max(-130,min(130,delta/.0045)); await touch_start(lx,ly,3); await touch_move(lx+dx,ly,3); await touch_end(); await page.wait_for_timeout(200)
        await tap('[data-action="aim"]',4)
        ammo0=(await page.evaluate('window.GWO_TEST.getState()'))['player']['ammo']
        await tap('[data-action="fire"]',5); await page.wait_for_timeout(160)
        state2=await page.evaluate('window.GWO_TEST.getState()')
        assert state2['player']['ammo']==ammo0-1
        checks.append('Touch aim + fire / ammo decrement: PASS')
        await page.screenshot(path=str(OUT/'GWO_v045_first_person_mobile_combat.png'),full_page=True)
        # Magazine reload and grenade actions.
        await tap('[data-action="reload"]',6); await page.wait_for_timeout(1350)
        state3=await page.evaluate('window.GWO_TEST.getState()'); assert state3['player']['ammo']==30
        checks.append('Touch reload + magazine refill: PASS')
        n0=state3['player']['grenades']; await tap('[data-action="grenade"]',7)
        state4=await page.evaluate('window.GWO_TEST.getState()'); assert state4['player']['grenades']==n0-1
        checks.append('Touch grenade throw + inventory: PASS')
        await tap('[data-action="crouch"]',8); state5=await page.evaluate('window.GWO_TEST.getState()'); assert state5['player']['stance']=='crouch'
        await tap('[data-action="prone"]',9); state6=await page.evaluate('window.GWO_TEST.getState()'); assert state6['player']['stance']=='prone'
        checks.append('Touch crouch/prone state transitions: PASS')
        await tap('[data-action="prone"]',10); await page.wait_for_timeout(180)
        await page.screenshot(path=str(OUT/'GWO_v045_first_person_mobile_playtest.png'),full_page=True)
        state_final=await page.evaluate('window.GWO_TEST.getState()')
        checks.append('Actual browser gameplay screenshot captured after touch play: PASS')
        if errors: checks.append('Browser errors: '+json.dumps(errors))
        await browser.close()
    report={'build':'GREYWATER OUTPOST Mobile v0.4.5 First-Person Playtest Harness','tests':checks,'touch_moved_world_units':round(moved,3),'player_final':state_final['player'],'enemies_final':state_final['enemies'],'browser_errors':errors,'screenshots':['screenshots/gameplay/GWO_v045_first_person_mobile_combat.png','screenshots/gameplay/GWO_v045_first_person_mobile_playtest.png'],'scope':'Interactive Canvas 2D raycaster greybox test harness with mobile touch controls; not the full 3D game and not final art.'}
    (ROOT/'reports'/'MOBILE_FIRST_PERSON_PLAYTEST_v0.4.5.json').write_text(json.dumps(report,indent=2))
    (ROOT/'reports'/'MOBILE_FIRST_PERSON_PLAYTEST_v0.4.5.log').write_text('\n'.join(checks)+'\n')
    print(json.dumps(report,indent=2))
asyncio.run(main())
