#!/usr/bin/env python3
"""Add silkscreen (pin labels, back info text, dragon art) to ull-dragon.kicad_pcb.
Run only while no KiCad has the board open. Re-runnable: removes its own items first (uuid prefix)."""
import re, uuid, sys, math
from PIL import Image, ImageFilter
import numpy as np
PCB='/home/blueeyes/projects/hardware/ull-dragon/boards/ull-dragon/ull-dragon.kicad_pcb'
SRC='/home/blueeyes/projects/hardware/ull-dragon/extra/art/dragon-source.png'
OX,OY=100.0,100.0; W=22.86; CX=OX+W/2
TAG='5117c0de'   # uuid prefix marking generated silk
def U(): return TAG+'-'+str(uuid.uuid4())[9:]
s=open(PCB).read()
def top_blocks(s):
    """(start,end) of every top-level item of the board"""
    i=s.index('\n\t(')
    while i>=0:
        d=0;j=i+2
        while True:
            ch=s[j]
            if ch=='"':
                j+=1
                while s[j]!='"':
                    if s[j]=='\\': j+=1
                    j+=1
            elif ch=='(':d+=1
            elif ch==')':
                d-=1
                if d==0: break
            j+=1
        yield i,j+1
        i=s.find('\n\t(',j)
# drop previously generated items, and the header 3D models (owner does not want headers shown)
out=[];last=0
for i,j in top_blocks(s):
    blk=s[i:j]
    if '(uuid "'+TAG in blk and re.match(r'\n\t\(gr_',blk):
        out.append(s[last:i]); last=j
s=''.join(out)+s[last:]
s=re.sub(r'\n\t\t\(model "[^"]*PinHeader_1x\d+_P2\.54mm_Vertical\.step"(?:(?!\n\t\t\))[\s\S])*\n\t\t\)','',s)
def fix_prop(m):
    b=m.group(0)
    b=re.sub(r'\(at [-\d.]+ [-\d.]+(?: [-\d.]+)?\)','(at 0 0 0)',b,count=1)
    if b.lstrip().startswith('(property "Reference"') and '(hide yes)' not in b:
        b=re.sub(r'(\(layer "[^"]+"\))',r'\1\n\t\t\t(hide yes)',b,count=1)
    return b
s=re.sub(r'\n\t\t\(property "[^"]*" "[^"]*"\n(?:(?!\n\t\t\))[\s\S])*\n\t\t\)',fix_prop,s)
s=re.sub(r'(\(fp_text user "\$\{REFERENCE\}\\nUSB-C"\n\t\t\t\(at [^)]*\)\n\t\t\t\(unlocked yes\)\n\t\t\t\(layer )"F.SilkS"',r'\1"F.Fab"',s)
s=s.replace('(thickness 0.0994)','(thickness 0.2104)').replace('(thickness 1.265)','(thickness 1.065)').replace('FR4 7628/3313 (JLC04161H-3313)','FR4 7628 (JLC04161H-7628)')
items=[]
def text(t,x,y,layer,w=0.65,h=1.0,th=0.15,just=None,ko=False,rot=0,face=None):
    back=layer.startswith('B.')
    j=[]
    if just: j.append(just)
    if back: j.append('mirror')
    js=f'\n\t\t\t(justify {" ".join(j)})' if j else ''
    fc=f'\n\t\t\t\t(face "{face}")' if face else ''
    items.append(f"""\t(gr_text "{t}"
\t\t(at {x:.3f} {y:.3f} {rot})
\t\t(layer "{layer}")
\t\t(uuid "{U()}")
\t\t(effects
\t\t\t(font{fc}
\t\t\t\t(size {h} {w})
\t\t\t\t(thickness {th})
\t\t\t){js}
\t\t)
\t)""")
    if ko:
        bw=len(t)*w*0.95+0.7; bh=h+0.75
        x0,x1,y0,y1=x-bw/2,x+bw/2,y-bh/2,y+bh/2
        for a,b,c,d in((x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0)): line(a,b,c,d,layer,0.15)
