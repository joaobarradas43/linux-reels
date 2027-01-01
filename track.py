"""Circuit geometry, racing line and a point-mass lap simulation."""
import json, math, os
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import lsq_linear
import scipy.sparse as sp
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
G = 9.81; RHO = 1.2
# mass kg, power W at the wheels, drag area, downforce area, tyre grip lateral / longitudinal, max engine braking helps nothing here
CARS = {
 'f1':   dict(m=800,  P=735e3, cda=1.30, cla=5.0, mul=1.98, mux=1.80, tr=.98, gears=8, rpm=11800, idle=7200, vmax=350),
 'nodf': dict(m=800,  P=735e3, cda=1.30, cla=0.0, mul=1.98, mux=1.80, tr=.98, gears=8, rpm=11800, idle=7200, vmax=350),
 'half': dict(m=800,  P=367.5e3, cda=1.30, cla=5.0, mul=1.98, mux=1.80, tr=.98, gears=8, rpm=11800, idle=7200, vmax=350),  # f1 with half the power
 'heavy': dict(m=1600, P=735e3, cda=1.30, cla=5.0, mul=1.98, mux=1.80, tr=.98, gears=8, rpm=11800, idle=7200, vmax=350),  # f1 at twice the mass
 'nodrag': dict(m=800, P=735e3, cda=0.0, cla=5.0, mul=1.98, mux=1.80, tr=.98, gears=8, rpm=11800, idle=7200, vmax=900),  # f1 with no air resistance, downforce kept
 'gt3':  dict(m=1350, P=390e3, cda=1.05, cla=2.5, mul=1.60, mux=1.50, tr=.95, gears=6, rpm=8500,  idle=5200, vmax=285),
 'rtyre': dict(m=800, P=735e3, cda=1.30, cla=5.0, mul=0.98, mux=0.98, tr=.98, gears=8, rpm=11800, idle=7200, vmax=350),  # f1 on road tyres: only the grip changes
 'road': dict(m=1550, P=150e3, cda=0.68, cla=0.0, mul=0.98, mux=0.98, tr=.60, gears=6, rpm=6500,  idle=2800, vmax=240),
}
def load(name):
    f = f'{D}/{name}.csv'
    if os.path.exists(f):
        a = np.loadtxt(f, delimiter=',', comments='#'); return a[:, :2], a[:, 3], a[:, 2], None
    for q in json.load(open(f'{D}/f1-circuits.geojson'))['features']:
        if q['properties']['id'] == name:
            c = np.array(q['geometry']['coordinates'])[:, :2]
            if np.allclose(c[0], c[-1]): c = c[:-1]
            la = math.radians(c[:, 1].mean()); xy = np.c_[(c[:, 0]-c[0, 0])*111320*math.cos(la), (c[:, 1]-c[0, 1])*110570]
            return xy, np.full(len(xy), 6.), np.full(len(xy), 6.), q['properties']['length']
    raise SystemExit('unknown track '+name)
def resample(xy, wl, wr, ds):
    p = np.r_[xy, xy[:1]]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = int(s[-1]/ds); u = np.arange(n)*s[-1]/n
    f = CubicSpline(s, p, bc_type='periodic')
    return f(u), np.interp(u, s, np.r_[wl, wl[0]]), np.interp(u, s, np.r_[wr, wr[0]]), s[-1]/n
def normals(p):
    t = np.roll(p, -1, 0)-np.roll(p, 1, 0); t /= np.hypot(*t.T)[:, None]; return np.c_[-t[:, 1], t[:, 0]]   # points left
def curv(p):
    d1 = (np.roll(p, -1, 0)-np.roll(p, 1, 0))/2; d2 = np.roll(p, -1, 0)-2*p+np.roll(p, 1, 0)
    return (d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0])/np.hypot(*d1.T)**3
def smooth(x, k):
    w = np.hanning(k+2)[1:-1]; w /= w.sum(); h = k//2
    return np.convolve(np.r_[x[-h:], x, x[:h]], w, 'valid')
def line(p, wl, wr, margin=1.5):
    n = len(p); N = normals(p); I = sp.identity(n, format='csr'); R = sp.csr_matrix((np.ones(n), (np.arange(n), (np.arange(n)+1) % n)), (n, n))
    L = R-2*I+R.T; A = sp.vstack([L@sp.diags(N[:, 0]), L@sp.diags(N[:, 1]), 1e-4*I]).tocsr(); b = -np.r_[L@p[:, 0], L@p[:, 1], np.zeros(n)]
    r = lsq_linear(A, b, (-np.maximum(wr-margin, .1), np.maximum(wl-margin, .1)), max_iter=60)
    return p+N*r.x[:, None], r.x
def simulate(p, car, laps=3):
    c = CARS[car]; ds = np.hypot(*(np.roll(p, -1, 0)-p).T); k = np.abs(smooth(curv(p), 5)); n = len(p)
    q = .5*RHO/c['m']
    den = k-c['mul']*q*c['cla']; v = np.where(den > 1e-6, np.sqrt(c['mul']*G/np.maximum(den, 1e-6)), 200.); v = np.minimum(v, c['vmax']/3.6)
    def left(vv, kk):   # share of grip left for accelerating or braking
        lat = vv*vv*kk/(c['mul']*(G+q*c['cla']*vv*vv)); return math.sqrt(max(0, 1-min(1, lat)**2))
    for _ in range(laps):
        for i in range(n):
            j = (i+1) % n; vv = v[i]; gx = c['mux']*(G+q*c['cla']*vv*vv)*left(vv, k[i])
            a = min(c['P']/c['m']/max(vv, 5), gx*c['tr']*.62)-q*c['cda']*vv*vv-.12
            v[j] = min(v[j], math.sqrt(max(1, vv*vv+2*a*ds[i])))
    for _ in range(laps):
        for i in range(n-1, -1, -1):
            j = (i+1) % n; vv = v[j]; a = c['mux']*(G+q*c['cla']*vv*vv)*left(vv, k[j])+q*c['cda']*vv*vv
            v[i] = min(v[i], math.sqrt(vv*vv+2*a*ds[i]))
    dt = 2*ds/(v+np.roll(v, -1)); ax = (np.roll(v, -1)**2-v**2)/(2*ds)
    return v, np.r_[0, np.cumsum(dt)], ax, np.r_[0, np.cumsum(ds)]
def build(name, ds=3.):
    xy, wl, wr, L = load(name)
    p, wl, wr, _ = resample(xy, wl, wr, ds)
    if L: # coarse map source: scale to the official length
        cur = np.hypot(*(np.roll(p, -1, 0)-p).T).sum(); p = p*L/cur; p, wl, wr, _ = resample(p, wl, wr, ds)
    for _ in range(2 if L is None else 4): p = np.c_[smooth(p[:, 0], 7), smooth(p[:, 1], 7)]
    q, off = line(p, wl, wr); q = np.c_[smooth(q[:, 0], 7), smooth(q[:, 1], 7)]
    return p, wl, wr, q
if __name__ == '__main__':
    import sys
    for t in sys.argv[1:]:
        p, wl, wr, q = build(t); o = []
        for c in ('f1', 'gt3', 'road'):
            v, T, a, s = simulate(q, c); o.append(f"{c} {int(T[-1]//60)}:{T[-1]%60:05.2f} max {v.max()*3.6:.0f} min {v.min()*3.6:.0f}")
        print(f'{t:14s} {s[-1]:.0f} m', ' | '.join(o))
