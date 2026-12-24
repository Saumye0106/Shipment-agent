"""Static catalog: places and transport-mode physics. Illustrative values, not carrier data."""
from collections import namedtuple

Place = namedtuple('Place', 'lat lon country port region')

# name: (lat, lon, ISO country, has seaport, road region or None)
_ROWS = {
    # ---- Middle East / Gulf ----
    'dubai': (25.2, 55.27, 'AE', 1, 'gulf'), 'riyadh': (24.71, 46.68, 'SA', 0, 'gulf'),
    'jeddah': (21.49, 39.19, 'SA', 1, 'gulf'), 'muscat': (23.59, 58.59, 'OM', 1, 'gulf'),
    # ---- Europe ----
    'rotterdam': (51.92, 4.48, 'NL', 1, 'europe'), 'amsterdam': (52.37, 4.9, 'NL', 0, 'europe'),
    'antwerp': (51.22, 4.4, 'BE', 1, 'europe'), 'hamburg': (53.55, 9.99, 'DE', 1, 'europe'),
    'paris': (48.86, 2.35, 'FR', 0, 'europe'), 'lyon': (45.75, 4.83, 'FR', 0, 'europe'),
    'berlin': (52.52, 13.4, 'DE', 0, 'europe'), 'frankfurt': (50.11, 8.68, 'DE', 0, 'europe'),
    'madrid': (40.42, -3.7, 'ES', 0, 'europe'), 'barcelona': (41.39, 2.17, 'ES', 1, 'europe'),
    'milan': (45.46, 9.19, 'IT', 0, 'europe'), 'genoa': (44.41, 8.93, 'IT', 1, 'europe'),
    'vienna': (48.21, 16.37, 'AT', 0, 'europe'), 'warsaw': (52.23, 21.01, 'PL', 0, 'europe'),
    'istanbul': (41.01, 28.98, 'TR', 1, 'europe'),
    'london': (51.51, -0.13, 'GB', 1, None),
    # ---- South Asia ----
    'mumbai': (19.08, 72.88, 'IN', 1, 'south_asia'), 'delhi': (28.61, 77.21, 'IN', 0, 'south_asia'),
    'chennai': (13.08, 80.27, 'IN', 1, 'south_asia'), 'bengaluru': (12.97, 77.59, 'IN', 0, 'south_asia'),
    'kolkata': (22.57, 88.36, 'IN', 1, 'south_asia'), 'colombo': (6.93, 79.86, 'LK', 1, None),
    # ---- SE Asia ----
    'singapore': (1.35, 103.82, 'SG', 1, None),
    'bangkok': (13.75, 100.52, 'TH', 1, None), 'jakarta': (-6.21, 106.85, 'ID', 1, None),
    'ho chi minh': (10.82, 106.63, 'VN', 1, None),
    # ---- East Asia ----
    'shanghai': (31.23, 121.47, 'CN', 1, 'china'), 'beijing': (39.9, 116.41, 'CN', 0, 'china'),
    'shenzhen': (22.54, 114.06, 'CN', 1, 'china'), 'hong kong': (22.32, 114.17, 'HK', 1, None),
    'tokyo': (35.68, 139.69, 'JP', 1, None), 'busan': (35.18, 129.08, 'KR', 1, None),
    # ---- Oceania ----
    'sydney': (-33.87, 151.21, 'AU', 1, None),
    # ---- North America ----
    'new york': (40.71, -74.01, 'US', 1, 'north_america'), 'chicago': (41.88, -87.63, 'US', 0, 'north_america'),
    'houston': (29.76, -95.37, 'US', 1, 'north_america'), 'los angeles': (34.05, -118.24, 'US', 1, 'north_america'),
    'miami': (25.77, -80.19, 'US', 1, 'north_america'),
    'toronto': (43.65, -79.38, 'CA', 0, 'north_america'), 'montreal': (45.51, -73.55, 'CA', 0, 'north_america'),
    # ---- South America ----
    'santos': (-23.96, -46.33, 'BR', 1, None), 'buenos aires': (-34.61, -58.38, 'AR', 1, None),
    'lima': (-12.05, -77.04, 'PE', 1, None),
    # ---- Africa ----
    'durban': (-29.86, 31.02, 'ZA', 1, None), 'mombasa': (-4.04, 39.67, 'KE', 1, None),
    'lagos': (6.52, 3.38, 'NG', 1, None), 'nairobi': (-1.29, 36.82, 'KE', 0, None),
}
CITIES = {n: Place(r[0], r[1], r[2], bool(r[3]), r[4]) for n, r in _ROWS.items()}

# factor: route/great-circle multiplier; daily_km: distance covered per day; buffer: handling days;
# rate: USD per kg-km; fee: flat handling USD; capacity: demonstration limit kg; co2: kg CO2e per tonne-km
MODES = {
    'air':       dict(factor=1.15, daily_km=18000, buffer=2, rate=.00065,  fee=450, capacity=20000,  co2=.6),
    'sea':       dict(factor=1.65, daily_km=672,   buffer=5, rate=.000055, fee=380, capacity=100000, co2=.016),
    'road':      dict(factor=1.3,  daily_km=500,   buffer=1, rate=.00025,  fee=200, capacity=24000,  co2=.1),
    'intermodal':dict(factor=1.4,  daily_km=550,   buffer=6, rate=.00008,  fee=580, capacity=100000, co2=.05),
}
