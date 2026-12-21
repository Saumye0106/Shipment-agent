import random, scene_gen as gen
from scene_gen import ship, hexrgb, mix, css
def backdrop(pid,H,hz,sun,ships,main=None,hzcol='#4a1230',glow=1.0,seed=1,W=1440):
    gen.H0=hz; rnd=random.Random(seed); sx,sy,sr=sun if sun else (W/2,hz-40,0)
    wt=css(mix(hexrgb(hzcol),hexrgb('#1d070d'),.55))
    far=''.join(f'<g opacity="{o}" filter="url(#{pid}fb)">{ship(x,z,s,d_,False,seed=sd,nb=6,nr=2,prec=0)[0]}</g>' for x,z,s,d_,o,sd in ships)
    mn=''
    if main:
        x,z,s,d_,sd=main; mn=f'<g filter="url(#{pid}fb)">{ship(x,z,s,d_,False,seed=sd,nb=11,nr=4,prec=0)[0]}</g>'
    gl=[]
    for _ in range(90):
        dy=2+(rnd.random()**1.8)*min(300,H-hz-2); k=dy/300
        x=sx+rnd.gauss(0,30+260*k) if (sun and rnd.random()<.75) else rnd.uniform(0,W)
        w=5+60*k*rnd.random(); h_=.8+2.2*k; a=(.5*(1-k)+.1)*glow*(1 if sun and abs(x-sx)<180+240*k else .3)
        gl.append(f'<ellipse cx="{x:.0f}" cy="{hz+dy:.1f}" rx="{w:.1f}" ry="{h_:.1f}" fill="#ffc9d6" opacity="{a:.2f}"/>')
    sunsvg=''
    if sun:
        sunsvg=(f'<g clip-path="url(#{pid}ab)"><circle cx="{sx}" cy="{sy}" r="{sr*1.45}" fill="url(#{pid}sg)"/><circle cx="{sx}" cy="{sy}" r="{sr*1.45}" fill="url(#{pid}ht)" mask="url(#{pid}hk)" opacity=".85"/></g>'
                f'<g clip-path="url(#{pid}bl)"><g mask="url(#{pid}rm)"><ellipse cx="{sx}" cy="{hz+12}" rx="{sr*1.1:.0f}" ry="{sr*1.7:.0f}" fill="url(#{pid}sg)" opacity=".5" filter="url(#{pid}sr)"/></g></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" aria-hidden="true"><defs>
<clipPath id="{pid}ab"><rect x="0" y="0" width="{W}" height="{hz}"/></clipPath><clipPath id="{pid}bl"><rect x="0" y="{hz}" width="{W}" height="{H-hz}"/></clipPath>
<linearGradient id="{pid}sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d070d"/><stop offset=".7" stop-color="#2a0b17"/><stop offset="1" stop-color="{hzcol}"/></linearGradient>
<linearGradient id="{pid}wt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{hzcol}"/><stop offset=".16" stop-color="{wt}"/><stop offset=".5" stop-color="#1d070d"/><stop offset="1" stop-color="#12040a"/></linearGradient>
<linearGradient id="{pid}hb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffc9d6" stop-opacity="0"/><stop offset=".5" stop-color="#ffc9d6" stop-opacity=".15"/><stop offset="1" stop-color="#ffc9d6" stop-opacity="0"/></linearGradient>
<radialGradient id="{pid}sg"><stop offset="0" stop-color="#fff1f4"/><stop offset=".3" stop-color="#ffc9d6"/><stop offset=".55" stop-color="#ff7a9e"/><stop offset=".8" stop-color="#f0306a" stop-opacity=".6"/><stop offset="1" stop-color="#f0306a" stop-opacity="0"/></radialGradient>
<pattern id="{pid}ht" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="4.5" cy="4.5" r="2" fill="#1d070d"/></pattern>
<radialGradient id="{pid}hm"><stop offset=".45" stop-color="#000"/><stop offset=".72" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient><mask id="{pid}hk"><rect width="{W}" height="{H}" fill="#000"/><circle cx="{sx}" cy="{sy}" r="{sr*1.45}" fill="url(#{pid}hm)"/></mask>
<linearGradient id="{pid}rf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient><mask id="{pid}rm"><rect x="0" y="{hz}" width="{W}" height="{min(H-hz,420)}" fill="url(#{pid}rf)"/></mask>
<filter id="{pid}fb"><feGaussianBlur stdDeviation=".9"/></filter><filter id="{pid}sr"><feGaussianBlur stdDeviation="0 7"/></filter><filter id="{pid}bk"><feGaussianBlur stdDeviation="12"/></filter><filter id="{pid}h3"><feGaussianBlur stdDeviation="3"/></filter></defs>
<rect x="0" y="0" width="{W}" height="{hz}" fill="url(#{pid}sk)"/>{sunsvg}
<ellipse cx="{sx}" cy="{hz}" rx="620" ry="28" fill="#ff7a9e" opacity="{.28*glow:.2f}" filter="url(#{pid}bk)"/>
<rect x="0" y="{hz}" width="{W}" height="{H-hz}" fill="url(#{pid}wt)"/>
<ellipse cx="{sx}" cy="{hz+120}" rx="170" ry="280" fill="url(#{pid}sg)" opacity="{.16*glow:.2f}"/>{''.join(gl)}
{far}{mn}<rect x="0" y="{hz-15}" width="{W}" height="30" fill="url(#{pid}hb)" filter="url(#{pid}h3)"/></svg>'''
