"""Procedural original UI assets, built at high resolution with supersampling.
The source is the editable master. No copied Unity assets, no AI call.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math

OUT=Path(__file__).resolve().parents[1]/"assets"
OUT.mkdir(exist_ok=True)
S=512
def blank(): return Image.new("RGBA",(S,S))
def finish(im,name,size=256):
    im.resize((size,size),Image.Resampling.LANCZOS).save(OUT/(name+".png"),optimize=True)
def candy(name,base,light,wrap):
    im=blank();d=ImageDraw.Draw(im)
    d.polygon([(188,202),(32,144),(54,242),(22,352),(192,310)],fill=wrap)
    d.polygon([(324,202),(480,144),(458,242),(490,352),(320,310)],fill=wrap)
    d.line([(42,164),(67,240),(40,332)],fill=(255,255,255,95),width=13)
    d.line([(470,164),(445,240),(472,332)],fill=(255,255,255,95),width=13)
    mask=Image.new("L",(S,S));ImageDraw.Draw(mask).ellipse((122,122,390,390),fill=255)
    fill=blank();fd=ImageDraw.Draw(fill)
    fd.rectangle((0,0,S,S),fill=base)
    for x in range(-500,700,115):fd.polygon([(x,512),(x+65,512),(x+577,0),(x+512,0)],fill=light)
    fill.putalpha(mask);im.alpha_composite(fill)
    d=ImageDraw.Draw(im);d.ellipse((122,122,390,390),outline=(105,38,98,150),width=9)
    finish(im,name)
candy("candy","#F559A4","#FD89C3","#C779D1")
candy("candy_mint","#36D5A9","#8DF7D9","#75B6E8")
candy("candy_gold","#FFAF23","#FFE76A","#E98229")
im=blank();pix=im.load()
for y in range(S):
    for x in range(S):
        dx=(x-S/2)/(S/2);dy=(y-S/2)/(S/2);r=math.hypot(dx,dy);a=math.atan2(dy,dx)
        opacity=max(0,1-r)**2*(.55+.45*(.5+.5*math.cos(a*22))**8)
        pix[x,y]=(230,251,255,int(255*opacity))
finish(im,"glow",256)
# Compact pointing hand, ray-free. Shape master uses round joints; soft gradient fills it.
mask=Image.new("L",(S,S));d=ImageDraw.Draw(mask)
d.rounded_rectangle((162,205,426,449),radius=76,fill=255)
d.line([(213,274),(252,89)],fill=255,width=78);d.ellipse((213,46,291,124),fill=255)
for x,y in [(296,205),(356,223),(412,255)]:
    d.ellipse((x-34,y-35,x+34,y+81),fill=255)
d.line([(179,339),(116,245)],fill=255,width=70);d.ellipse((81,210,151,280),fill=255)
# Light gradient stays within the single silhouette.
im=blank();pix=im.load()
for y in range(S):
    for x in range(S):
        a=mask.getpixel((x,y))
        if a:
            v=max(0,min(1,.72+.42*math.exp(-((x-220)**2+(y-180)**2)/27000)-.43*y/S))
            pix[x,y]=(255,int(125+110*v),int(4+60*v),a)
rim=Image.new("RGBA",(S,S));r=ImageDraw.Draw(rim);r.line([(245,94),(221,203)],fill=(255,255,221,170),width=14);r.ellipse((186,244,298,268),fill=(255,255,225,90))
rim=rim.filter(ImageFilter.GaussianBlur(7));rim.putalpha(Image.composite(rim.getchannel("A"),Image.new("L",(S,S)),mask));im.alpha_composite(rim)
finish(im,"hand",512)
def icon(name,paint):
    im=blank();d=ImageDraw.Draw(im);paint(d);finish(im,name)
white="#F4F9FF"
icon("cursor",lambda d:d.polygon([(115,45),(125,440),(225,333),(322,469),(395,421),(291,292),(432,280)],fill=white,outline="#779BB0",width=16))
def gear(d):
    for i in range(8):
        a=i*math.pi/4;x=256+154*math.cos(a);y=256+154*math.sin(a)
        d.rounded_rectangle((x-47,y-47,x+47,y+47),radius=14,fill=white)
    d.ellipse((107,107,405,405),fill=white)
    d.ellipse((204,204,308,308),fill=(0,0,0,0))
icon("settings",gear)
icon("stats",lambda d:[d.rounded_rectangle((x,470-h,x+81,465),radius=33,fill=white) for x,h in [(95,210),(216,390),(337,285)]])
icon("skins",lambda d:(d.polygon([(70,180),(170,215),(170,300),(70,335)],fill=white),d.polygon([(442,180),(342,215),(342,300),(442,335)],fill=white),d.ellipse((147,147,365,365),fill=white)))
icon("bonus",lambda d:d.polygon([(145,70),(440,256),(145,442)],fill=white))
icon("mixer",lambda d:(d.rounded_rectangle((120,125,400,395),radius=40,fill=white),d.ellipse((160,160,360,360),fill="#A8B9D0"),d.rectangle((226,20,286,145),fill=white)))
icon("factory",lambda d:(d.polygon([(60,430),(60,210),(185,290),(185,190),(310,275),(310,130),(450,130),(450,430)],fill=white),d.rectangle((330,50,420,150),fill=white)))
icon("rocket",lambda d:(d.polygon([(256,24),(365,198),(343,390),(256,451),(169,390),(147,198)],fill=white),d.ellipse((205,170,307,272),fill="#90BBD4"),d.polygon([(211,433),(256,500),(301,433)],fill="#FFB633")))
icon("planet",lambda d:(d.ellipse((92,92,420,420),fill=white),d.ellipse((20,210,492,302),outline="#A6B8CE",width=30)))
icon("star",lambda d:d.polygon([(256+math.cos(i*math.pi/5-math.pi/2)*(210 if i%2==0 else 90),256+math.sin(i*math.pi/5-math.pi/2)*(210 if i%2==0 else 90)) for i in range(10)],fill=white))
print("Generated",len(list(OUT.glob("*.png"))),"art assets")
