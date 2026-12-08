#!/usr/bin/env python3
"""v2: hook hit-cam -> beat-cut build-up -> drop -> half-bar shot cuts -> hit-cam #2 -> hero outro."""
import subprocess, sys, os

W = sys.argv[1]
MUSIC = (sys.argv[2] if len(sys.argv) > 2 else "music") == "music"
GAIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
S, T = f"{W}/src", f"{W}/seg2"; os.makedirs(T, exist_ok=True)
FPS = 30
M0 = 189.44                     # music time at T=0 ; drop (198.01) lands at T=8.57
HB = 1.225                      # half bar
FB = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FS = "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf"
RING = f"{W}/ring.png"
GRADE = ("curves=all='0/0 0.18/0.07 0.5/0.46 0.8/0.84 1/0.95',"
         "colorbalance=rs=-0.08:gs=0:bs=0.09:rm=0.04:bm=-0.04:rh=0.03:bh=-0.03,"
         "eq=saturation=0.82:contrast=1.06,unsharp=5:5:0.7,vignette=PI/5.5")
BARS = "drawbox=y=0:w=iw:h=110:c=black:t=fill,drawbox=y=ih-110:w=iw:h=110:c=black:t=fill"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(" ".join(cmd)[:3000]); print(r.stderr[-3000:]); sys.exit(1)

def fr(t): return round(t * FPS)

def clip(name, src, pieces, t0, t1, z0=1.08, cx=.5, cy=.5, drift=0.04, punches=(), crop=None,
         ring=None, freeze=0):
    """pieces: [(src_start, src_dur, speed)], speed 1 = real time, 0.5 = slow-mo."""
    nf = fr(t1) - fr(t0)
    out = f"{T}/{name}.mp4"
    if os.environ.get("REUSE") and os.path.exists(out): return
    fc = [f"[0:v]split={len(pieces)}" + "".join(f"[p{i}]" for i in range(len(pieces)))]
    for i, (ss, d, sp) in enumerate(pieces):
        fc.append(f"[p{i}]trim={ss}:{ss+d+0.04},setpts=(PTS-STARTPTS)/{sp},fps={FPS},trim=0:{d/sp}[q{i}]")
    fc.append("".join(f"[q{i}]" for i in range(len(pieces))) + f"concat=n={len(pieces)}:v=1:a=0[c0]")
    v = "[c0]"
    if crop:
        x, y, w, h = crop
        v += f"crop={w}:{h}:{x}:{y},scale=1080:1920:flags=lanczos,unsharp=7:7:1.2,"
    else:
        v += "scale=1080:1920,setsar=1,"
    Z = f"{z0}+{drift}*t" + "".join(f"+0.09*exp(-9*(t-{s}))*gte(t,{s})" for s in punches)
    SX = "".join(f"+22*sin((t-{s})*85)*exp(-11*(t-{s}))*gte(t,{s})" for s in punches)
    SY = "".join(f"+14*cos((t-{s})*70)*exp(-11*(t-{s}))*gte(t,{s})" for s in punches)
    v += (f"scale=w='trunc(1080*({Z})/2)*2':h=-2:eval=frame,"
          f"crop=1080:1920:x='max(0,min(iw-ow,(iw-ow)*{cx}{SX}))':y='max(0,min(ih-oh,(ih-oh)*{cy}{SY}))',"
          f"setsar=1,{GRADE}")
    for s in punches:
        v += f",drawbox=w=iw:h=ih:c=white@0.28:t=fill:enable='between(t,{s},{s+0.05})'"
    if freeze:
        v += f",tpad=stop_mode=clone:stop_duration={freeze}"
    v += "[g]"
    fc.append(v)
    ins = ["-i", f"{S}/{src}.mp4"]
    last = "[g]"
    if ring:
        rx, ry, ron = ring
        ins += ["-loop", "1", "-i", RING]
        fc.append(f"[1:v]format=rgba,scale=300:300[rg];{last}[rg]overlay=x={rx-150}:y={ry-150}:enable='gte(t,{ron})'[o]")
        last = "[o]"
    fc.append(f"{last}{BARS},format=yuv420p[v]")
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[v]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-r", str(FPS), "-frames:v", str(nf), out])

segs, audio = [], []          # audio: (src, ss, dur, T_at, gain)
def add(name, t0, t1, **kw): segs.append((name, t0, t1, kw))

