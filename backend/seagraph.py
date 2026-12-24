"""Simplified maritime network: ports attach to ocean waypoints; Dijkstra gives a sea route.
Waypoints are coarse (lat, lon) points in open water and canals, so distances are planning estimates, typically within about 10% of published sea distances."""
import heapq
from math import radians, sin, cos, asin, sqrt

HUBS = {
 'gulf_in': (26.8, 52.0), 'hormuz': (26.4, 56.6), 'gulf_oman': (24.5, 58.5), 'oman_e': (22.0, 60.5), 'oman_s': (16.5, 56.0), 'arabian': (15.0, 62.0), 'aden': (12.3, 47.5), 'somali': (8.0, 52.0),
 'bab': (12.6, 43.3), 'red_s': (20.0, 38.5), 'red_n': (27.5, 34.0), 'suez_g': (28.6, 33.0), 'suez': (29.9, 32.55), 'port_said': (31.3, 32.35), 'jeddah_off': (21.3, 38.8),
 'med_e': (33.0, 29.0), 'rhodes': (35.8, 28.0), 'aegean': (37.0, 25.0), 'dardanelles': (40.0, 26.2), 'marmara': (40.8, 28.5), 'crete_s': (34.2, 24.5),
 'med_c': (36.2, 12.5), 'alger': (37.8, 5.0), 'alboran': (36.0, -3.0), 'gibraltar': (35.95, -5.7), 'st_vincent': (36.8, -9.8), 'canary': (28.0, -16.0),
 'biscay': (46.0, -8.0), 'ushant': (48.5, -5.5), 'dover': (51.0, 1.5), 'north_sea': (53.0, 3.2), 'elbe': (54.3, 7.0), 'thames': (51.5, 1.6),
 'atl_mid': (46.0, -35.0), 'ny_off': (40.2, -73.5), 'bahamas_n': (28.0, -78.0), 'florida_str': (24.2, -81.0), 'gulf_mex': (25.0, -88.0), 'houston_off': (28.5, -94.0),
 'carib': (16.0, -68.0), 'panama_e': (9.6, -79.8), 'panama_w': (8.4, -79.5), 'mex_w': (13.5, -100.0), 'cabo': (21.0, -111.0), 'baja_w': (28.0, -117.0), 'la_off': (32.8, -118.8),
 'wafrica': (5.0, -14.0), 'guinea': (4.0, 3.4), 'angola': (-12.0, 10.0), 'cape_w': (-34.5, 16.0), 'cape_s': (-35.5, 20.0), 'agulhas': (-34.0, 27.0), 'dur_off': (-30.5, 32.0),
 'moz': (-20.0, 41.0), 'ea_off': (-4.5, 41.5), 'sa_mid': (-25.0, -15.0), 'santos_off': (-25.5, -45.0), 'brazil_ne': (-5.0, -34.0),
 'pac_e': (38.0, -140.0), 'pac_mid': (45.0, -175.0), 'pac_w': (42.0, 165.0), 'tokyo_off': (34.5, 140.5), 'shikoku_s': (32.0, 135.0), 'kyushu_s': (31.0, 130.0),
 'busan_off': (34.5, 129.5), 'ecs': (29.5, 125.0), 'shanghai_off': (31.0, 122.5), 'tw_str': (25.0, 120.0), 'hk_off': (21.8, 114.3), 'scs': (12.0, 113.0), 'natuna': (5.0, 108.5),
 'singapore_off': (1.2, 104.0), 'malacca_e': (2.2, 102.2), 'malacca_m': (4.5, 99.0), 'malacca_w': (6.0, 96.0),
 'sri': (5.5, 80.8), 'sri_e': (7.0, 82.5), 'colombo_off': (6.9, 79.5), 'comorin': (7.0, 77.5), 'india_w': (18.5, 70.5), 'mumbai_off': (18.8, 71.5),
 'chennai_off': (13.0, 81.0), 'bay_mid': (12.0, 87.0), 'kolkata_off': (20.5, 88.5),
 'sydney_off': (-34.0, 152.0), 'coral': (-20.0, 154.0), 'torres': (-10.5, 142.5), 'arafura': (-9.0, 130.0), 'banda': (-7.0, 120.0), 'java_sea': (-5.0, 112.0), 'karimata': (-2.5, 108.5),
}
EDGES = '''gulf_in-hormuz hormuz-gulf_oman gulf_oman-oman_e oman_e-oman_s oman_s-aden oman_s-arabian gulf_oman-arabian aden-bab bab-red_s red_s-red_n red_n-suez_g suez_g-suez suez-port_said red_s-jeddah_off
port_said-med_e med_e-rhodes rhodes-aegean aegean-dardanelles dardanelles-marmara med_e-crete_s crete_s-med_c med_c-alger alger-alboran alboran-gibraltar gibraltar-st_vincent
st_vincent-biscay biscay-ushant ushant-dover dover-north_sea north_sea-elbe dover-thames ushant-atl_mid atl_mid-ny_off atl_mid-bahamas_n ny_off-bahamas_n bahamas_n-florida_str
florida_str-gulf_mex gulf_mex-houston_off bahamas_n-carib florida_str-carib carib-panama_e panama_e-panama_w panama_w-mex_w mex_w-cabo cabo-baja_w baja_w-la_off
st_vincent-canary canary-wafrica canary-bahamas_n wafrica-guinea guinea-angola angola-cape_w cape_w-cape_s cape_s-agulhas agulhas-dur_off dur_off-moz moz-ea_off ea_off-somali somali-aden
cape_w-sa_mid sa_mid-santos_off santos_off-brazil_ne brazil_ne-carib brazil_ne-wafrica sa_mid-angola
la_off-pac_e pac_e-pac_mid pac_mid-pac_w pac_w-tokyo_off tokyo_off-shikoku_s shikoku_s-kyushu_s kyushu_s-busan_off kyushu_s-ecs ecs-shanghai_off ecs-tw_str tw_str-hk_off hk_off-scs scs-natuna
natuna-singapore_off singapore_off-malacca_e malacca_e-malacca_m malacca_m-malacca_w malacca_w-sri sri-colombo_off sri-comorin colombo_off-comorin comorin-india_w india_w-mumbai_off
india_w-arabian comorin-arabian sri-arabian sri-sri_e sri_e-chennai_off chennai_off-bay_mid bay_mid-kolkata_off bay_mid-malacca_w malacca_w-sri_e
singapore_off-karimata karimata-java_sea java_sea-banda banda-arafura arafura-torres torres-coral coral-sydney_off pac_w-shikoku_s'''.split()
PORT_HUB = {'dubai': 'gulf_in', 'jeddah': 'jeddah_off', 'muscat': 'gulf_oman',
            'rotterdam': 'north_sea', 'antwerp': 'north_sea', 'hamburg': 'elbe',
            'barcelona': 'alboran', 'genoa': 'med_c',
            'london': 'thames', 'istanbul': 'marmara',
            'mumbai': 'mumbai_off', 'chennai': 'chennai_off', 'kolkata': 'kolkata_off', 'colombo': 'colombo_off',
            'singapore': 'singapore_off',
            'bangkok': 'singapore_off', 'jakarta': 'karimata', 'ho chi minh': 'natuna',
            'shanghai': 'shanghai_off', 'shenzhen': 'hk_off', 'hong kong': 'hk_off',
            'tokyo': 'tokyo_off', 'busan': 'busan_off', 'sydney': 'sydney_off',
            'new york': 'ny_off', 'houston': 'houston_off', 'los angeles': 'la_off', 'miami': 'florida_str',
            'santos': 'santos_off', 'buenos aires': 'santos_off', 'lima': 'mex_w',
            'durban': 'dur_off', 'mombasa': 'ea_off', 'lagos': 'guinea'}
