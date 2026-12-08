#!/usr/bin/env python3
"""Mobland-style shooting reel: shots cut to the bar grid of the reference track."""
import subprocess, sys, os

W = sys.argv[1]                       # work dir
MUSIC = len(sys.argv) < 3 or sys.argv[2] != "nomusic"
GAIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
S = f"{W}/src"; T = f"{W}/seg"; os.makedirs(T, exist_ok=True)
P, B = 2.4555, 0.6                   # bar length, pre-roll before shot
M0 = 20.44                           # music time of timeline 0 (hit grid)
FPS = 30
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-Light.otf"
FONTB = "/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf"

GRADE = ("eq=brightness=-0.04:contrast=1.12:saturation=0.5:gamma=0.85,"
         "curves=r='0/0.02 0.3/0.2 0.7/0.62 1/0.86':g='0/0.04 0.3/0.24 0.7/0.66 1/0.9'"
         ":b='0/0.07 0.3/0.29 0.7/0.7 1/0.9',vignette=PI/4.5,noise=alls=7:allf=t")
BARS = "drawbox=y=0:w=iw:h=150:c=black:t=fill,drawbox=y=ih-150:w=iw:h=150:c=black:t=fill"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(" ".join(cmd)); print(r.stderr[-2000:]); sys.exit(1)