def poly(pts,layer):
    items.append(f"""\t(gr_poly
\t\t(pts
\t\t\t{' '.join(f'(xy {x:.3f} {y:.3f})' for x,y in pts)}
\t\t)
\t\t(stroke
\t\t\t(width 0)
\t\t\t(type solid)
\t\t)
\t\t(fill yes)
\t\t(layer "{layer}")
\t\t(uuid "{U()}")
\t)""")
def line(x1,y1,x2,y2,layer,w=0.15):
    items.append(f"""\t(gr_line
\t\t(start {x1:.3f} {y1:.3f})
\t\t(end {x2:.3f} {y2:.3f})
\t\t(stroke
\t\t\t(width {w})
\t\t\t(type solid)
\t\t)
\t\t(layer "{layer}")
\t\t(uuid "{U()}")
\t)""")
def circle(x,y,r,layer,w=0.15,fill=False):
    items.append(f"""\t(gr_circle
\t\t(center {x:.3f} {y:.3f})
\t\t(end {x+r:.3f} {y:.3f})
\t\t(stroke
\t\t\t(width {w})
\t\t\t(type solid)
\t\t)
\t\t(fill {'yes' if fill else 'no'})
\t\t(layer "{layer}")
\t\t(uuid "{U()}")
\t)""")
def hatch(x0,x1,y0,y1,layer,pitch=0.9,wd=0.42):
    """band of slanted stripes"""
    hgt=y1-y0; x=x0
    while x+wd+hgt<=x1:
        poly([(x+hgt,y0),(x+hgt+wd,y0),(x+wd,y1),(x,y1)],layer); x+=pitch
H=43.18
HOLES=[(2.3,2.3),(W-2.3,2.3),(2.3,H-2.3),(W-2.3,H-2.3)]
PITCH=2.54; Y1=OY+6.35
# ---------- front ----------
F='F.SilkS'
# front labels
left=['RST','2','3','4','5','0','1','6','7','14','15','GND']
right=['TX','RX','23','22','21','20','19','18','9','G','3V','5V']
for i,t in enumerate(left):
    # 14/15 are narrower so they stay clear of the fiducial beside them
    text(t,OX+2.3,Y1+i*PITCH,F,just='left',w=0.6 if t in('14','15') else 0.65)
for i,t in enumerate(right):
    # power labels are narrow: C2 and U2 leave under 1 mm beside those pins
    # the regulator pads leave under 1 mm beside the 3V3 and 5V pins: "3" fits there, "5V" goes below the last pin
    # power labels stand upright beside their pins: the regulator pads leave 1.2 mm there
    if t=='5V': text('5V',OX+20.2,Y1+i*PITCH,F,w=0.6,rot=90)
    elif t=='3V': text('3V3',OX+20.2,Y1+i*PITCH,F,w=0.6,rot=90)
    elif t=='G': text('GND',OX+20.2,Y1+i*PITCH,F,w=0.6,rot=90)
    else: text(t,OX+20.62,Y1+i*PITCH,F,just='right')
# each word sits under its own button, with an arrow up to it
text('RST',OX+9.75,OY+21.6,F,w=0.6,h=1.0)
text('BOOT',OX+12.3,OY+21.6,F,w=0.6,h=1.0)
for ax in (9.75,12.3): poly([(OX+ax,OY+20.0),(OX+ax+0.45,OY+20.7),(OX+ax-0.45,OY+20.7)],F)
for hx,hy in HOLES: circle(OX+hx,OY+hy,1.65,F)
# ---------- back ----------
B='B.SilkS'
bl=['RST','2','3','4','5','0','1','SDA','SCL','14','15','GND']
br=['TX','RX','23','22','21','20','19','18','9','GND','3V3','5V']
for i,t in enumerate(bl): text(t,OX+3.55,Y1+i*PITCH,B,ko=t in('RST','GND'))
for i,t in enumerate(br): text(t,OX+W-3.55,Y1+i*PITCH,B,ko=t in('GND','3V3','5V'))
for hx,hy in HOLES:
    circle(OX+hx,OY+hy,1.72,B)
    for k in range(8):
        import math
        a=k*math.pi/4+math.pi/8
        line(OX+hx+1.3*math.cos(a),OY+hy+1.3*math.sin(a),OX+hx+1.55*math.cos(a),OY+hy+1.55*math.sin(a),B,0.15)
hatch(OX+4.5,OX+W-4.5,OY+0.55,OY+1.15,B)
# ---- trading-card style layout (coordinates "as seen from the back": bx flips x) ----
def bx(v): return OX+W-v
def frame(xa,ya,xb,yb,layer,w=0.15):
    for p,q,r,t in((xa,ya,xb,ya),(xb,ya,xb,yb),(xb,yb,xa,yb),(xa,yb,xa,ya)): line(p,q,r,t,layer,w)
def star(cx,cy,ro,ri,layer):
    pts=[]
    for k in range(10):
        a=-math.pi/2+k*math.pi/5; r=ro if k%2==0 else ri
        pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    poly(pts,layer)
# name bar, left; attribute symbol, right
text('BLUE-EYES',bx(10.6),OY+2.35,B,w=1.15,h=1.4,th=0.24)
text('WHITE DRAGON',bx(10.6),OY+4.2,B,w=0.85,h=1.0,th=0.17)
LX,LY,LS=bx(17.35),OY+2.6,0.5        # LIGHT attribute: circle with the light character, drawn as strokes
circle(LX,LY,1.02,B,0.15)
def gl(pts):
    for (x1,y1),(x2,y2) in zip(pts,pts[1:]): line(LX-x1*LS,LY+y1*LS,LX-x2*LS,LY+y2*LS,B,0.15)
