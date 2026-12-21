"""Perspective harbour scene: a 3D container ship projected to SVG. Run: python gen.py > scene.svg"""
import math, random
f, H0, CAMY, CX = 1000, 630, 70, 720
HAZE = (200, 53, 95)
def hexrgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))
def mix(a,b,t): return tuple(round(a[i]+(b[i]-a[i])*t) for i in range(3))
def css(c): return '#%02x%02x%02x'%c
def fade(base,z,k=1.0):
    t=max(0,min(1,(z-250)/1700))*k; return css(mix(hexrgb(base),HAZE,t*.92))
def P(x,y,z,mir): 
    if mir: y=-y
    return (CX+f*x/z, H0-f*(y-CAMY)/z)

def ship(cx,cz,s,d,mir=False,seed=1,nb=14,nr=5,prec=1):
    rnd=random.Random(seed); dx,dz=d; rx,rz=-dz,dx
    def W(u,v,y): return (cx+u*s*dx+v*s*rx, y*s, cz+u*s*dz+v*s*rz)
    def pt(u,v,y): x,yy,z=W(u,v,y); return P(x,yy,z,mir)
    polys=[]   # (sortkey, points, fill, stroke)
    def face(pts,fill,key,stroke=None): polys.append((key,[pt(*p) for p in pts],fill,stroke))
    FB=14
    hull=[(-180,-23),(120,-23),(150,-19),(172,-9),(180,0),(172,9),(150,19),(120,23),(-180,23)]
    # hull walls (camera-facing edges only), then deck
    for (u1,v1),(u2,v2) in zip(hull,hull[1:]+hull[:1]):
        eu,ev=u2-u1,v2-v1; nu,nv=ev,-eu   # outward normal for this winding is (ev,-eu)
        n=((nu*dx+nv*rx),(nu*dz+nv*rz)); mx,_,mz=W((u1+u2)/2,(v1+v2)/2,0)
        if n[0]*(-mx)+n[1]*(-mz)>0:
            z=mz; shade=.55+.45*max(0,min(1,(n[0]+1)/2))
            face([(u1,v1,0),(u2,v2,0),(u2,v2,FB),(u1,v1,FB)],fade('#0b0306',z),(1e9,0))
            face([(u1,v1,0),(u2,v2,0),(u2,v2,2.6),(u1,v1,2.6)],fade('#7d1a3a',z),(1e9,1))
    if not mir: face([(u,v,FB) for u,v in hull],fade('#2c0b17',cz),(1e9,2))
    boxes=[]
    def box(u0,u1,v0,v1,y0,y1,side,top=None,bands=0):
        zc=W((u0+u1)/2,(v0+v1)/2,0)[2]; boxes.append((zc,y0,u0,u1,v0,v1,y1,side,top,bands))
    # containers: 14 bays x 5 rows, tiers vary
    pal=['#140509']*6+['#1b0710']*5+['#240a15']*4+['#3a1126']*3+['#7a1f40','#a51d4b']
    bl,rw=221/nb,41/nr
    for i in range(nb):
        u0=-124+i*bl
        for j in range(nr):
            v0=-20+j*rw; tiers=max(1,min(5,round(rnd.gauss(3.1 if abs(j-(nr-1)/2)<1.6 else 2.2, .9)-(.6 if i>nb*.8 else 0))))
            col=rnd.choice(pal)
            for t in range(tiers):
                box(u0+.4,u0+bl-.4,v0+.35,v0+rw-.35,FB+t*7.2,FB+(t+1)*7.2,col if t%2==0 or rnd.random()<.6 else rnd.choice(pal))
    box(-176,-148,-17,17,FB,FB+58,'#2a0c18',None,3)          # bridge house
    box(-169,-157,-6,6,FB+58,FB+72,'#1c0711',None,0)         # funnel
    box(-153,-148,-3,3,FB+58,FB+82,'#1c0711',None,0)        # mast
    box(118,126,-5,5,FB,FB+6,'#2a0c18'); box(150,154,-3,3,FB,FB+4,'#2a0c18')
    for zc,y0,u0,u1,v0,v1,y1,side,top,bands in boxes:
        z=zc; sk=(-zc,y0)
        tcol=fade(css(mix(hexrgb(side),hexrgb('#ff7a9e'),.42)),z); ecol=fade(css(mix(hexrgb(side),hexrgb('#ff7a9e'),.10)),z); scol=fade(side,z)
        stroke='#ffc9d6' if not mir else None
        if not mir: face([(u0,v0,y1),(u1,v0,y1),(u1,v1,y1),(u0,v1,y1)],tcol,sk,stroke)
        face([(u0,v1,y0),(u1,v1,y0),(u1,v1,y1),(u0,v1,y1)],scol,sk)           # +v side
        face([(u1,v0,y0),(u1,v1,y0),(u1,v1,y1),(u1,v0,y1)],ecol,sk)           # +u end
        for b in range(bands):                                                  # lit windows on the bridge
            yy=y0+(y1-y0)*(.22+.22*b)
            face([(u0+3,v1,yy),(u1-3,v1,yy),(u1-3,v1,yy+3),(u0+3,v1,yy+3)],fade('#ffc9d6',z),(sk[0],sk[1]+.5))
            face([(u1,v0+3,yy),(u1,v1-3,yy),(u1,v1-3,yy+3),(u1,v0+3,yy+3)],fade('#ff7a9e',z),(sk[0],sk[1]+.5))
    polys.sort(key=lambda p:p[0],reverse=False)
    # hull first (key[0]=1e9 means draw earliest), then boxes far to near
    polys.sort(key=lambda p:(-p[0][0] if p[0][0]>1e8 else -p[0][0],p[0][1]))
    out=[]
    for key,pts,fill,stroke in sorted(polys,key=lambda p:(0 if p[0][0]>1e8 else 1, p[0][0] if p[0][0]>1e8 else p[0][0], p[0][1])):
        d_=' '.join((f'{x:.1f},{y:.1f}' if prec else f'{x:.0f},{y:.0f}') for x,y in pts)
        out.append(f'<polygon points="{d_}" fill="{fill}"'+(f' stroke="{stroke}" stroke-opacity=".38" stroke-width=".6" stroke-linejoin="round"' if stroke else ' stroke="#00000030" stroke-width=".3"')+'/>')
    return '\n'.join(out), pt

