import numpy as np, wave, subprocess as sp, math
from PIL import Image, ImageDraw, ImageFont
S="/System/Library/Fonts/Supplemental/"
K=lambda s: ImageFont.truetype(S+"Arial Black.ttf",s); B=lambda s: ImageFont.truetype(S+"Arial Bold.ttf",s); R=lambda s: ImageFont.truetype(S+"Arial.ttf",s)
W,H,FPS=1080,1920,30; SC=5.5; N=4; T=SC*N
ACC=(59,130,246);TXT=(255,255,255);MUT=(148,163,184);CARD=(22,33,54)
ease=lambda x:1-(1-min(max(x,0),1))**3
scenes=[("2027 PLAN",["Finish one","thing before","you start","another."]),
        ("HOW IT GOES",["Day 3: a new idea.","Day 4: a new repo.","Day 5: a new logo."]),
        ("THE FIX",["Ship something","small. Every","month."]),
        ("YOUR TURN",["What are you","shipping first?"])]
V="/Users/roberto/repositorio/laterretagames-media/inbox/2026-w53/sat-bg.mp4"
# centre crop 9:16 from the 1280x720 source
raw=sp.run(["ffmpeg","-loglevel","error","-i",V,"-vf","crop=405:720:437:0,scale=1080:1920","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
BGF=np.frombuffer(raw,dtype=np.uint8).reshape(-1,H,W,3); NB=len(BGF)
yy=np.linspace(0,1,H)[:,None,None]; dark=0.5+0.3*np.abs(yy-0.45)*2
def bgframe(t):
    k=int(t*24)%(2*NB-2); k=k if k<NB else 2*NB-2-k
    g=BGF[k].astype(float).mean(axis=2,keepdims=True)*np.array([0.35,0.65,1.25]); return Image.fromarray((g*dark+np.array([4,8,22])).clip(0,255).astype(np.uint8)).convert("RGBA")
def txt(ov,xy,s,f,fill,a):
    if a>0: ImageDraw.Draw(ov).text(xy,s,font=f,fill=fill+(int(255*min(a,1)),))
def frame(t):
    i=min(int(t//SC),N-1); lt=t-i*SC; m=90
    im=bgframe(t); ImageDraw.Draw(im).rectangle([0,0,W,10],fill=ACC)
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); lab,lines=scenes[i]
    a=ease(lt/0.4); txt(ov,(m-60*(1-a),300),lab,B(40),ACC,a)
    fs=100 if i!=1 else 76
    for k,l in enumerate(lines):
        a=ease((lt-0.25-0.2*k)/0.45); txt(ov,(m,380+k*(fs+30)+45*(1-a)),l,K(fs),TXT,a)
    txt(ov,(m,H-420),"La Terreta Games",K(52),TXT,1)
    txt(ov,(m,H-350),"games, apps and tools",R(36),MUT,1)
    p=ImageDraw.Draw(ov); p.rounded_rectangle([m,H-150,W-m,H-138],radius=6,fill=CARD+(255,))
    p.rounded_rectangle([m,H-150,m+int((W-2*m)*t/T),H-138],radius=6,fill=ACC+(255,))
    f=min(ease(lt/0.3),ease((SC-lt)/0.3))
    if f<1: ov.putalpha(ov.getchannel("A").point(lambda v:int(v*f)))
    return Image.alpha_composite(im,ov).convert("RGB")
sr=44100;n=int(sr*T);tt=np.arange(n)/sr
pad=sum(np.sin(2*np.pi*f*tt) for f in (110,164.81,220.0,277.18))/4*0.11*(0.75+0.25*np.sin(2*np.pi*0.25*tt))
beat=np.zeros(n)
for k in np.arange(0,T,0.5):
    s=int(k*sr);L=int(0.18*sr);x=np.arange(L)/sr;beat[s:s+L]+=np.sin(2*np.pi*(90*np.exp(-x*18)+40)*x)*np.exp(-x*22)*0.16
rng=np.random.default_rng(7);wh=np.zeros(n)
for k in [0,SC,2*SC,3*SC]:
    L=int(0.7*sr);nz=np.convolve(rng.standard_normal(L),np.ones(40)/40,mode="same");x=np.linspace(0,1,L);s=int(k*sr);wh[s:s+L]+=nz*np.sin(np.pi*x)**2*0.9
mix=(pad+beat+wh*0.35)*np.minimum(1,np.minimum(tt/0.5,(T-tt)/0.8));mix=mix/max(1,np.abs(mix).max()/0.8)
with wave.open("a.wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((mix*32767).astype(np.int16).tobytes())
OUT="/Users/roberto/repositorio/laterretagames-media/inbox/2026-w53/sat.mp4"
p=sp.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","a.wav","-c:v","libx264","-pix_fmt","yuv420p","-crf","23","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",OUT],stdin=sp.PIPE)
for fi in range(int(T*FPS)): p.stdin.write(frame(fi/FPS).tobytes())
p.stdin.close();p.wait()
for t in (1.5,7.5,13,19): frame(t).save(f"chk{int(t*10)}.png")
