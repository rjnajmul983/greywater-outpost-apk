from pathlib import Path
from playwright.sync_api import sync_playwright
import json
ROOT=Path(__file__).resolve().parents[1]; html=(ROOT/'tools/mobile_hud/index.html').read_text(); out=ROOT/'screenshots/developer/mobile_v03'; results=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']); page=b.new_page(viewport={'width':914,'height':411},has_touch=True,is_mobile=True,device_scale_factor=1); errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.set_content(html); page.screenshot(path=str(out/'hud_landscape_914x411.png'))
 c=page.context.new_cdp_session(page)
 def touch(typ,pts):c.send('Input.dispatchTouchEvent',{'type':typ,'touchPoints':[{'x':x,'y':y,'id':i} for i,x,y in pts]})
 def center(sel):r=page.locator(sel).bounding_box();return r['x']+r['width']/2,r['y']+r['height']/2
 jx,jy=center('#joystick');fx,fy=center('[data-action=fire]');touch('touchStart',[(1,jx,jy)]);touch('touchMove',[(1,jx+30,jy-20)]);assert page.evaluate('controlLab.move.x')>.4;touch('touchStart',[(1,jx+30,jy-20),(2,fx,fy)]);assert page.evaluate('controlLab.held.fire && controlLab.move.x>.4');page.screenshot(path=str(out/'hud_simultaneous_move_fire.png'));touch('touchEnd',[]);assert page.evaluate('!controlLab.held.fire && controlLab.move.x===0');results.append('Simultaneous joystick + fire and release PASS')
 for action in ['aim','crouch','prone','jump','reload','throw','interact','secondary','heal','sprint']:
  page.locator('[data-action='+action+']').tap();assert page.evaluate('(a)=>controlLab.events.some(e=>e.action===a&&e.phase==="down")',action)
 assert page.evaluate('controlLab.stance==="prone" && controlLab.slot==="secondary" && controlLab.aim');results.append('10 action touch taps and stance/aim/slot toggles PASS')
 touch('touchStart',[(3,530,160)]);touch('touchMove',[(3,570,185)]);touch('touchEnd',[]);assert page.evaluate('controlLab.look.x>0 && controlLab.look.y>0');results.append('Touch look delta PASS')
 page.locator('#settings').tap();assert page.locator('#panel').is_visible();page.locator('#sensitivity').evaluate("e=>{e.value='1.7';e.dispatchEvent(new Event('input'))}");assert page.evaluate('controlLab.sensitivity')==1.7;page.locator('#reset').tap();assert page.evaluate('controlLab.sensitivity')==1;page.screenshot(path=str(out/'hud_settings.png'));results.append('Settings open, sensitivity and reset PASS')
 for w,h in [(667,375),(640,320),(844,390),(1024,600)]:
  page.set_viewport_size({'width':w,'height':h});page.locator('#settings').tap() if page.locator('#panel').is_visible() else None
  rects=[]
  for el in page.locator('[data-action],#joystick').all():
   r=el.bounding_box();assert r and r['x']>=0 and r['y']>=0 and r['x']+r['width']<=w+.5 and r['y']+r['height']<=h+.5,(w,h,r)
   assert r['width']>=43.5 and r['height']>=43.5,(w,h,r)
   rects.append(r)
  for i,a in enumerate(rects):
   for z in rects[i+1:]:
    assert min(a['x']+a['width'],z['x']+z['width'])-max(a['x'],z['x'])<=.5 or min(a['y']+a['height'],z['y']+z['height'])-max(a['y'],z['y'])<=.5,(w,h,a,z)
  page.screenshot(path=str(out/f'hud_landscape_{w}x{h}.png'))
 results.append('Four landscape viewport bounds, 44px touch targets and no overlapping action bounds PASS');page.set_viewport_size({'width':390,'height':844});assert page.locator('.rotate').is_visible();results.append('Portrait rotate prompt PASS');assert not errors,errors;results.append('No page JS errors PASS');b.close()
(ROOT/'reports/mobile_v03_hud_test.json').write_text(json.dumps({'scope':'standalone HTML control lab, not game','results':results},indent=2));print('\n'.join(results))