def build():
    rnd=random.Random(3); sunx,suny,sr=1150,598,160
    D=(-.88,-.47); main,ptf=ship(96,360,1.0,D,False,seed=4)
    refl,_=ship(96,360,1.0,D,True,seed=4)
    far=''.join(f'<g opacity="{o}" filter="url(#fb)">{ship(x,z,s,d_,False,seed=sd,nb=8,nr=3,prec=0)[0]}</g>' for x,z,s,d_,o,sd in [(-1300,2300,.9,(.99,-.1),.85,8),(1750,2900,1.1,(-.99,.12),.8,9),(300,3300,.8,(.97,.2),.7,10)])
    # glints
    gl=[]
    for _ in range(120):
        dy=2+(rnd.random()**2)*262; k=dy/270
        x=sunx+rnd.gauss(0,35+280*k) if rnd.random()<.72 else rnd.uniform(0,1440)
        w=5+70*k*rnd.random(); h=.8+2.4*k; a=(.5*(1-k)+.12)*(1 if abs(x-sunx)<200+260*k else .35)
        gl.append(f'<ellipse cx="{x:.0f}" cy="{H0+dy:.1f}" rx="{w:.1f}" ry="{h:.1f}" fill="#ffc9d6" opacity="{a:.2f}"/>')
    # bow wave and wake in the same projection
    def line(pts,w,o,col='#fff1f4'): return f'<polyline points="'+' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)+f'" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" opacity="{o}"/>'
    bow=[ptf(u,23.5+(u-120)*.0,0) for u in (60,90,120,150,168)]
    wake1=[ptf(-185-k*22,24+k*4.2,0) for k in range(0,9)]; wake2=[ptf(-185-k*22,-24-k*4.2,0) for k in range(0,9)]
    foam=f'<g filter="url(#fo)">{line(bow,2.4,.42)}{line(wake1,7,.13,"#ffc9d6")}{line(wake2,7,.1,"#ffc9d6")}<ellipse cx="{ptf(176,10,0)[0]:.0f}" cy="{ptf(176,10,0)[1]:.0f}" rx="46" ry="5" fill="#fff1f4" opacity=".7"/></g>'
    bok=''.join(f'<circle cx="{rnd.uniform(40,1400):.0f}" cy="{rnd.uniform(800,930):.0f}" r="{rnd.uniform(18,52):.0f}" fill="#ff7a9e" opacity="{rnd.uniform(.05,.16):.2f}"/>' for _ in range(9))
    back=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" width="1440" height="900" aria-hidden="true"><defs>