def seg(name, src, start, rt, slow, z=1.08, cx=.5, cy=.5, shots=(), flash=True, freeze=0, nframes=None):
    """rt seconds real time from start, then `slow` output seconds at 0.5x, then freeze."""
    if os.path.exists(f"{T}/{name}.mp4") and os.environ.get("REUSE"): return
    parts, fc = [], []
    fc.append(f"[0:v]scale=1080:1920,setsar=1,split=2[a][b]")
    if rt <= 0:
        fc.append(f"[a]nullsink;[b]trim={start}:{start+slow/2+0.05},setpts=2*(PTS-STARTPTS),fps={FPS},trim=0:{slow}[c]")
    else:
        fc.append(f"[a]trim={start}:{start+rt},setpts=PTS-STARTPTS,fps={FPS}[ra]")
    if rt <= 0:
        pass
    elif slow > 0:
        fc.append(f"[b]trim={start+rt}:{start+rt+slow/2+0.05},setpts=2*(PTS-STARTPTS),fps={FPS},trim=0:{slow}[sb]")
        fc.append("[ra][sb]concat=n=2:v=1:a=0[c]")
    else:
        fc.append("[b]nullsink;[ra]null[c]")
    w, h = 1080 / z, 1920 / z
    bx = min(max(cx * 1080 - w / 2, 14), 1080 - w - 14)
    by = min(max(cy * 1920 - h / 2, 14), 1920 - h - 14)
    shake = "".join(f"+16*sin((t-{s})*90)*exp(-14*(t-{s}))*gte(t,{s})" for s in shots)
    shy = "".join(f"+10*cos((t-{s})*70)*exp(-14*(t-{s}))*gte(t,{s})" for s in shots)
    v = f"[c]crop=w={w:.0f}:h={h:.0f}:x='{bx:.0f}{shake}':y='{by:.0f}{shy}',scale=1080:1920,setsar=1,{GRADE}"
    if flash:
        for s in shots:
            v += f",drawbox=w=iw:h=ih:c=white@0.22:t=fill:enable='between(t,{s},{s+0.05})'"
    if freeze:
        v += f",tpad=stop_mode=clone:stop_duration={freeze}"
    v += f",{BARS},format=yuv420p[v]"
    fc.append(v)
    run(["ffmpeg", "-v", "error", "-y", "-i", f"{S}/{src}.mp4", "-filter_complex", ";".join(fc),
         "-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(FPS), "-frames:v", str(nframes), f"{T}/{name}.mp4"])

# ---- timeline -------------------------------------------------------------
L = P - B - 0.1                       # slow part filling one bar after shot
plan = [  # name, src, shot(or start), mode, zoom, cx, cy
    ("i1", "c2", 0.2,   "intro", 1.10, .50, .55),
    ("i2", "c4", 1.3,   "intro", 1.15, .45, .62),
    ("k02", "c1", 3.44, "shot", 1.08, .50, .50),
    ("k03", "c2", 17.91, "shot", 1.25, .72, .50),
    ("k04", "c3", 5.31, "shot", 1.08, .50, .50),
    ("k05", "c2", 25.52, "shot", 1.15, .62, .50),
    ("k06", "c1", 11.25, "shot", 1.45, .30, .50),
    ("k07", "c4", 6.88, "double", 1.15, .60, .50, 8.20),
    ("k08", "c3", 13.33, "shot", 1.45, .30, .55),
    ("k09", "c2", 21.84, "shot", 1.20, .62, .50),
    ("k10", "c4", 10.41, "double", 1.30, .65, .55, 11.80),
    ("k11", "c3", 21.14, "shot", 1.08, .50, .50),
    ("k12", "c1", 15.09, "shot", 1.40, .32, .50),
    ("k13", "c3", 34.26, "final", 1.20, .40, .52),
]
FINAL_SLOW, FREEZE = 2.3, 3.4
names, audio = [], []                 # audio: (src, src_start, dur, timeline_t, kind)
t = 0.0
for p in plan:
    name, src, at, mode, z, cx, cy = p[:7]
    dur = {"intro": (2 * P - B) / 2, "shot": P, "double": P}.get(mode, B + 0.1 + FINAL_SLOW + FREEZE)
    nf = round((t + dur) * FPS) - round(t * FPS)
    if mode == "intro":
        seg(name, src, at, 0, dur + 0.1, z, cx, cy, flash=False, nframes=nf)
    elif mode == "shot":
        seg(name, src, at - B, B + 0.1, L + 0.1, z, cx, cy, shots=[B], nframes=nf)
        audio.append((src, at - B, B + 0.55, t, "shot")); dur = P
    elif mode == "double":
        s2 = p[7] - at + B
        seg(name, src, at - B, P + 0.1, 0, z, cx, cy, shots=[B, s2], nframes=nf)
        audio.append((src, at - B, P, t, "double")); dur = P
    else:
        seg(name, src, at - B, B + 0.1, FINAL_SLOW, z, cx, cy, shots=[B], freeze=FREEZE, nframes=nf)
        audio.append((src, at - B, B + 0.55, t, "final")); dur = B + 0.1 + FINAL_SLOW + FREEZE
        final_t = t
    names.append(name); t += dur
TOTAL = t
print("total", round(TOTAL, 2))

with open(f"{T}/list.txt", "w") as f:
    for n in names: f.write(f"file '{n}.mp4'\n")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/list.txt", "-c", "copy", f"{T}/video.mp4"])

# ---- titles ---------------------------------------------------------------
title = "Н А   Л И Н И И   О Г Н Я"
end_t = final_t + B + 0.1 + FINAL_SLOW + 0.9
txt = (f"drawtext=fontfile={FONTB}:text='{title}':fontsize=74:fontcolor=white:shadowcolor=black@0.6:shadowx=0:shadowy=3:x=(w-tw)/2:y=h*0.42"
       f":alpha='if(lt(t,0.6),0,if(lt(t,1.4),(t-0.6)/0.8,if(lt(t,3.4),1,max(0,1-(t-3.4)/0.6))))':enable='lt(t,4.2)',"
       f"drawtext=fontfile={FONT}:text='— зимний сезон —':fontsize=44:fontcolor=white@0.9:shadowcolor=black@0.7:shadowx=0:shadowy=2:x=(w-tw)/2:y=h*0.42+110"
       f":alpha='if(lt(t,1.0),0,if(lt(t,1.8),(t-1.0)/0.8,if(lt(t,3.4),1,max(0,1-(t-3.4)/0.6))))':enable='lt(t,4.2)',"
       f"drawtext=fontfile={FONTB}:text='«Молодец. Идеально.»':fontsize=58:fontcolor=white:shadowcolor=black@0.6:shadowx=0:shadowy=3:x=(w-tw)/2:y=h-150-170"
       f":alpha='if(lt(t,{final_t+B+0.1+FINAL_SLOW+0.25}),0,min(1,(t-{final_t+B+0.1+FINAL_SLOW+0.25})/0.3))':enable='gte(t,{final_t+B+0.1+FINAL_SLOW})',"
       f"drawtext=fontfile={FONTB}:text='{title}':fontsize=74:fontcolor=white:shadowcolor=black@0.6:shadowx=0:shadowy=3:x=(w-tw)/2:y=h*0.42"
       f":alpha='if(lt(t,{end_t}),0,min(1,(t-{end_t})/0.7))':enable='gte(t,{end_t})',"
       f"fade=t=out:st={TOTAL-0.8}:d=0.8")

# ---- audio ----------------------------------------------------------------
ins, fc, mix = ["-i", f"{T}/video.mp4"], [], []
idx = 1
if MUSIC:
    ins += ["-i", f"{S}/ref.mp4"]
    md = final_t + B + 0.03
    fc.append(f"[{idx}:a]atrim={M0}:{M0+md},asetpts=PTS-STARTPTS,afade=t=in:d=0.6,afade=t=out:st={md-0.05}:d=0.05,volume=0.55,aresample=48000:async=1:first_pts=0[m0]")
    idx += 1
for i, (src, ss, d, at, kind) in enumerate(audio):
    ins += ["-i", f"{S}/{src}.mp4"]
    tail = "aecho=0.8:0.6:90|180|320:0.45|0.3|0.18," if kind != "double" else ""
    if kind == "final":
        tail = "aecho=0.8:0.7:120|260|480|800:0.55|0.4|0.28|0.18,"
    fc.append(f"[{idx}:a]atrim={ss}:{ss+d},asetpts=PTS-STARTPTS,afade=t=in:d=0.15,afade=t=out:st={d-0.12}:d=0.12,"
              f"apad=pad_dur=2.5,{tail}bass=g=6:f=90,volume=4.0,adelay={int(at*1000)}:all=1,aresample=48000:async=1:first_pts=0[s{i}]")
    mix.append(f"[s{i}]"); idx += 1
# ending voice line
vo_t = final_t + B + 0.1 + FINAL_SLOW + 0.25
ins += ["-i", f"{S}/c4.mp4"]
fc.append(f"[{idx}:a]atrim=52.26:53.9,asetpts=PTS-STARTPTS,highpass=f=120,afftdn=nf=-25,afade=t=in:d=0.05,afade=t=out:st=1.5:d=0.14,"
          f"volume=3.2,adelay={int(vo_t*1000)}:all=1,aresample=48000:async=1:first_pts=0[vo]")
mix.append("[vo]")
shots = [m for m in mix if m.startswith("[s")]
fc.append(f"{''.join(shots)}amix=inputs={len(shots)}:normalize=0,asplit=2[sb][sc]")
rest = ["[sb]", "[vo]"]
if MUSIC:
    fc.append("[m0][sc]sidechaincompress=threshold=0.03:ratio=8:attack=5:release=450:makeup=1[m]")
    rest.append("[m]")
else:
    fc.append("[sc]anullsink")
fc.append(f"{''.join(rest)}amix=inputs={len(rest)}:normalize=0:duration=longest,apad=whole_dur={TOTAL},atrim=0:{TOTAL},"
          f"volume={GAIN}dB,alimiter=limit=0.8:attack=2:release=60,volume=-1.5dB[aout]")
fc.append(f"[0:v]{txt}[vout]")
out = f"{W}/out/{'reel_music' if MUSIC else 'reel_nomusic'}.mp4"
os.makedirs(f"{W}/out", exist_ok=True)
run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
     "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-maxrate", "20M", "-bufsize", "40M", "-profile:v", "high", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-t", str(TOTAL), out])
print("done", out)
