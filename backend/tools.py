"""Agent tools: pricing, weather, congestion.

Every tool works offline from deterministic models and labels its `source`.
Weather can optionally use Open-Meteo (free, no key, CC BY 4.0, non-commercial):
set SHIPMENT_LIVE=1. Any network failure falls back to the offline model.
"""
import json, os, time, zlib, urllib.parse, urllib.request
from decimal import Decimal as D, ROUND_HALF_UP
from .catalog import CITIES, MODES

LEVELS = ('low', 'medium', 'high')
OFFLINE_WEATHER = 'seasonal model (offline)'
OFFLINE_CONGESTION = 'seeded congestion model (offline)'
OFFLINE_PRICING = 'rate model (offline)'


def money(x):
    return float(D(str(x)).quantize(D('.01'), rounding=ROUND_HALF_UP))


def worst(*levels):
    return max(levels, key=LEVELS.index)


# ---- pricing ---------------------------------------------------------------
FUEL = {'air': .08, 'sea': .05, 'road': .06}


def pricing_tool(a, b, mode, chargeable_kg, route_km, month):
    spec = MODES[mode]
    lane = .92 + (zlib.crc32(('|'.join(sorted((a, b))) + mode).encode()) % 17) / 100  # symmetric, .92-1.08
    season, notes = 1.0, []
    if mode in ('air', 'sea') and month in (9, 10, 11):
        season = 1.12; notes.append('peak season +12%')
    if mode == 'sea' and month in (1, 2):
        season = 1.06; notes.append('Lunar New Year congestion +6%')
    freight = money(D(str(chargeable_kg)) * D(str(spec['rate'])) * D(route_km) * D(str(lane)) * D(str(season)))
    parts = {'freight': freight,
             'fuel_surcharge': money(D(str(freight)) * D(str(FUEL[mode]))),
             'handling': money(spec['fee']),
             'insurance_allowance': money(D(str(freight)) * D('.02'))}
    return {'cost_breakdown': parts, 'total_usd': money(sum(D(str(v)) for v in parts.values())),
            'lane_factor': round(lane, 3), 'notes': notes, 'source': OFFLINE_PRICING}


# ---- weather ---------------------------------------------------------------
# (name, lat range, lon range, months, {mode: level})
HAZARDS = [
    ('Indian Ocean monsoon', (5, 25), (60, 100), (6, 7, 8, 9), {'sea': 'high', 'air': 'medium', 'road': 'medium'}),
    ('West Pacific typhoon season', (10, 36), (100, 150), (7, 8, 9, 10), {'sea': 'high', 'air': 'medium'}),
    ('Atlantic hurricane season', (10, 36), (-100, -60), (8, 9, 10), {'sea': 'high', 'air': 'medium'}),
    ('North Atlantic winter storms', (40, 62), (-80, 15), (11, 12, 1, 2), {'sea': 'medium', 'road': 'medium'}),
    ('Winter snow and ice', (45, 60), (-110, 40), (12, 1, 2), {'road': 'medium', 'air': 'medium'}),
]


def seasonal_weather(city, mode, month):
    p = CITIES[city]; level, why = 'low', []
    for name, (la0, la1), (lo0, lo1), months, impact in HAZARDS:
        if la0 <= p.lat <= la1 and lo0 <= p.lon <= lo1 and month in months and mode in impact:
            level = worst(level, impact[mode]); why.append(f'{name} near {city.title()}')
    return level, why


def classify_live(mode, forecast, marine=None):
    """Pure function: Open-Meteo daily payloads -> (level, reasons)."""
    def peak(payload, key):
        vals = [v for v in ((payload or {}).get('daily', {}).get(key) or []) if v is not None]
        return max(vals) if vals else None
    gust, rain, wave = peak(forecast, 'wind_gusts_10m_max'), peak(forecast, 'precipitation_sum'), peak(marine, 'wave_height_max')
    level, why = 'low', []
    def rule(value, med, high, label, unit):
        nonlocal level
        if value is None: return
        if value >= high: level = worst(level, 'high'); why.append(f'{label} {value:g}{unit}')
        elif value >= med: level = worst(level, 'medium'); why.append(f'{label} {value:g}{unit}')
    if mode == 'air': rule(gust, 50, 70, 'gusts', ' km/h')
    elif mode == 'road': rule(rain, 25, 50, 'rain', ' mm/day'); rule(gust, 60, 80, 'gusts', ' km/h')
    else: rule(wave, 2.5, 4, 'waves', ' m'); rule(gust, 55, 75, 'gusts', ' km/h')
    return level, why


