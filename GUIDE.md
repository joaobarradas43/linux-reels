# Ghost Lap: how to make a video
Setup once per session (three.js, esbuild):
    mkdir -p ~/work && cd ~/work && npm init -y && npm i three@0.188 esbuild
    pip install --break-system-packages numpy scipy soundfile playwright
Per video, from this folder:
    videos/<slug>/video.json                         write it, copying the shape of the three examples
    python3 prep.py videos/<slug>                    simulates the laps, prints lap times and limits
    python3 render.py videos/<slug> ~/work --stills 0,3,6,9    look at build/sheet.jpg BEFORE the full render
    python3 render.py videos/<slug> ~/work --part 0/2 &  python3 render.py videos/<slug> ~/work --part 1/2 ; wait
    python3 sound.py videos/<slug>                   engine sound, beat, joins the parts, writes the mp4
About 1.8 s per frame and per process, 2 processes at once: 28 s of video is about 13 minutes.

video.json: track (csv name in data/ or id in f1-circuits.geojson: pt-1972 Estoril, pt-2008 Portimao, tr-2005 Istanbul, za-1961 Kyalami, us-1956 Watkins Glen, it-1914 Mugello, be-1925 Spa...), cars (f1, nodf, gt3, road in track.py; add variants there), look (day, sunset, overcast, dawn, coast, night with floodlights; add new ones in world.js), dur, t0 (race time at the first frame), hud (onboard, duel or empty), map [x,y,size], pass (sideways metres when two cars meet), runners, shots, captions, hud2 (gap, clock).
shots: cam onboard, chase, front, side, heli, trackside; follow = runner index; t = race time; sync = metres where both cars are level.
Known limits: flat map; the csv tracks are finer than the geojson ones, so check very slow corners (Norisring hairpin is too slow); models: f1Car, gtCar (kind gt), roadCar (kind road, a hatchback).
Captions: 23 characters a line, y 330 to 460. Keep the bottom 380 px and the right 120 px free of anything important.
Never draw real teams, sponsors, liveries, helmets, drivers, the F1 logo or race footage.
Every number on screen comes from prep.py output; historical facts are checked on the web first.
Vary the format, the look, the liveries, the cameras, the hook and the beat: no two videos of the same day alike.

Added 2026-12-30: shot.split [a,b] draws two runners in two stacked bands (use hud2 split and captions at y 905); hud2 lead (left:1 = metres still missing to lap the other car); shot.plate moves the speed plate (0 hides it); shot.audio picks the runner heard; beat four, break or half; runner.paint overrides livery colours; car rtyre = F1 on road tyres. pass keeps both cars on the asphalt.

# Publishing notes (YouTube Studio)
Channel: Ghost Lap, handle @ghostlapsim (NOT @ghost.lap, which was taken), ID UCnSXaiSFEIvFhsVU9P7Fsgg.
https://studio.youtube.com/channel/UCnSXaiSFEIvFhsVU9P7Fsgg/videos/upload?d=ud
If the page says "nao tem autorizacao": Mudar de conta, pick Ghost Lap, then open the address again.
Time field in Agendar: cmd+a does not select there. Click once, End, Backspace x8, type HH:MM, Return, then check the screenshot.
Date field opens on tomorrow: click it and pick today.
The Mudar de conta button opens a new tab that the pane blocks: navigate to https://www.youtube.com/channel_switcher instead.

Added 2026-12-31: shot.pair [a,b] shows two of three runners side by side (use sync and pass; the duel hud follows the pair); shot.lx moves the point the chase and front cameras look at; V.hold keeps a delayed runner's map dot on the start line; hide the delayed car in shots before its start; car half = F1 with half the power. Flat layers (ground, run-off, asphalt, lines, kerbs) are painted by renderOrder without depth: this fixed grass patches covering the track in heli shots.
render.py uses /opt/pw-browsers/chromium (or $CHROME). About 1.3 s per frame with 4 parts at once.
Sepang: do not say F1 left in 2017. News in July 2026 announced a race there for October 2026; check first. pt-1972 (Estoril) misses the slow chicane, its lap time is too fast.

Added 2027-01-01: car nodrag (F1 without air resistance) and heavy (F1 at twice the mass, not used yet); shot.lanes [a,b,c] puts cars in fixed lanes, metres left of the centre line (null leaves one alone); cam fixed (at_s, off, y, look_s) for a camera standing on the track, good at the finish line; shot.rate slows a shot down (sound follows); hud2 togo lists the metres each runner still has to the flag. Side shots with |x| over 8 can end up behind the barrier. Mugello: F1 raced there only in 2020 and it is not on the 2027 calendar.

Added 2027-01-02: V.brake {s0, rounds:[[km/h per runner or null]]} simulates stops from a line at s0 (prep.py prints metres, time, peak g); a shot with round uses t = seconds since braking began; hud2 brake lists speed and metres, shot.hudY moves it; V.marks [[s, text, colour]] paints distance lines and boards; runner.laps makes one car run several laps (togo counts them). Kyalami: last F1 race in Africa, 14 March 1993; a return was not confirmed on 2027-01-02 and the layout history was not checked.
