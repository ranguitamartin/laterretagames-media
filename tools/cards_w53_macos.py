from PIL import Image, ImageDraw, ImageFont
import numpy as np
S="/System/Library/Fonts/Supplemental/"
B=lambda s: ImageFont.truetype(S+"Arial Bold.ttf",s); R=lambda s: ImageFont.truetype(S+"Arial.ttf",s); K=lambda s: ImageFont.truetype(S+"Arial Black.ttf",s)
I="/Users/roberto/repositorio/laterretagames-media/inbox/2026-w53/"
ACC=(59,130,246);TXT=(255,255,255);MUT=(148,163,184)
def bg(p,dk):
    im=Image.open(p).convert("RGB").resize((1600,900),Image.LANCZOS)
    a=np.asarray(im).astype(float); x=np.linspace(0,1,1600)[None,:,None]
    a*=(1-dk*np.clip(1-x/0.6,0,1)); return Image.fromarray(a.astype(np.uint8))
def wrap(d,t,f,mw):
    o=[];c=""
    for w in t.split():
        x=(c+" "+w).strip()
        if d.textlength(x,font=f)<=mw:c=x
        else:o.append(c);c=w
    o.append(c);return o
def brand(d,name,url):
    m=90
    d.text((m,900-m-70),name,font=K(38),fill=TXT); (d.text((m,900-m-24),"by La Terreta Games",font=R(26),fill=MUT) if name=="AppWatch" else None)
    f=B(30);d.text((1600-m-d.textlength(url,font=f),900-m-30),url,font=f,fill=ACC)
m=90
im=bg(I+"tue-bg.png",0.6);d=ImageDraw.Draw(im);d.rectangle([0,0,1600,10],fill=ACC)
d.text((m,80),"ONE DASHBOARD",font=B(30),fill=ACC)
f=K(70);y=160
for l in wrap(d,"Four stores. One year-end review.",f,900): d.text((m,y),l,font=f,fill=TXT);y+=88
d.text((m,y+30),"Google Play, App Store, Steam, itch.io.",font=R(36),fill=MUT)
brand(d,"AppWatch","appwatch.dev"); im.save(I+"tue.png")
im=bg(I+"thu-bg.png",0.6);d=ImageDraw.Draw(im);d.rectangle([0,0,1600,10],fill=ACC)
d.text((m,80),"NEW YEAR, SOLO DEV EDITION",font=B(30),fill=ACC)
f=K(60);y=150
for l in wrap(d,"Resolutions of a solo dev",f,850): d.text((m,y),l,font=f,fill=TXT);y+=76
f=B(36);y+=30
for t in ["1. Finish the old project.","2. Do not start a new project.","3. Start a new project on January 2nd."]:
    d.text((m,y),t,font=f,fill=TXT);y+=60
brand(d,"La Terreta Games","laterretagames.com"); im.save(I+"thu.png")
