"""Shipment agent: parser + tool-using decision loop. Planning estimates, never carrier quotes."""
import re
from datetime import date
from decimal import Decimal as D
from math import radians, sin, cos, asin, sqrt
from .catalog import CITIES, MODES
from .seagraph import sea_route
from .tools import Toolbox, money, pricing_tool, WEATHER_DELAY

# Initialised once at import time; avoids a lazy-init race in ThreadingHTTPServer.
_DEFAULT_TOOLBOX: Toolbox = Toolbox()

REQUIRED = {'origin': 'origin city', 'destination': 'destination city', 'weight_kg': 'weight (e.g. 500 kg)',
            'budget_usd': 'budget (e.g. $4000)', 'deadline_days': 'deadline (e.g. within 30 days)'}
RISK_PENALTY = {'low': 0, 'medium': .1, 'high': .3}

# Regex compiled once: city-name alternation sorted longest-first so "hong kong" beats "hong".
_CITY_NAMES_RE = re.compile(
    r'\b(?:from\s+)?(' + '|'.join(map(re.escape, sorted(CITIES, key=len, reverse=True))) + r')'
    r'\s*(?:to|→|->)\s*'
    r'(' + '|'.join(map(re.escape, sorted(CITIES, key=len, reverse=True))) + r')\b'
)

# Great-circle distances between every city pair, pre-computed at import time.
def _gc(a, b):
    p, q = CITIES[a], CITIES[b]
    lat, lon, lat2, lon2 = map(radians, (p.lat, p.lon, q.lat, q.lon))
    h = sin((lat2 - lat) / 2) ** 2 + cos(lat) * cos(lat2) * sin((lon2 - lon) / 2) ** 2
    return 6371 * 2 * asin(sqrt(min(1, h)))

_DIST_CACHE: dict[tuple[str, str], float] = {}

def distance(a, b):
    key = (a, b) if a < b else (b, a)
    if key not in _DIST_CACHE:
        _DIST_CACHE[key] = _gc(*key)
    return _DIST_CACHE[key]

COORDS = {n: (p.lat, p.lon) for n, p in CITIES.items()}


def sea_leg(a, b, fallback):
    """Sea distance and drawable path from the built-in maritime network."""
    found = sea_route(a, b, COORDS)
    return (found[0], 'maritime network (Suez, Malacca, Panama, Cape)', [[round(la, 2), round(lo, 2)] for la, lo in found[1]]) if found else (fallback, 'great-circle approximation', None)


def parse(text):
    if not isinstance(text, str) or len(text) > 2000: raise ValueError('Enter a request of at most 2000 characters.')
    text = text.lower()
    lane = _CITY_NAMES_RE.search(text)
    def number(pattern):
        m = re.search(pattern, text); return float(m[1].replace(',', '')) if m else None
    weight = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*(?:kgs?|kilos?|kilograms?)\b')
    if weight is None:
        tonnes = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*(?:tonnes?|tons?)\b'); weight = tonnes * 1000 if tonnes is not None else None
    budget = number(r'(?:\$\s*|usd\s*)(-?\d[\d,]*(?:\.\d+)?)')
    if budget is None: budget = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*(?:usd|dollars?)\b')
    days = number(r'(-?\d+(?:\.\d+)?)[\s-]*days?\b')
    if days is None:
        weeks = number(r'(-?\d+(?:\.\d+)?)[\s-]*weeks?\b'); days = weeks * 7 if weeks is not None else None
    cargo = 'restricted' if re.search(r'\b(?:hazardous|dangerous|lithium|battery|batteries|perishable|refrigerated|cold chain)\b', text) else 'general'
    out = {'origin': lane[1] if lane else '', 'destination': lane[2] if lane else '', 'weight_kg': weight, 'budget_usd': budget,
           'deadline_days': days, 'cargo': cargo, 'volume_m3': None, 'objective': 'cost'}
    missing = [k for k in REQUIRED if out[k] in ('', None)]
    out['missing'] = missing
    out['clarification'] = ('I still need the ' + ', '.join(REQUIRED[k] for k in missing) + '.') if missing else None
    return out