gl([(0,-1.05),(0,-0.4)]); gl([(-0.75,-0.95),(-0.45,-0.5)]); gl([(0.75,-0.95),(0.45,-0.5)])
gl([(-1.05,-0.25),(1.05,-0.25)])
gl([(-0.3,-0.25),(-0.38,0.35),(-1.0,1.0)])
gl([(0.3,-0.25),(0.3,0.8),(0.5,1.0),(1.05,1.0),(1.05,0.65)])
# level: eight star balls, right aligned like the card
for k in range(8):
    sx=bx(16.75-k*1.42); sy=OY+5.6
    circle(sx,sy,0.58,B,0.13); star(sx,sy,0.42,0.17,B)
# picture frame and text box
text('ATK/3000 DEF/2500',CX,OY+23.1,B,w=0.66,h=1.0,th=0.17)
info=['SHT40 .... 0x44','BMI270 ... 0x68','MMC5603 .. 0x30','BMP580 ... 0x46','SDA 6 / SCL 7','LEDS 8 / BOOT 9']
for i,t in enumerate(info): text(t,CX,OY+26.8+i*1.3,B,w=0.66,h=1.0)
text('FEED ME 5V',CX,OY+38.9,B,w=0.8,h=1.0,th=0.17)
# USB test pads on the back
text('D+',OX+12.95,OY+24.3,B,w=0.6,h=1.0)
text('D-',OX+9.1,OY+25.65,B,w=0.6,h=1.0)
poly([(CX-0.8,OY+40.0),(CX+0.8,OY+40.0),(CX,OY+41.1)],B)
hatch(OX+8.3,OX+W-8.3,OY+41.75,OY+42.35,B)
# dragon
ART_W=13.3; PX=0.05; N=int(round(ART_W/PX)); ATOP=OY+6.6
im=Image.open(SRC).convert('RGB')
a=np.asarray(im).astype(float)/255
lum=0.299*a[...,0]+0.587*a[...,1]+0.114*a[...,2]
st=(lum>0.58)                                                   # stencil at full resolution
ys,xs=np.where(st); st=st[ys.min():ys.max()+1,xs.min():xs.max()+1]   # crop to the dragon
hi=Image.fromarray((st*255).astype('uint8'))
NH=int(round(N*st.shape[0]/st.shape[1]))
g=hi.resize((N,NH),Image.BOX)                                  # area average keeps thin strokes
bb=(np.asarray(g)>110)
def despeckle(mask,minpx):
    """flip connected regions of True smaller than minpx"""
    H,Wd=mask.shape; seen=np.zeros_like(mask,bool); out=mask.copy()
    for y in range(H):
        for x in range(Wd):
            if mask[y,x] and not seen[y,x]:
                st=[(y,x)]; seen[y,x]=True; comp=[]
                while st:
                    cy,cx=st.pop(); comp.append((cy,cx))
                    for ny,nx in((cy+1,cx),(cy-1,cx),(cy,cx+1),(cy,cx-1)):
                        if 0<=ny<H and 0<=nx<Wd and mask[ny,nx] and not seen[ny,nx]:
                            seen[ny,nx]=True; st.append((ny,nx))
                if len(comp)<minpx:
                    for cy,cx in comp: out[cy,cx]=False
    return out
bb=despeckle(bb,12)            # white specks under ~0.03 mm2
bb=~despeckle(~bb,12)          # pinholes under ~0.03 mm2
m=Image.fromarray((bb*255).astype('uint8'))
m.save('/home/blueeyes/projects/hardware/ull-dragon/extra/art/dragon-silk.png')
b=np.asarray(m)>127
# runs per row, merged down while identical
open_runs={}; rects=[]
for r in range(NH+1):
    runs=set()
    if r<NH:
        row=b[r]; c=0
        while c<N:
            if row[c]:
                c0=c
                while c<N and row[c]: c+=1
                runs.add((c0,c))
            else: c+=1
    for k in list(open_runs):
        if k not in runs: rects.append((k[0],open_runs.pop(k),k[1],r))
    for k in runs:
        if k not in open_runs: open_runs[k]=r
x_right=CX+ART_W/2   # mirrored: image left edge is on the board's right, so it reads true from the back
for c0,r0,c1,r1 in rects:
    xa=x_right-c0*PX; xb=x_right-c1*PX; ya=ATOP+r0*PX; yb=ATOP+r1*PX
    poly([(xa,ya),(xb,ya),(xb,yb),(xa,yb)],'B.SilkS')
print('rects',len(rects),'art mm',ART_W,NH*PX)
i=s.rstrip().rfind(')')
s=s[:i].rstrip('\n')+'\n'+'\n'.join(items)+'\n)\n'
open(PCB,'w').write(s)