# ---- 1. HOOK: shooter aims -> bang -> hit-cam #1 (c4 31.09) frozen on the burst --------
H1 = 31.09
add("h0", 0, 0.45, src="c2", pieces=[(21.84-0.4, 0.45, 1)], z0=1.45, cx=.62, cy=.42, drift=0.1, punches=[0.4])
add("h1", 0.45, 2*HB, src="c4", pieces=[(H1+0.0, 0.14, 0.5)], crop=(0, 319, 300, 533),
    z0=1.0, cx=450/1080, cy=958/1920, drift=0.16, ring=(450, 958, 0.3), freeze=2.0)
audio.append(("c4", H1-0.4, 0.75, 0.0, 1.6))
# ---- 2. BUILD-UP: detail cuts on the beat ------------------------------------------
t = 2*HB
for name, src, ss, z, cx, cy in [("b1", "c4", 2.0, 1.55, .12, .95),   # guns + ammo on the table
                                 ("b2", "c4", 0.0, 1.8, 1.0, .33),    # ear protection on
                                 ("b3", "c2", 5.0, 1.3, .55, .6),     # instructor at the table
                                 ("b4", "c3", 0.2, 1.6, .2, .4)]:     # profile, gun up
    add(name, t, t+HB, src=src, pieces=[(ss, HB+0.05, 1)], z0=z, cx=cx, cy=cy, drift=0.12)
    audio.append((src, ss, HB, t, 0.15 if name == 'b2' else 0.35)); t += HB
add("b5", t, t+HB/2, src="c1", pieces=[(2.8, 0.65, 1)], z0=1.9, cx=.12, cy=.42, drift=0.2)
audio.append(("c1", 2.8, HB/2, t, 0.35)); t += HB/2
# ---- 3. DROP: pre-roll then bang on the drop (T=8.57) -----------------------------------
D = 13.33; pre = HB/2
add("drop", t, t+pre+HB, src="c3", pieces=[(D-pre, pre+0.25, 1), (D+0.25, (HB-0.25)/2+0.03, 0.5)],
    z0=1.35, cx=.25, cy=.45, drift=0.05, punches=[pre])
audio.append(("c3", D-pre, pre+HB, t, 1.5)); t += pre+HB

# ---- 4. SHOTS on every half bar ---------------------------------------------------
L = 0.06
def shot(name, src, s, dur, z, cx, cy):
    global t
    rt = min(0.3, dur-L)
    pieces = [(s-L, L+rt, 1)]
    if dur-L-rt > 0.02: pieces.append((s+rt, (dur-L-rt)/2+0.03, 0.5))
    add(name, t, t+dur, src=src, pieces=pieces, z0=z, cx=cx, cy=cy, drift=0.05, punches=[L])
    audio.append((src, s-L, dur, t, 1.5)); t += dur
t -= L                                             # cut 2 frames before each bang
for i, (src, s, z, cx, cy) in enumerate([
        ("c1", 11.25, 1.15, .3, .5), ("c2", 17.91, 1.3, .7, .45), ("c4", 6.88, 1.15, .6, .5),
        ("c3", 5.31, 1.5, .2, .45), ("c2", 21.84, 1.2, .62, .5), ("c4", 8.2, 1.45, .65, .45),
        ("c1", 3.44, 1.6, .15, .45), ("c4", 10.41, 1.2, .6, .5), ("c3", 21.14, 1.12, .35, .5),
        ("c2", 25.52, 1.5, .65, .45), ("c4", 13.44, 1.3, .62, .5)]):
    shot(f"s{i:02d}", src, s, HB, z, cx, cy)
shot("s11", "c1", 15.09, HB/2, 1.45, .2, .45)       # double-time before the climax
shot("s12", "c3", 27.12, HB/2 - 0.2, 1.3, .25, .45)

# ---- 5. HIT-CAM #2 (c4 51.79) + instructor -------------------------------------------
H2 = 51.79; t_bang = t + 0.2 + L
add("h2", t, 24.50 + 2*HB, src="c4", pieces=[(H2-0.2-L, 0.2+L+0.04, 1), (H2+0.04, 0.1, 0.5)],
    crop=(35, 300, 360, 640), z0=1.0, cx=.5, cy=984/1920, drift=0.12,
    ring=(540, 984, 0.2+L+0.15), freeze=2.6)
audio.append(("c4", H2-0.2-L, 0.52, t, 1.3))
VO_T = t_bang + 0.75
audio.append(("vo", 52.28, 1.6, VO_T, 3.0))
t = 24.50 + 2*HB