def _gap_text(gap, total, budget, deadline):
    bits = []
    if gap['budget_over_usd']: bits.append(f"raise the budget by ${gap['budget_over_usd']:,.2f} ({gap['budget_over_usd'] / float(budget) * 100:.1f}%)")
    if gap['deadline_over_days']: bits.append(f"extend the deadline by {gap['deadline_over_days']} days")
    return ' and '.join(bits)


def evaluate(data, toolbox=None):
    if not isinstance(data, dict): raise ValueError('Expected a JSON object.')
    if 'raw_query' in data:
        parsed = parse(data['raw_query'])
        if parsed['missing']: raise ValueError(parsed['clarification'])
        data = parsed
    if toolbox is None:
        toolbox = _DEFAULT_TOOLBOX
    a = str(data.get('origin', '')).strip().lower(); b = str(data.get('destination', '')).strip().lower()
    if a not in CITIES or b not in CITIES or a == b: raise ValueError('Select two distinct supported cities.')
    def positive(key, maximum, optional=False):
        x = data.get(key)
        if x is None and optional: return None
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 < x <= maximum: raise ValueError(f'{key} must be positive and at most {maximum}.')
        return D(str(x))
    w = positive('weight_kg', 100000); budget = positive('budget_usd', 100000000)
    deadline = positive('deadline_days', 365); volume = positive('volume_m3', 1000, True)
    cargo = data.get('cargo', 'general'); objective = data.get('objective', 'cost')
    if cargo not in ('general', 'restricted') or objective not in ('cost', 'speed', 'balanced'): raise ValueError('Invalid cargo or objective.')
    month = data.get('ship_month')
    if month is None: month = date.today().month
    if isinstance(month, bool) or not isinstance(month, int) or not 1 <= month <= 12: raise ValueError('ship_month must be 1-12.')

    trace = []
    def step(thought, action, observation):
        trace.append({'step': len(trace) + 1, 'thought': thought, 'action': action, 'observation': observation})
    step('Check the request is complete and uses supported cities.', 'validate_request',
         f'{a.title()} to {b.title()}, {float(w):g} kg, budget ${float(budget):,.2f}, deadline {float(deadline):g} days, month {month}.')

    km = distance(a, b); options = []
    for mode, spec in MODES.items():
        route_km = round(km * spec['factor']); distance_source = 'great-circle approximation'; path = None
        if mode == 'sea': route_km, distance_source, path = sea_leg(a, b, route_km)
        charge = max(w, volume * D('167')) if mode == 'air' and volume else max(w, volume * D('1000')) if mode == 'sea' and volume else w
        blocking = []
        if mode == 'sea' and not (CITIES[a].port and CITIES[b].port): blocking.append('Lane not supported by offline catalog')
        if mode == 'road' and not (CITIES[a].region and CITIES[a].region == CITIES[b].region): blocking.append('Lane not supported by offline catalog')
        if w > spec['capacity'] or (mode == 'air' and charge > spec['capacity']): blocking.append('Exceeds demonstration capacity')
        if cargo != 'general': blocking.append('Special cargo requires manual compliance review')
        if blocking:
            step(f'Is {mode} viable for this lane and cargo?', f'generate_route({mode})', 'Ruled out: ' + '; '.join(blocking))
            options.append({'mode': mode, 'feasible': False, 'blocked': True, 'cost_usd': None, 'eta_days': None, 'violations': blocking}); continue
        step(f'Is {mode} viable for this lane and cargo?', f'generate_route({mode})', f'Viable: about {route_km:,} km ({distance_source}), chargeable {float(charge):g} kg.')
        price = pricing_tool(a, b, mode, float(charge), route_km, month)
        step(f'What would {mode} cost?', f'pricing_tool({mode})', f"${price['total_usd']:,.2f} total ({'; '.join(price['notes']) or 'no seasonal adjustment'}) [{price['source']}]")
        weather = toolbox.weather(a, b, mode, month)
        step(f'Does weather threaten {mode}?', f'weather_tool({mode})', f"{weather['level'].upper()}: {'; '.join(weather['reasons'])} [{weather['source']}]")
        cong = toolbox.congestion(a, b, mode, month)
        step(f'Will congestion slow {mode}?', f'congestion_tool({mode})', f"+{cong['delay_days']} days: {cong['reason']} [{cong['source']}]")
        wdelay = WEATHER_DELAY[mode].get(weather['level'], 0)
        transit = route_km / spec['daily_km']
        eta = round(transit + spec['buffer'] + cong['delay_days'] + wdelay, 1); total = price['total_usd']
        over_budget = max(0.0, money(D(str(total)) - budget)); over_days = max(0.0, round(eta - float(deadline), 1))
        violations = (['Budget exceeded'] if D(str(total)) > budget else []) + (['Deadline exceeded'] if D(str(eta)) > deadline else [])
        score = float(D(str(total)) / budget + D(str(eta)) / deadline) + RISK_PENALTY[weather['level']]
        options.append({'mode': mode, 'feasible': not violations, 'blocked': False, 'cost_usd': total, 'eta_days': eta, 'distance_km': route_km,
                        'distance_source': distance_source, 'path': path, 'cost_breakdown': price['cost_breakdown'], 'chargeable_kg': float(charge),
                        'eta_breakdown': {'transit': round(transit, 1), 'handling_buffer': spec['buffer'], 'congestion': cong['delay_days'], 'weather': wdelay},
                        'risk': {'weather': weather, 'congestion': cong}, 'emissions_kg_co2e': round(route_km * float(w) / 1000 * spec['co2'], 2),
                        'gap': {'budget_over_usd': over_budget, 'deadline_over_days': over_days}, 'violations': violations, 'score': round(score, 4)})

    feasible = [r for r in options if r['feasible']]
    key = {'cost': 'cost_usd', 'speed': 'eta_days', 'balanced': 'score'}[objective]
    selected = min(feasible, key=lambda r: (r[key], r['mode'])) if feasible else None
    step('Rank every option that satisfies the hard constraints.', 'score_routes', f"{len(feasible)} of {len(options)} options feasible; ranking by {objective}.")
    nearest = None
    if selected:
        step('Pick the best feasible option.', 'select_route', f"{selected['mode'].title()} wins on {objective} at ${selected['cost_usd']:,.2f}, {selected['eta_days']} days.")
    else:
        near = [r for r in options if not r['blocked']]
        if near:
            best = min(near, key=lambda r: (r['gap']['budget_over_usd'] / float(budget) + r['gap']['deadline_over_days'] / float(deadline), r['mode']))
            nearest = {'mode': best['mode'], 'cost_usd': best['cost_usd'], 'eta_days': best['eta_days'], 'gap': best['gap'],
                       'suggestion': 'To make this work, ' + _gap_text(best['gap'], best['cost_usd'], budget, deadline) + '.'}
            step('Nothing fits. Find the closest miss.', 'nearest_miss', f"{best['mode'].title()} misses by the smallest margin. {nearest['suggestion']}")
        else:
            step('Nothing fits and nothing is viable.', 'nearest_miss', 'Every mode is blocked by lane, capacity or cargo rules.')

    flags = []
    for r in options:
        if r['blocked']: continue
        wl, cd = r['risk']['weather'], r['risk']['congestion']
        flags.append(f"Weather ({r['mode']}): {wl['level']}, {'; '.join(wl['reasons'])} [{wl['source']}]")
    flags += ['Carrier availability, customs and actual transit unverified']
    if volume is None: flags.append('Cargo dimensions missing; chargeable weight may be understated')
    sources = sorted({r['risk'][k]['source'] for r in options if not r['blocked'] for k in r['risk']})
    live = any('live' in s.lower() and 'offline' not in s for s in sources)
    reasoning = (f"{selected['mode'].title()} minimizes {objective} among estimated feasible options." if selected
                 else (f"No option satisfies all modeled constraints. Closest: {nearest['mode']}. {nearest['suggestion']}" if nearest
                       else 'No option satisfies all modeled constraints. Review the violations.'))
    return {'request': {'origin': a, 'destination': b, 'weight_kg': float(w), 'budget_usd': float(budget), 'deadline_days': float(deadline),
                        'volume_m3': float(volume) if volume else None, 'cargo': cargo, 'objective': objective, 'ship_month': month},
            'status': 'estimated_feasible' if selected else 'no_feasible_route', 'selected_route': selected, 'nearest_miss': nearest,
            'alternatives': options, 'risk_flags': flags, 'data_status': 'partial_live' if live else 'offline_simulation',
            'data_sources': sources, 'reasoning': reasoning, 'agent_trace': trace}
