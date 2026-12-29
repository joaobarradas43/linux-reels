import json,subprocess
from playwright.sync_api import sync_playwright
d='/root/w/f1/videos/brands'; D=json.load(open(d+'/data.json')); V=json.load(open('/root/w/f1/videos/brands/video.json')); V.update(hud='',hud2=[],captions=[],map=None,look='sunset',shots=[{"at":0,"cam":"front","x":-3.6,"y":1.0,"z":6.2,"fov":34}]); D['video']=V
subprocess.run(['/root/w/work/node_modules/.bin/esbuild','/root/w/f1/main.js','--bundle','--log-level=error','--alias:three=/root/w/work/node_modules/three','--outfile=/root/w/f1/brand/bg.js'],check=True)
s=open('/root/w/f1/brand/bg.js').read().replace('W = 1080','W = 2560').replace('H = 1920','H = 1440').replace('cam.updateProjectionMatrix();','cam.aspect=2560/1440;cam.setViewOffset(2560,1440,-560,-40,2560,1440);cam.updateProjectionMatrix();'); open('/root/w/f1/brand/bg.js','w').write(s)
open('/root/w/f1/brand/bg.html','w').write(f'<!doctype html><meta charset=utf-8><style>body{{margin:0}}</style><script>window.DATA={json.dumps(D)}</script><body><script src=bg.js></script>')
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); g=b.new_page(viewport=dict(width=2560,height=1440)); g.set_default_timeout(200000); g.goto('file:///root/w/f1/brand/bg.html'); g.wait_for_function('window.ready',timeout=200000); g.evaluate('draw(3.9)'); g.screenshot(path='/root/w/f1/brand/bg.jpg',type='jpeg',quality=92)
