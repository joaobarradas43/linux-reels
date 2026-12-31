#!/usr/bin/env python3
"""render.py <video dir> <node work dir> --stills 0,2,5 | --part i/n   (one mp4 per part; join.py puts them together with sound)"""
import argparse, json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('work'); ap.add_argument('--stills'); ap.add_argument('--part', default='0/1'); a = ap.parse_args()
here = os.path.dirname(os.path.abspath(__file__)); d = os.path.abspath(a.dir); w = os.path.abspath(a.work); b = f'{d}/build'; os.makedirs(b, exist_ok=True)
D = json.load(open(f'{d}/data.json')); V = json.load(open(f'{d}/video.json')); D['video'] = V; FPS = 30; F = round(V['dur']*FPS); i, m = map(int, a.part.split('/')); tag = 's' if a.stills else f'p{i}'
subprocess.run([f'{w}/node_modules/.bin/esbuild', f'{here}/main.js', '--bundle', '--log-level=error', f'--alias:three={w}/node_modules/three', f'--outfile={b}/{tag}.js'], check=True)
open(f'{b}/{tag}.html', 'w').write(f'<!doctype html><meta charset=utf-8><style>html,body{{margin:0;background:#000;overflow:hidden}}canvas{{display:block}}</style><script>window.DATA={json.dumps(D)}</script><body><script src={tag}.js></script>')
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=next((q for q in [os.environ.get('CHROME', '/opt/pw-browsers/chromium')] if os.path.exists(q)), None), args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); pg = br.new_page(viewport=dict(width=1080, height=1920)); pg.set_default_timeout(180000)
    pg.on('pageerror', lambda e: print('PAGE ERROR', e)); pg.on('console', lambda q: q.type == 'error' and print(q.text[:1500]))
    pg.goto(f'file://{b}/{tag}.html'); pg.wait_for_function('window.ready', timeout=180000)
    shot = lambda t: (pg.evaluate(f'draw({t})'), pg.screenshot(type='jpeg', quality=92))[1]
    if a.stills:
        ts = [float(x) for x in a.stills.split(',')]; t0 = time.time()
        for k, t in enumerate(ts): open(f'{b}/s{k:02d}.jpg', 'wb').write(shot(t))
        print(f'{(time.time()-t0)/len(ts):.2f}s per frame'); n = min(4, len(ts)); r = -(-len(ts)//n)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '1', '-start_number', '0', '-i', f'{b}/s%02d.jpg', '-frames:v', '1', '-vf', f'trim=end_frame={len(ts)},scale=480:-1,tile={n}x{r}', f'{b}/sheet.jpg'], check=True); print(f'{b}/sheet.jpg'); sys.exit()
    lo, hi = F*i//m, F*(i+1)//m; t0 = time.time(); tmp = f'{b}/tmp{i}.mp4'
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=in_range=full:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-video_track_timescale', '30000', tmp], stdin=subprocess.PIPE)
    for f in range(lo, hi):
        ff.stdin.write(shot(f/FPS))
        if f % 100 == 0: print(f, f'{time.time()-t0:.0f}s', flush=True)
    ff.stdin.close()
    if ff.wait(): sys.exit('ffmpeg failed')
    os.replace(tmp, f'{b}/part{i}.mp4'); print('done', i, hi-lo, f'{time.time()-t0:.0f}s')
