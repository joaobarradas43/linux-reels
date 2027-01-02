#!/usr/bin/env python3
"""Synthesises engine, wind and a light beat from the simulated telemetry, then joins the parts. Usage: sound.py <video dir>"""
import glob, json, os, subprocess, sys
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
d = os.path.abspath(sys.argv[1]); D = json.load(open(f'{d}/data.json')); V = json.load(open(f'{d}/video.json')); SR = 48000; N = int(V['dur']*SR); t = np.arange(N)/SR; rng = np.random.default_rng(3)
shots = V['shots']; F = np.zeros(N, int); rt = np.zeros(N); view = np.empty(N, object); dl = np.zeros(N)
Tof = lambda r, s: np.interp(s, D['cars'][r['car']]['s'], D['cars'][r['car']]['T'])
for k, s in enumerate(shots):
    a = int(s['at']*SR); b = int(shots[k+1]['at']*SR) if k+1 < len(shots) else N; F[a:b] = s.get('audio', s.get('follow', 0)); rt[a:b] = V['t0']+(s['t']+(t[a:b]-s['at'])*s.get('rate', 1) if 't' in s else t[a:b]); view[a:b] = s['cam']
    fo = s.get('audio', s.get('follow', 0))
    if 'sync' in s and fo: dl[a:b] = Tof(V['runners'][0], s['sync'])-Tof(V['runners'][fo], s['sync'])
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, fs=SR, output='sos'), x)
noise = rng.normal(size=N); out = np.zeros(N)
for ri, r in enumerate(V['runners']):
    m = (F == ri).astype(float)
    if m.sum() == 0: continue
    m = np.convolve(m, np.ones(1440)/1440, 'same'); c = D['cars'][r['car']]; T = np.array(c['T']); lap = T[-1]; x = (rt-dl-r.get('delay', 0)) % lap; sl = [(int(s['at']*SR), int(shots[k+1]['at']*SR) if k+1 < len(shots) else N, D['brake'][s['round']][ri]) for k, s in enumerate(shots) if 'round' in s and D['brake'][s['round']][ri]]
    def g(k):   # telemetry along the video; braking rounds replace the lap data
        y = np.interp(x, T[:-1], c[k])
        for a, b, q in sl: z = rt[a:b]; y[a:b] = (z < 0)*.35 if k == 'thr' else (z >= 0)*1. if k == 'brk' else np.interp(z, q['t'], np.array(q['gx'])*.9 if k == 'glat' else q[k])
        return y
    rpm = lp(g('rpm'), 28, 1); rpm[:2000] = rpm[2000]; thr = np.clip(lp(g('thr'), 12, 1), 0, 1); brk = g('brk'); v = g('v')
    rd = r['car'] == 'road'; gt = r['car'] == 'gt3' or rd; f0 = rpm/60*(2 if rd else 4 if gt else 3); ph = 2*np.pi*np.cumsum(f0*(1+.004*lp(noise, 30, 1)*8))/SR; e = np.zeros(N)
    for h, a in ([(.25, .45), (.5, .8), (.75, .3), (1, 1), (1.5, .45), (2, .55), (3, .3), (4, .18), (5, .1)] if gt else [(1/3, .35), (.5, .30), (2/3, .22), (1, 1), (1.5, .32), (2, .62), (2.5, .16), (3, .40), (4, .26), (5, .17), (6, .11), (8, .06)]): e += a*np.sin(ph*h+h*1.7)
    e = np.tanh(e*(.55+.9*thr))*(.30+.70*thr); dark = lp(e, 1500); e = dark+(e-dark)*(.25+.75*thr); e = e+.22*bp(noise, 250, 2600)*e*1.4
    if not gt: e += .05*np.sin(2*np.pi*np.cumsum(2200+rpm*.42)/SR)*(.3+.7*thr)
    gear = np.interp(x, T[:-1], c['gear']); gr = np.array(c['gear'])[np.minimum(np.searchsorted(T, x, 'right')-1, len(c['gear'])-1)]
    for a, b, q in sl: gr[a:b] = np.array(q['gear'])[np.clip(np.searchsorted(q['t'], rt[a:b], 'right')-1, 0, len(q['gear'])-1)]
    ch = np.flatnonzero(np.diff(gr) != 0); duck = np.ones(N)
    for i in ch: # ignition cut on the way up, blip on the way down
        L = int(.045*SR); q = np.arange(int(.09*SR))/SR; j = min(N, i+L)
        if gr[min(i+1, N-1)] > gr[i]: duck[i:j] *= .25; p = bp(rng.normal(size=len(q)), 120, 900)*np.exp(-q*55)*1.6; z = min(N, i+len(p)); out[i:z] += p[:z-i]*.5*m[i]
        else: p = bp(rng.normal(size=len(q)), 90, 500)*np.exp(-q*40)*2; z = min(N, i+len(p)); out[i:z] += p[:z-i]*.5*m[i]
    e *= np.convolve(duck, np.ones(200)/200, 'same'); far = np.where((view == 'heli') | (view == 'trackside') | (view == 'fixed'), .55, 1.); far = np.convolve(far, np.ones(1440)/1440, 'same')
    w = bp(noise, 180, 1500)*(v/330)**2*.30; sq = bp(noise, 900, 2600)*np.clip(np.abs(g('glat'))/{'road': 1.0, 'rtyre': 2.2}.get(r['car'], 5)-.45, 0, 1)*(.22 if r['car'] in ('road', 'rtyre') else .10)
    out += m*(e*.55*far+w+sq)