class Toolbox:
    """Bundle of tools. `live` enables Open-Meteo weather; `fetch` is injectable for tests."""
    TTL = 3600
    COOL_DOWN = 300

    def __init__(self, live=None, fetch=None):
        self.live = os.environ.get('SHIPMENT_LIVE') == '1' if live is None else live
        self._fetch = fetch or self._http_json
        self._cache = {}
        self._down_until = 0.0        # circuit breaker: after one failed fetch, stay offline for COOL_DOWN seconds

    @staticmethod
    def _http_json(url):
        req = urllib.request.Request(url, headers={'User-Agent': 'shipment-agent/3.0'})
        with urllib.request.urlopen(req, timeout=4) as r:
            return json.load(r)

    def _cached(self, url):
        hit = self._cache.get(url)
        if hit and time.time() - hit[0] < self.TTL: return hit[1]
        data = self._fetch(url); self._cache[url] = (time.time(), data); return data

    def _live_point(self, city, mode):
        p = CITIES[city]; q = urllib.parse.urlencode({'latitude': p.lat, 'longitude': p.lon, 'forecast_days': 7})
        forecast = self._cached('https://api.open-meteo.com/v1/forecast?' + q + '&daily=wind_gusts_10m_max,precipitation_sum&timezone=auto')
        marine = None
        if mode == 'sea' and p.port:
            try: marine = self._cached('https://marine-api.open-meteo.com/v1/marine?' + q + '&daily=wave_height_max')
            except Exception: marine = None
        return classify_live(mode, forecast, marine)

    def weather(self, a, b, mode, month):
        level, why, source = 'low', [], OFFLINE_WEATHER
        if self.live and time.time() < self._down_until: source = OFFLINE_WEATHER + ' (live fetch failed)'
        elif self.live:
            try:
                results = [self._live_point(c, mode) for c in (a, b)]
                for lv, w in results: level = worst(level, lv); why += w
                return {'level': level, 'reasons': why or ['no hazards in 7-day forecast'], 'source': 'Open-Meteo live 7-day forecast'}
            except Exception:
                self._down_until = time.time() + self.COOL_DOWN
                source = OFFLINE_WEATHER + ' (live fetch failed)'; level, why = 'low', []
        for c in (a, b):
            lv, w = seasonal_weather(c, mode, month); level = worst(level, lv); why += w
        return {'level': level, 'reasons': why or ['no seasonal hazards modeled'], 'source': source}

    @staticmethod
    def congestion(a, b, mode, month):
        base = {'rotterdam': 1.2, 'shanghai': 2.0, 'singapore': .8, 'los angeles': 2.2, 'new york': 1.4, 'hamburg': 1.1,
                'mumbai': 1.6, 'chennai': 1.3, 'dubai': .7, 'antwerp': 1.2, 'busan': .9, 'shenzhen': 1.8, 'durban': 1.7, 'lagos': 3.0, 'mombasa': 2.2}
        peak = 1.4 if month in (9, 10, 11) else 1.0
        if mode == 'sea':
            days = sum(base.get(c, 1.0) for c in (a, b)) * peak; why = 'port dwell at both ports'
        elif mode == 'air':
            days = .4; why = 'airport handling queue'
        else:
            days = .5 if CITIES[a].country != CITIES[b].country else 0; why = 'border crossing' if days else 'no border crossing'
        return {'delay_days': round(days, 1), 'reason': why, 'source': OFFLINE_CONGESTION}


WEATHER_DELAY = {'sea': {'medium': 1.0, 'high': 2.0}, 'road': {'medium': .5, 'high': 1.0}, 'air': {'medium': .2, 'high': .5}}
