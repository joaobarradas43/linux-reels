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
if 'brake' in V:   # straight line tests: constant speed to the brake line, then full braking to a stop
    B = V['brake']; out['brake'] = []
    for rnd in B['rounds']:
        R = []
        for r, v0 in zip(V['runners'], rnd):
            if v0 is None: R.append(None); continue
            c = CARS[r['car']]; top = max(out['cars'][r['car']]['v'])/3.6; lim = np.geomspace(top*(.26 if c['gears'] == 8 else .24), top*1.02, c['gears'])
            q2 = .5*RHO/c['m']; dt = .001; v = v0/3.6; x = tt = 0.; rows = [[-8., -8*v, v, 0.], [-.001, -.001*v, v, 0.]]
            while v > 0:
                a = c['mux']*(G+q2*c['cla']*v*v)+q2*c['cda']*v*v+.12
                if round(tt/dt) % 20 == 0: rows.append([tt, x, v, a])
                x += v*dt-a*dt*dt/2; v -= a*dt; tt += dt
            rows += [[tt, x, 0., rows[-1][3]], [tt+.15, x, 0., 0.], [60., x, 0., 0.]]; M = np.array(rows)
            g = np.minimum(np.searchsorted(lim, M[:, 2]), c['gears']-1); rpm = np.clip(c['rpm']*M[:, 2]/lim[g], c['idle']*.55, c['rpm'])
            R.append(dict(t=r1(M[:, 0], 3), s=r1(M[:, 1], 3), v=r1(M[:, 2]*3.6, 1), gx=r1(-M[:, 3]/G), gear=(g+1).tolist(), rpm=r1(rpm, 0), stop=round(x, 1), time=round(tt, 2), peak=round(M[:, 3].max()/G, 1)))
            print('brake', r['car'], v0, 'km/h ->', R[-1]['stop'], 'm', R[-1]['time'], 's, peak', R[-1]['peak'], 'g')
        out['brake'].append(R)
json.dump(out, open(f'{d}/data.json', 'w'), separators=(',', ':'))
for k, c in out['cars'].items():
    v = np.array(c['v']); print(k, 'lap', c['lap'], 'max', v.max(), 'min', v.min(), 'max lat g', max(map(abs, c['glat'])), 'max brake g', min(c['glong']))