# ---- 6. HERO outro: shooter turns to camera ---------------------------------------------
add("hero", t, t+3.4, src="c4", pieces=[(54.25, 1.45, 0.5)], z0=1.12, cx=.5, cy=.55, drift=0.06, freeze=0.6)
audio.append(("c4", 54.25, 1.5, t, 0.3))
TOTAL = t + 3.4
print("total", round(TOTAL, 2), "vo", round(VO_T, 2))

for name, t0, t1, kw in segs:
    clip(name, kw.pop("src"), kw.pop("pieces"), t0, t1, **kw)
with open(f"{T}/list.txt", "w") as f:
    for s in segs: f.write(f"file '{s[0]}.mp4'\n")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/list.txt", "-c", "copy", f"{T}/video.mp4"])

# ---- titles -------------------------------------------------------------------------
title = "НА ЛИНИИ ОГНЯ"
slam = lambda t0: f"x='(w-tw)/2+14*sin((t-{t0})*80)*exp(-9*(t-{t0}))'"
txt = ",".join([
    f"drawtext=fontfile={FB}:text='{title}':fontsize=104:fontcolor=white:shadowcolor=black@0.6:shadowy=4:"
    f"{slam(1.1)}:y=h*0.30:enable='between(t,1.1,{2*HB})'",
    f"drawtext=fontfile={FS}:text='ПОПАДАНИЕ':fontsize=40:fontcolor=white:shadowcolor=black@0.7:shadowy=2:"
    f"x=450-tw/2:y=958+175:enable='between(t,0.8,{2*HB})'",
    f"drawtext=fontfile={FS}:text='ПОПАДАНИЕ':fontsize=40:fontcolor=white:shadowcolor=black@0.7:shadowy=2:"
    f"x=540-tw/2:y=984+175:enable='between(t,{t_bang+0.2},{24.5+2*HB})'",
    f"drawtext=fontfile={FS}:text='«Молодец! Идеально просто!»':fontsize=56:fontcolor=white:shadowcolor=black@0.8:"
    f"shadowy=3:x=(w-tw)/2:y=h-110-200:enable='between(t,{VO_T},{24.5+2*HB})'",
    f"drawtext=fontfile={FB}:text='{title}':fontsize=104:fontcolor=white:shadowcolor=black@0.6:shadowy=4:"
    f"{slam(TOTAL-2.6)}:y=h*0.30:enable='gte(t,{TOTAL-2.6})'",
    f"fade=t=out:st={TOTAL-0.5}:d=0.5"])

# ---- audio ----------------------------------------------------------------------------
ins, fc, shots = ["-i", f"{T}/video.mp4"], [], []
idx = 1
for i, (src, ss, d, at, g) in enumerate(audio):
    s = "c4" if src == "vo" else src
    ins += ["-i", f"{S}/{s}.mp4"]
    extra = "highpass=f=110,afftdn=nf=-25," if src == "vo" else ""
    fc.append(f"[{idx}:a]atrim={ss}:{ss+d},asetpts=PTS-STARTPTS,{extra}afade=t=in:d=0.012,"
              f"afade=t=out:st={d-0.03}:d=0.03,volume={g},adelay={int(at*1000)}:all=1,"
              f"aresample=48000:async=1:first_pts=0[a{i}]")
    shots.append(f"[a{i}]"); idx += 1
fc.append(f"{''.join(shots)}amix=inputs={len(shots)}:normalize=0,asplit=2[fx][sc]")
mix = ["[fx]"]
if MUSIC:
    ins += ["-i", f"{S}/ref.mp4"]
    fc.append(f"[{idx}:a]atrim={M0},asetpts=PTS-STARTPTS,afade=t=in:d=0.2,"
              f"volume='if(between(t,{VO_T-0.1},{VO_T+1.6}),0.35,1)':eval=frame,volume=0.42,"
              f"aresample=48000:async=1:first_pts=0[m0]")
    fc.append("[m0][sc]sidechaincompress=threshold=0.05:ratio=5:attack=3:release=300[m]")
    mix.append("[m]")
else:
    fc.append("[sc]anullsink")
fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,apad=whole_dur={TOTAL},"
          f"atrim=0:{TOTAL},afade=t=out:st={TOTAL-0.5}:d=0.5,volume={GAIN}dB,"
          f"alimiter=limit=0.8:attack=2:release=60,volume=-1.5dB[aout]")
fc.append(f"[0:v]{txt}[vout]")
os.makedirs(f"{W}/out", exist_ok=True)
out = f"{W}/out/{'v2_music' if MUSIC else 'v2_nomusic'}.mp4"
run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "20M", "-bufsize", "40M",
     "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
     "-movflags", "+faststart", "-t", str(TOTAL), out])
print("done", out)
