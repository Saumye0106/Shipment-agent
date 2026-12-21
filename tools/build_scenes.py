"""Rebuild the 3D harbour scenes: frontend/assets/scene-back.svg, scene-front.svg and bg-*.svg.
A container ship is modelled in 3D, projected with a perspective camera and written as SVG polygons.
Run from the repo root: python tools/build_scenes.py"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import scene_gen as gen, scene_backdrops as bd

A = Path(__file__).resolve().parents[1] / 'frontend' / 'assets'
STYLE = '<style>.sg{animation:pass 12s ease-in-out infinite alternate}@keyframes pass{from{transform:translateX(-22px)}to{transform:translateX(22px)}}@media (prefers-reduced-motion:reduce){.sg{animation:none}}</style>'


def standalone(svg, extra=''):
    """Layers are loaded with <img>, so drop aria-hidden from the root and optionally embed CSS."""
    return re.sub(r'(<svg [^>]*>)', lambda m: m.group(1).replace(' aria-hidden="true"', '') + extra, svg, count=1)


gen.H0 = 630
back, front = gen.build()
(A / 'scene-back.svg').write_text(standalone(back)); (A / 'scene-front.svg').write_text(standalone(front, STYLE))
D = [(.99, -.1), (-.99, .12), (.97, .2), (-.98, -.15), (.96, .1), (-.97, .08), (.99, .15)]
pages = {
    'planner': bd.backdrop('p', 980, 236, (1180, 224, 120), [(-1500, 2300, .9, D[0], .8, 8), (1700, 2900, 1.1, D[1], .75, 9), (200, 3300, .8, D[2], .65, 10), (900, 2600, .9, D[3], .7, 11)], seed=2, glow=.8),
    'compare': bd.backdrop('c', 980, 250, (1310, 240, 110), [(1600, 2600, 1.0, D[1], .7, 12), (-200, 3300, .8, D[4], .6, 13)], main=(-230, 1150, 1.0, (-.97, .1), 14), seed=5, glow=.9),
    'archive': bd.backdrop('a', 960, 236, (1345, 226, 80), [(-1700, 2400, .9, D[0], .8, 21), (-800, 3000, .9, D[2], .7, 22), (-100, 2200, .8, D[4], .8, 23), (600, 3200, 1.0, D[5], .65, 24), (1300, 2500, .9, D[1], .8, 25), (2000, 3000, 1.0, D[3], .7, 26), (2600, 2700, .8, D[6], .7, 27)], seed=7, glow=.7)}
for name, svg in pages.items(): (A / f'bg-{name}.svg').write_text(standalone(svg))
print('scenes written:', sorted(p.name for p in A.glob('*.svg')))