<clipPath id="above"><rect x="0" y="476" width="1440" height="{H0-476}"/></clipPath><clipPath id="below"><rect x="0" y="{H0}" width="1440" height="{900-H0}"/></clipPath>
<radialGradient id="sg" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff1f4"/><stop offset=".3" stop-color="#ffc9d6"/><stop offset=".55" stop-color="#ff7a9e"/><stop offset=".8" stop-color="#f0306a" stop-opacity=".6"/><stop offset="1" stop-color="#f0306a" stop-opacity="0"/></radialGradient>
<radialGradient id="gp" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffc9d6" stop-opacity=".75"/><stop offset=".5" stop-color="#ff7a9e" stop-opacity=".3"/><stop offset="1" stop-color="#f0306a" stop-opacity="0"/></radialGradient>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d070d"/><stop offset=".55" stop-color="#340e22"/><stop offset="1" stop-color="#7a1c40"/></linearGradient><linearGradient id="hzb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc9d6" stop-opacity="0"/><stop offset=".5" stop-color="#ffc9d6" stop-opacity=".2"/><stop offset="1" stop-color="#ffc9d6" stop-opacity="0"/></linearGradient><linearGradient id="wt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a1c40"/><stop offset=".3" stop-color="#40102a"/><stop offset="1" stop-color="#12040a"/></linearGradient>
<pattern id="ht" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="2" fill="#1d070d"/></pattern>
<radialGradient id="hm" cx=".5" cy=".5" r=".5"><stop offset=".45" stop-color="#000"/><stop offset=".72" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient><mask id="hmk"><rect width="1440" height="900" fill="#000"/><circle cx="{sunx}" cy="{suny}" r="{sr*1.45}" fill="url(#hm)"/></mask>
<filter id="fb"><feGaussianBlur stdDeviation=".9"/></filter><filter id="fo"><feGaussianBlur stdDeviation="3 1.4"/></filter><filter id="rf"><feGaussianBlur stdDeviation="1.2 3"/></filter><filter id="sr"><feGaussianBlur stdDeviation="0 7"/></filter><filter id="bk"><feGaussianBlur stdDeviation="7"/></filter>
<linearGradient id="rfm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient><mask id="rm"><rect x="0" y="{H0}" width="1440" height="{900-H0}" fill="url(#rfm)"/></mask></defs>
<rect x="0" y="476" width="1440" height="{H0-476}" fill="url(#sky)"/>
<g clip-path="url(#above)"><circle cx="{sunx}" cy="{suny}" r="{sr*1.45}" fill="url(#sg)"/><circle cx="{sunx}" cy="{suny}" r="{sr*1.45}" fill="url(#ht)" mask="url(#hmk)" opacity=".9"/></g>
<ellipse cx="{sunx}" cy="{H0}" rx="640" ry="30" fill="#ff7a9e" opacity=".42" filter="url(#bk)"/>
<g clip-path="url(#below)"><rect x="0" y="{H0}" width="1440" height="{900-H0}" fill="url(#wt)"/><g mask="url(#rm)"><ellipse cx="{sunx}" cy="{H0+14}" rx="{sr*1.1:.0f}" ry="{sr*1.7:.0f}" fill="url(#sg)" opacity=".55" filter="url(#sr)"/></g><ellipse cx="{sunx}" cy="{H0+130}" rx="170" ry="300" fill="url(#gp)"/>{''.join(gl)}</g>
{far}<rect x="0" y="{H0-16}" width="1440" height="32" fill="url(#hzb)" filter="url(#fo)"/>
</svg>'''
    front=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1440 900" width="1440" height="900"><defs><filter id="fo"><feGaussianBlur stdDeviation="3 1.4"/></filter><filter id="rf"><feGaussianBlur stdDeviation="1.2 3"/></filter><filter id="bk"><feGaussianBlur stdDeviation="7"/></filter><linearGradient id="rfm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient><mask id="rm"><rect x="0" y="{H0}" width="1440" height="{900-H0}" fill="url(#rfm)"/></mask></defs><g class="sg"><g mask="url(#rm)" opacity=".42" filter="url(#rf)">{refl}</g>{main}{foam}</g><g filter="url(#bk)">{bok}</g></svg>'''
    return back,front
if __name__=='__main__':
    b,fr=build(); open('back.svg','w').write(b); open('front.svg','w').write(fr)
