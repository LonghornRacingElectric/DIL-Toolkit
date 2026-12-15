"""Offline Chrome smoke test for the Michigan player. Requires Playwright and Chrome."""
from survey import MEDIA as am,REPORTS as ar,TEMP as mi
import json,hashlib
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True,args=['--mute-audio','--disable-gpu'])
 tab=b.new_page(viewport={'width':1440,'height':1040},device_scale_factor=1);fails=[]
 tab.on('pageerror',lambda e:fails.append(str(e)))
 tab.on('console',lambda c:fails.append(c.text[:140]) if c.type=='error' else None)
 tab.goto((am/'index.html').as_uri())
 tab.wait_for_function("document.querySelector('video').readyState>=1")
 tab.wait_for_timeout(400)
 tab.screenshot(path=str(mi/'player.png'))
 v=tab.locator('#film')
 def details():
  r=v.evaluate('e=>[e.currentTime,e.videoWidth,e.paused,e.duration,...["loc","speed","steer","rl","rr","flag","yaw","clock","gas"].map(k=>document.getElementById(k).textContent)]');print(r);return r
 def wait():
  tab.wait_for_function("document.querySelector('video').readyState>=2&&!document.querySelector('video').seeking",timeout=9000)
  tab.wait_for_timeout(220)
 def select(which):
  tab.get_by_role('button',name=which,exact=True).click(); wait()
 def seek(at):
  v.evaluate('e=>{e.muted=true;e.currentTime='+str(at)+';}');wait()
 seek(41.95);t1=details()
 tab.screenshot(path=str(mi/'player-in.png'))
 select('Cockpit');t2=details()
 v.evaluate('e=>e.play()');tab.wait_for_timeout(500)
 select('Chase');tab.wait_for_timeout(660);t3=details()
 v.evaluate('e=>e.pause()');seek(65.9);t4=details()
 select('Cockpit');t5=details()
 select('Both');t7=details()
 assert abs(t7[0]-t5[0])<.1 and t7[1]==1920 and t7[3]>79 and t7[4:]==t5[4:]
 assert tab.locator('#download').get_attribute('href')=='Benjamin-both.mp4'
 seek(69.73)
 select('Exterior');t8=details()
 assert abs(t8[0]-69.73)<.02 and t8[1]==2560 and 79<t8[3]<80
 assert tab.locator('#download').get_attribute('href')=='Benjamin-exterior.mp4'
 select('Chase'); seek(73);select('Power test');t6=details()
 seek(15);t9=details()
 tab.screenshot(path=str(mi/'test-in.png'))
 select('Cockpit');t10=details()
 assert abs(t10[0]-73)<.02
 select('Power test');t11=details()
 assert abs(t11[0]-15)<.02
 select('Both')
 tab.locator('#jumps button').filter(has_text='Inside rear spin').click();wait()
 assert abs(details()[0]-40)<.025
 tab.locator('#map').focus();tab.keyboard.press('ArrowRight');wait()
 print('seeked to',details()[0])
 tab.locator('[data-speed="0.25"]').click()
 assert v.evaluate('e=>e.playbackRate')==.25
 select('Highlights'); seek(15.75);t12=details()
 assert abs(t12[3]-39.333333)<.01 and t12[8]=='39.9%'
 select('Exterior');t13=details()
 assert abs(t13[0]-41.95)<.02
 select('Both')
 w=tab.locator('#six')
 w.evaluate('e=>{e.muted=true;return e.play()}')
 tab.wait_for_timeout(400)
 assert w.evaluate('e=>e.currentTime>0&&e.videoWidth===1920&&e.duration>18&&!e.paused')
 v.evaluate('e=>e.play()'); tab.wait_for_timeout(350)
 assert w.evaluate('e=>e.paused')
 v.evaluate('e=>e.pause()')
 tab.locator('#compare').click()
 wait()
 assert v.evaluate('e=>e.currentTime<2&&e.duration<26&&!e.paused')
 v.evaluate('e=>e.pause()')
 select('Both');seek(41.95);tab.evaluate('window.scrollTo(0,0)')
 tab.wait_for_timeout(520);tab.screenshot(path=str(mi/'last-in.png'))

 tab.set_viewport_size({'width':360,'height':908});tab.wait_for_timeout(240)
 print(tab.evaluate('[document.documentElement.clientWidth,document.documentElement.scrollWidth,Array.from(document.images).map(x=>x.naturalWidth)]'),fails)
 tab.screenshot(path=str(mi/'player-mobile.png'),full_page=True)
 for width in (320,360,390,450,510,536,580,625,740,780,795,800,980,1040,1061,1150,1200,1340,1600,1920):
  tab.set_viewport_size({'width':width,'height':910})
  assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
  assert tab.evaluate("Array.from(document.querySelectorAll('button:not([hidden])')).every(b=>b.getBoundingClientRect().right<=innerWidth && b.scrollWidth<=b.clientWidth)"),width
 assert tab.evaluate("Array.from(document.querySelectorAll('.gallery img')).every(i=>i.complete && i.naturalWidth===2560)")
 print('Tested the full lap views, highlights, both power tests and layout at 20 widths')
 assert not fails and t1[1]==1920 and t2[1]==2560 and abs(t2[0]-t1[0])<.02 and t2[2] and not t3[2] and t3[0]>42.5
 assert abs(t4[0]-t5[0])<.1 and t6[0]<.01 and t9[8]=='39.6%' and t9[10]=='114°/s R'
 hrefs=tab.evaluate('Array.from(document.links).map(e=>e.getAttribute("href"))')
 for path in hrefs:
  assert (am/path).is_file(),path
 assert len(fails)==0
 result={'browser':'Chrome '+b.version,'widths_px':[320,360,390,450,510,536,580,625,740,780,795,800,980,1040,1061,1150,1200,1340,1600,1920],
    'views':['both','cockpit','chase','exterior','limit','exit','sweep'],'checks':['play while switching','preserve paused time','hold and speed controls','highlight to full run','separate lap and exit times','map keyboard seek','native image widths','no horizontal overflow','one active video','local links'],'errors':fails,'sha256':hashlib.sha256((am/'index.html').read_bytes()).hexdigest()}
 (ar/'playback.json').write_text(json.dumps(result,indent=2)+'\n')
 b.close()