ALLOWANCE = 1.0


def _km(p, q):
    lat, lon, lat2, lon2 = map(radians, (*p, *q))
    h = sin((lat2 - lat) / 2) ** 2 + cos(lat) * cos(lat2) * sin((lon2 - lon) / 2) ** 2
    return 6371 * 2 * asin(sqrt(min(1, h)))


GRAPH = {h: {} for h in HUBS}
for e in EDGES:
    a, b = e.split('-'); d = _km(HUBS[a], HUBS[b]); GRAPH[a][b] = d; GRAPH[b][a] = d

# Validate at import time: a misspelled hub in EDGES would silently disconnect routes.
assert all(a in HUBS and b in HUBS for e in EDGES for a, b in [e.split('-')]), \
    "seagraph: EDGES references an unknown hub — check for typos"


def sea_route(origin, destination, coords):
    """Return (km, [(lat, lon), ...]) between two port cities, or None if either has no sea access.
    `coords` maps city -> (lat, lon)."""
    if origin not in PORT_HUB or destination not in PORT_HUB: return None
    src, dst = PORT_HUB[origin], PORT_HUB[destination]
    dist, prev, heap = {src: 0.0}, {}, [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == dst: break
        if d > dist[u]: continue
        for v, w in GRAPH[u].items():
            if d + w < dist.get(v, 1e18): dist[v] = d + w; prev[v] = u; heapq.heappush(heap, (d + w, v))
    if dst not in dist: return None
    hubs = [dst]
    while hubs[-1] != src: hubs.append(prev[hubs[-1]])
    path = [coords[origin]] + [HUBS[h] for h in reversed(hubs)] + [coords[destination]]
    total = sum(_km(p, q) for p, q in zip(path, path[1:]))
    return round(total * ALLOWANCE), path
