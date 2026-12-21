"""Build frontend/assets/chart-land.svg from Natural Earth (world-atlas 110m, public domain) as a Mercator chart.
Usage: python tools/build_chart.py path/to/land-110m.json"""
import json, math, sys
W, LAT_MAX, LAT_MIN = 1000, 80, -58
def my(lat): return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * W / (2 * math.pi)
TOP, H = my(LAT_MAX), my(LAT_MAX) - my(LAT_MIN)
def project(lon, lat):
    lat = max(LAT_MIN, min(LAT_MAX, lat)); return (lon + 180) * W / 360, TOP - my(lat)
topo = json.load(open(sys.argv[1])); sx, sy = topo['transform']['scale']; tx, ty = topo['transform']['translate']
arcs = []
for arc in topo['arcs']:
    x = y = 0; pts = []
    for dx, dy in arc: x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
    arcs.append(pts)
def ring(indices):
    pts = []
    for i in indices:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts += a if not pts else a[1:]
    return pts
def split_antimeridian(pts):
    """Cut a lon/lat ring wherever it jumps across +-180 and close each piece along the map edge."""
    pieces, cur = [], [pts[0]]
    for p, q in zip(pts, pts[1:]):
        if abs(q[0] - p[0]) > 180:
            edge = 180 if p[0] > 0 else -180; qu = q[0] + (360 if p[0] > 0 else -360)
            lat = p[1] if qu == p[0] else p[1] + (q[1] - p[1]) * (edge - p[0]) / (qu - p[0])
            cur.append((edge, lat)); pieces.append(cur); cur = [(-edge, lat)]
        cur.append(q)
    pieces.append(cur)
    if len(pieces) > 1: pieces = [pieces[-1] + pieces[0][1:]] + pieces[1:-1]   # ring closure joins last piece to first
    return pieces
d = []
def add(geom):
    polys = geom['arcs'] if geom['type'] == 'MultiPolygon' else [geom['arcs']] if geom['type'] == 'Polygon' else []
    for poly in polys:
        for r in poly[:1]:
            pts = ring(r)
            if sum(p[1] for p in pts) / len(pts) < -60: continue   # skip Antarctica
            for piece in split_antimeridian(pts):
                d.append('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in (project(*p) for p in piece)) + 'Z')
obj = topo['objects']['land']
for g in (obj['geometries'] if obj['type'] == 'GeometryCollection' else [obj]): add(g)
open('frontend/assets/chart-land.svg', 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H:.1f}"><path d="{"".join(d)}" fill="#3a1126" stroke="#9a2a58" stroke-width=".6" stroke-linejoin="round"/></svg>')
print('H =', round(H, 1), 'bytes', sum(map(len, d)))
