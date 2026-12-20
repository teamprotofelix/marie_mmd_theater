from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import threading, functools, os, base64, json
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader'])
 page=b.new_page(viewport={'width':1280,'height':800});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));html=(root/'index.html').read_text().replace('<link rel="stylesheet" href="style.css">','<style>'+ (root/'style.css').read_text()+'</style>').replace('<script type="module" src="player.js"></script>','').replace('src="assets/beat.wav"','src="data:audio/wav;base64,'+base64.b64encode((root/'assets/beat.wav').read_bytes()).decode()+'"');page.set_content(html); assets={str(f.relative_to(root)).replace('\\','/'):base64.b64encode(f.read_bytes()).decode() for f in [root/'data.json',*root.glob('assets/**/*.pmx'),*root.glob('assets/**/*.vmd')]};page.evaluate("assets=>{window.fetch=async u=>{let k=String(u);let a=assets[k];if(!a)return new Response('',{status:404});return new Response(Uint8Array.from(atob(a),c=>c.charCodeAt(0)))}}",assets);page.add_script_tag(content=(root/'player.js').read_text().replace('new URL(config.model,location.href)','new URL(config.model,"https://example.test/")').replace('export {pmx,vmd,boneMatrices};',''));page.wait_for_timeout(1200);print('ERROR',page.locator('#error').text_content(),errors,flush=True);page.wait_for_function('window.MARIE_READY===true',timeout=3000);page.wait_for_function('window.MARIE_TIME>0.5',timeout=15000);page.screenshot(path='/mnt/data/marie_theater_preview.png');print('auto',page.evaluate('window.MARIE_TIME'),page.evaluate('window.MARIE_FRAME_COUNT'))
 page.click('#play');page.wait_for_timeout(250);t=page.evaluate('window.MARIE_TIME');page.wait_for_timeout(350);assert abs(page.evaluate('window.MARIE_TIME')-t)<.02;print('pause pass')
 page.locator('#seek').evaluate("el=>{el.value='8';el.dispatchEvent(new Event('input'))}");page.wait_for_function('Math.abs(window.MARIE_TIME-8)<.05');print('seek pass')
 page.click('#next');page.wait_for_function("document.querySelectorAll('.track')[1].classList.contains('active')");page.click('#play');page.wait_for_function('window.MARIE_TIME>.3');print('next & play pass')
 page.select_option('#light','1');page.select_option('#camera','free');page.mouse.move(450,350);page.mouse.down();page.mouse.move(560,360,steps=4);page.mouse.up();page.wait_for_timeout(250);assert not errors,errors;print('camera / lighting pass')
 page.click('#sound');page.wait_for_timeout(300);print('audio',page.locator('#audio').evaluate('el=>!el.paused'))
 page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(300);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.screenshot(path='/mnt/data/marie_theater_mobile.png');print('mobile layout pass');b.close()
server.shutdown()