# beat: soft kick and hat, original, sits under the engine
bpm = V.get('bpm', 128); b = 60/bpm; mu = np.zeros(N)
def add(x, a, g): i = min(N, int(a*SR)); z = min(N, i+len(x)); mu[i:z] += g*x[:z-i]
q = np.arange(int(.32*SR))/SR; kick = np.sin(2*np.pi*(48*q+22*(1-np.exp(-q*28))/28*6))*np.exp(-q*10); q2 = np.arange(int(.05*SR))/SR; hat = bp(rng.normal(size=len(q2)), 7000, 14000)*np.exp(-q2*80)
snare = (bp(rng.normal(size=len(q)), 900, 7000)*.6+.5*np.sin(2*np.pi*185*q))*np.exp(-q*18); root = V.get('root', 41.2); q3 = np.arange(int(b*.46*SR))/SR
for i in range(int(V['dur']/b)+1):
    pat = V.get('beat', 'four')
    if pat == 'four': add(kick, i*b, .9); add(hat, (i+.5)*b, .30)
    elif pat == 'break':
        for w in ([0, .75] if i % 4 == 0 else [.5] if i % 4 == 2 else []): add(kick, (i+w)*b, .95)
        if i % 2: add(snare, i*b, .55)
        for w in (0, .25, .5, .75): add(hat, (i+w)*b, .16+.12*(w == .5))
    else:   # half time
        if i % 4 == 0: add(kick, i*b, 1.); add(kick, (i+1.5)*b, .7)
        if i % 4 == 2: add(snare, i*b, .65)
        add(hat, i*b, .22); add(hat, (i+.5)*b, .16)
    f = root*[1, 1, 1.189, .891][(i//8) % 4]
    for j in (.25, .5, .75): add(np.tanh(2*np.sin(2*np.pi*f*q3)+.6*np.sin(4*np.pi*f*q3))*np.exp(-q3*5)*np.minimum(1, q3*300), (i+j)*b, .28)
for c in V['captions']:
    if c['at'] > 0: q4 = np.arange(int(.35*SR))/SR; add(bp(rng.normal(size=len(q4)), 500, 4000)*np.hanning(len(q4)), max(0, c['at']-.2), .22)
fade = np.clip((V['dur']-t)/.12, 0, 1)*np.clip(t/.02, 0, 1); mix = (out*.62+mu*V.get('music', .30))*fade; os.makedirs(f'{d}/build', exist_ok=True); sf.write(f'{d}/build/mix.wav', mix/np.abs(mix).max()*.9, SR)
if '--audio' in sys.argv: sys.exit()
parts = sorted(glob.glob(f'{d}/build/part*.mp4')); open(f'{d}/build/list.txt', 'w').writelines(f"file '{p}'\n" for p in parts); o = f"{d}/{V['name']}.mp4"
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{d}/build/list.txt', '-i', f'{d}/build/mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', o], check=True); print(o)
