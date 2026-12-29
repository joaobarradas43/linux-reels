#!/usr/bin/env python3
"""video.json -> data.json (geometry and simulated laps sampled for the scene). Usage: prep.py <video dir>"""
import json, sys
import numpy as np
from track import *
d = sys.argv[1]; V = json.load(open(f'{d}/video.json'))
p, wl, wr, q = build(V['track']); N = normals(p); n = len(p)
r1 = lambda a, k=2: np.round(np.asarray(a, float), k).tolist()
out = dict(center=r1(p), nl=r1(N, 4), wl=r1(wl), wr=r1(wr), k=r1(curv(p), 5), cars={}, video=V)
for name in V['cars']:
    v, T, a, s = simulate(q, name); c = CARS[name]; top = v.max(); 
    # gears spread geometrically between a low first gear and the top speed
    lim = np.geomspace(top*(.26 if c['gears'] == 8 else .24), top*1.02, c['gears']); g = np.searchsorted(lim, v)
    g = np.minimum(g, c['gears']-1)
    for i in range(1, n):   # no hunting between gears
        if g[i] < g[i-1] and a[i] > 0: g[i] = g[i-1]
    rpm = np.clip(c['rpm']*v/lim[g], c['idle']*.55, c['rpm'])
    q2 = .5*RHO/c['m']; drag = q2*c['cda']*v*v+.12
    thr = np.clip((a+drag)/np.minimum(c['P']/c['m']/v, 40), 0, 1); thr[a < -drag-.5] = 0
    brk = np.clip((-a-drag)/(c['mux']*(G+q2*c['cla']*v*v)), 0, 1)
    lat = v*v*smooth(curv(q), 5)/G; f = lambda x: smooth(x, 5)
    out['cars'][name] = dict(line=r1(q), s=r1(s), T=r1(T, 4), v=r1(v*3.6, 1), gear=(g+1).tolist(), rpm=r1(rpm, 0), thr=r1(f(thr)), brk=r1(f(brk)), glat=r1(lat), glong=r1(f(a)/G), lap=round(float(T[-1]), 3), len=round(float(s[-1]), 1))
json.dump(out, open(f'{d}/data.json', 'w'), separators=(',', ':'))
for k, c in out['cars'].items():
    v = np.array(c['v']); print(k, 'lap', c['lap'], 'max', v.max(), 'min', v.min(), 'max lat g', max(map(abs, c['glat'])), 'max brake g', min(c['glong']))
