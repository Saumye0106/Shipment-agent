"""Shipment agent: parser + tool-using decision loop. Planning estimates, never carrier quotes."""
import re
from collections import namedtuple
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

_MONTH_NAMES = {
    'january': 1, 'february': 2, 'march': 3, 'april': 4,
    'may': 5, 'june': 6, 'july': 7, 'august': 8,
    'september': 9, 'october': 10, 'november': 11, 'december': 12,
    'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4,
    'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12,
}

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


# ---------------------------------------------------------------------------
# Task 3: Improved natural-language parser
# ---------------------------------------------------------------------------

def parse(text):
    """Parse a free-text shipment request into structured fields.

    Handles: kg/kgs/kilos/kilograms, lbs/pounds, tonnes/tons, pallets (≈500 kg each),
    TEUs (≈20000 kg each); budgets with under/around/below qualifiers and £/€/¥ symbols;
    deadlines as days, weeks, months, 'by next week/month', and 'by <month name>'.
    """
    if not isinstance(text, str) or len(text) > 2000:
        raise ValueError('Enter a request of at most 2000 characters.')
    text = text.lower()
    lane = _CITY_NAMES_RE.search(text)

    def number(pattern):
        m = re.search(pattern, text)
        return float(m[1].replace(',', '')) if m else None

    # ---- weight ----
    weight = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*(?:kgs?|kilos?|kilograms?)\b')
    if weight is None:
        lbs = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*(?:lbs?|pounds?)\b')
        if lbs is not None:
            weight = round(lbs / 2.20462, 2)
    if weight is None:
        # short tons (US) ≈ 907 kg; metric tonnes ≈ 1000 kg
        short_tons = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*short\s*tons?\b')
        if short_tons is not None:
            weight = round(short_tons * 907.185, 2)
    if weight is None:
        tonnes = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*(?:metric\s*)?(?:tonnes?|tons?)\b')
        if tonnes is not None:
            weight = round(tonnes * 1000, 2)
    if weight is None:
        pallets = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*pallets?\b')
        if pallets is not None:
            weight = round(pallets * 500, 2)  # 1 pallet ≈ 500 kg
    if weight is None:
        teus = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*teus?\b')
        if teus is not None:
            weight = round(teus * 20000, 2)   # 1 TEU ≈ 20 000 kg

    # ---- budget ----
    # Detect qualifier words: 'under', 'below', 'less than', 'around', 'about', 'approx'
    budget_notes = []
    _qual_re = re.search(r'\b(under|below|less\s+than|around|about|approx\.?)\s*', text)
    if _qual_re:
        budget_notes.append(f'budget is a {_qual_re.group(1)} value')

    # Non-USD currency symbols → note, still extract number
    _currency_re = re.search(r'([£€¥])\s*(\d[\d,]*(?:\.\d+)?)', text)
    if _currency_re:
        sym_map = {'£': 'GBP', '€': 'EUR', '¥': 'JPY'}
        budget_notes.append(f'currency detected as {sym_map.get(_currency_re.group(1), "non-USD")}; adjust to USD before submitting')

    budget = number(r'(?:\$\s*|usd\s*)(-?\d[\d,]*(?:\.\d+)?)')
    if budget is None:
        budget = number(r'(-?\d[\d,]*(?:\.\d+)?)\s*(?:usd|dollars?)\b')
    if budget is None and _qual_re:
        # 'under $5,000' — number immediately after qualifier
        budget = number(r'(?:under|below|less\s+than|around|about|approx\.?)\s*[\$£€¥]?\s*(\d[\d,]*(?:\.\d+)?)')
    if budget is None and _currency_re:
        budget = float(_currency_re.group(2).replace(',', ''))

    # ---- deadline ----
    days = None
    if re.search(r'\bby\s+next\s+week\b', text):
        days = 7.0
    elif re.search(r'\bby\s+next\s+month\b', text):
        days = 30.0
    elif re.search(r'\bin\s+(\d+)\s+months?\b', text):
        m = re.search(r'\bin\s+(\d+)\s+months?\b', text)
        days = float(m.group(1)) * 30
    else:
        # 'by <month name>' → days until that month from today
        for mname, mnum in _MONTH_NAMES.items():
            if re.search(r'\bby\s+' + mname + r'\b', text):
                today = date.today()
                target_year = today.year if mnum >= today.month else today.year + 1
                try:
                    target = date(target_year, mnum, 1)
                    days = max(1.0, (target - today).days)
                except ValueError:
                    pass
                break

    if days is None:
        days = number(r'(-?\d+(?:\.\d+)?)[\s-]*days?\b')
    if days is None:
        weeks = number(r'(-?\d+(?:\.\d+)?)[\s-]*weeks?\b')
        if weeks is not None:
            days = weeks * 7
    if days is None:
        months_val = number(r'(-?\d+(?:\.\d+)?)\s*months?\b')
        if months_val is not None:
            days = months_val * 30

    # ---- cargo ----
    cargo = 'restricted' if re.search(
        r'\b(?:hazardous|dangerous|lithium|battery|batteries|perishable|refrigerated|cold chain)\b', text
    ) else 'general'

    out = {
        'origin': lane[1] if lane else '',
        'destination': lane[2] if lane else '',
        'weight_kg': weight,
        'budget_usd': budget,
        'deadline_days': days,
        'cargo': cargo,
        'volume_m3': None,
        'objective': 'cost',
    }
    if budget_notes:
        out['parse_notes'] = budget_notes

    missing = [k for k in REQUIRED if out[k] in ('', None)]
    out['missing'] = missing
    out['clarification'] = ('I still need the ' + ', '.join(REQUIRED[k] for k in missing) + '.') if missing else None
    return out


# ---------------------------------------------------------------------------
# Task 4: Leg data model
# ---------------------------------------------------------------------------

Leg = namedtuple('Leg', 'mode origin destination km cost_usd eta_days co2_kg')


def legs_for_mode(mode, a, b, route_km, price_total, eta, co2):
    """Return a single-element list for air/sea/road; intermodal legs are built in evaluate()."""
    return [Leg(mode, a, b, route_km, price_total, eta, co2)]


def legs_to_dict(legs):
    """Convert a list of Leg namedtuples to JSON-serialisable dicts."""
    return [
        {'mode': l.mode, 'origin': l.origin, 'destination': l.destination,
         'km': l.km, 'cost_usd': l.cost_usd, 'eta_days': l.eta_days, 'co2_kg': l.co2_kg}
        for l in legs
    ]


# ---------------------------------------------------------------------------
# Task 5 helper: nearest port for intermodal routing
# ---------------------------------------------------------------------------

def nearest_port(city, cities_dict):
    """Return the closest city with port=True in the same region (or same country).

    Returns None if no suitable port exists.
    """
    p = cities_dict[city]
    # Prefer same region, fall back to same country, ignore None regions
    candidates = [
        n for n, c in cities_dict.items()
        if c.port and n != city and (
            (p.region is not None and c.region == p.region) or
            (p.region is None and c.country == p.country)
        )
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda n: distance(city, n))


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _gap_text(gap, total, budget, deadline):
    bits = []
    if gap['budget_over_usd']:
        bits.append(f"raise the budget by ${gap['budget_over_usd']:,.2f} ({gap['budget_over_usd'] / float(budget) * 100:.1f}%)")
    if gap['deadline_over_days']:
        bits.append(f"extend the deadline by {gap['deadline_over_days']} days")
    return ' and '.join(bits)


# ---------------------------------------------------------------------------
# Main evaluation loop
# ---------------------------------------------------------------------------

def evaluate(data, toolbox=None):
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object.')
    if 'raw_query' in data:
        parsed = parse(data['raw_query'])
        if parsed['missing']:
            raise ValueError(parsed['clarification'])
        data = parsed
    if toolbox is None:
        toolbox = _DEFAULT_TOOLBOX

    a = str(data.get('origin', '')).strip().lower()
    b = str(data.get('destination', '')).strip().lower()
    if a not in CITIES or b not in CITIES or a == b:
        raise ValueError('Select two distinct supported cities.')

    def positive(key, maximum, optional=False):
        x = data.get(key)
        if x is None and optional:
            return None
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 < x <= maximum:
            raise ValueError(f'{key} must be positive and at most {maximum}.')
        return D(str(x))

    w = positive('weight_kg', 100000)
    budget = positive('budget_usd', 100000000)
    deadline = positive('deadline_days', 365)
    volume = positive('volume_m3', 1000, True)
    cargo = data.get('cargo', 'general')
    objective = data.get('objective', 'cost')
    if cargo not in ('general', 'restricted') or objective not in ('cost', 'speed', 'balanced'):
        raise ValueError('Invalid cargo or objective.')
    month = data.get('ship_month')
    if month is None:
        month = date.today().month
    if isinstance(month, bool) or not isinstance(month, int) or not 1 <= month <= 12:
        raise ValueError('ship_month must be 1-12.')

    trace = []

    def step(thought, action, observation):
        trace.append({'step': len(trace) + 1, 'thought': thought, 'action': action, 'observation': observation})

    step('Check the request is complete and uses supported cities.', 'validate_request',
         f'{a.title()} to {b.title()}, {float(w):g} kg, budget ${float(budget):,.2f}, deadline {float(deadline):g} days, month {month}.')

    km = distance(a, b)
    options = []

    # ---- Evaluate air / sea / road ----
    for mode, spec in MODES.items():
        if mode == 'intermodal':
            continue  # handled separately below
        route_km = round(km * spec['factor'])
        distance_source = 'great-circle approximation'
        path = None
        if mode == 'sea':
            route_km, distance_source, path = sea_leg(a, b, route_km)
        charge = (max(w, volume * D('167')) if mode == 'air' and volume
                  else max(w, volume * D('1000')) if mode == 'sea' and volume
                  else w)
        blocking = []
        if mode == 'sea' and not (CITIES[a].port and CITIES[b].port):
            blocking.append('Lane not supported by offline catalog')
        if mode == 'road' and not (CITIES[a].region and CITIES[a].region == CITIES[b].region):
            blocking.append('Lane not supported by offline catalog')
        if w > spec['capacity'] or (mode == 'air' and charge > spec['capacity']):
            blocking.append('Exceeds demonstration capacity')
        if cargo != 'general':
            blocking.append('Special cargo requires manual compliance review')
        if blocking:
            step(f'Is {mode} viable for this lane and cargo?', f'generate_route({mode})',
                 'Ruled out: ' + '; '.join(blocking))
            options.append({'mode': mode, 'feasible': False, 'blocked': True,
                            'cost_usd': None, 'eta_days': None, 'violations': blocking, 'legs': []})
            continue
        step(f'Is {mode} viable for this lane and cargo?', f'generate_route({mode})',
             f'Viable: about {route_km:,} km ({distance_source}), chargeable {float(charge):g} kg.')
        price = pricing_tool(a, b, mode, float(charge), route_km, month)
        step(f'What would {mode} cost?', f'pricing_tool({mode})',
             f"${price['total_usd']:,.2f} total ({'; '.join(price['notes']) or 'no seasonal adjustment'}) [{price['source']}]")
        weather = toolbox.weather(a, b, mode, month)
        step(f'Does weather threaten {mode}?', f'weather_tool({mode})',
             f"{weather['level'].upper()}: {'; '.join(weather['reasons'])} [{weather['source']}]")
        cong = toolbox.congestion(a, b, mode, month)
        step(f'Will congestion slow {mode}?', f'congestion_tool({mode})',
             f"+{cong['delay_days']} days: {cong['reason']} [{cong['source']}]")
        wdelay = WEATHER_DELAY[mode].get(weather['level'], 0)
        transit = route_km / spec['daily_km']
        eta = round(transit + spec['buffer'] + cong['delay_days'] + wdelay, 1)
        total = price['total_usd']
        over_budget = max(0.0, money(D(str(total)) - budget))
        over_days = max(0.0, round(eta - float(deadline), 1))
        violations = ((['Budget exceeded'] if D(str(total)) > budget else []) +
                      (['Deadline exceeded'] if D(str(eta)) > deadline else []))
        score = float(D(str(total)) / budget + D(str(eta)) / deadline) + RISK_PENALTY[weather['level']]
        leg_list = legs_to_dict(legs_for_mode(
            mode, a, b, route_km, total, eta,
            round(route_km * float(w) / 1000 * spec['co2'], 2)
        ))
        options.append({
            'mode': mode, 'feasible': not violations, 'blocked': False,
            'cost_usd': total, 'eta_days': eta, 'distance_km': route_km,
            'distance_source': distance_source, 'path': path,
            'cost_breakdown': price['cost_breakdown'], 'chargeable_kg': float(charge),
            'eta_breakdown': {'transit': round(transit, 1), 'handling_buffer': spec['buffer'],
                              'congestion': cong['delay_days'], 'weather': wdelay},
            'risk': {'weather': weather, 'congestion': cong},
            'emissions_kg_co2e': round(route_km * float(w) / 1000 * spec['co2'], 2),
            'gap': {'budget_over_usd': over_budget, 'deadline_over_days': over_days},
            'violations': violations, 'score': round(score, 4),
            'legs': leg_list,
        })

    # ---- Task 5: Intermodal (road → sea → road) ----
    port_a = nearest_port(a, CITIES)
    port_b = nearest_port(b, CITIES)
    blocking_intermodal = []
    if not port_a:
        blocking_intermodal.append('No reachable port for origin')
    if not port_b:
        blocking_intermodal.append('No reachable port for destination')
    if port_a and port_b and port_a == port_b:
        blocking_intermodal.append('Origin and destination share the same nearest port')
    if cargo != 'general':
        blocking_intermodal.append('Special cargo requires manual compliance review')

    if blocking_intermodal:
        step('Is intermodal viable?', 'generate_route(intermodal)',
             'Ruled out: ' + '; '.join(blocking_intermodal))
        options.append({'mode': 'intermodal', 'feasible': False, 'blocked': True,
                        'cost_usd': None, 'eta_days': None,
                        'violations': blocking_intermodal, 'legs': []})
    else:
        road_spec = MODES['road']
        sea_spec = MODES['sea']

        # Leg 1: road origin → port_a
        km1 = round(distance(a, port_a) * road_spec['factor'])
        price1 = pricing_tool(a, port_a, 'road', float(w), km1, month)
        eta1 = round(km1 / road_spec['daily_km'] + road_spec['buffer'], 1)
        co2_1 = round(km1 * float(w) / 1000 * road_spec['co2'], 2)

        # Leg 2: sea port_a → port_b
        sea_km2, sea_src2, sea_path2 = sea_leg(
            port_a, port_b, round(distance(port_a, port_b) * sea_spec['factor'])
        )
        price2 = pricing_tool(port_a, port_b, 'sea', float(w), sea_km2, month)
        weather2 = toolbox.weather(port_a, port_b, 'sea', month)
        cong2 = toolbox.congestion(port_a, port_b, 'sea', month)
        wdelay2 = WEATHER_DELAY['sea'].get(weather2['level'], 0)
        eta2 = round(sea_km2 / sea_spec['daily_km'] + sea_spec['buffer'] + cong2['delay_days'] + wdelay2, 1)
        co2_2 = round(sea_km2 * float(w) / 1000 * sea_spec['co2'], 2)

        # Leg 3: road port_b → destination
        km3 = round(distance(port_b, b) * road_spec['factor'])
        price3 = pricing_tool(port_b, b, 'road', float(w), km3, month)
        eta3 = round(km3 / road_spec['daily_km'] + road_spec['buffer'], 1)
        co2_3 = round(km3 * float(w) / 1000 * road_spec['co2'], 2)

        total_cost = money(
            D(str(price1['total_usd'])) + D(str(price2['total_usd'])) + D(str(price3['total_usd']))
        )
        total_eta = round(eta1 + eta2 + eta3, 1)
        total_co2 = round(co2_1 + co2_2 + co2_3, 2)
        total_km = km1 + sea_km2 + km3

        over_budget_i = max(0.0, money(D(str(total_cost)) - budget))
        over_days_i = max(0.0, round(total_eta - float(deadline), 1))
        violations_i = ((['Budget exceeded'] if D(str(total_cost)) > budget else []) +
                        (['Deadline exceeded'] if D(str(total_eta)) > deadline else []))
        score_i = float(D(str(total_cost)) / budget + D(str(total_eta)) / deadline) + RISK_PENALTY[weather2['level']]

        legs_i = legs_to_dict([
            Leg('road', a,      port_a, km1,    price1['total_usd'], eta1,  co2_1),
            Leg('sea',  port_a, port_b, sea_km2, price2['total_usd'], eta2, co2_2),
            Leg('road', port_b, b,      km3,    price3['total_usd'], eta3,  co2_3),
        ])

        step('Is intermodal viable?', 'generate_route(intermodal)',
             f'Viable: road {a}→{port_a} ({km1} km) + sea {port_a}→{port_b} ({sea_km2} km) + road {port_b}→{b} ({km3} km).')
        step('Price road leg 1 (origin to port)', 'pricing_tool(road, leg1)',
             f"${price1['total_usd']:,.2f}")
        step('Price sea leg (port to port)', 'pricing_tool(sea, leg2)',
             f"${price2['total_usd']:,.2f} [{sea_src2}]")
        step('Price road leg 3 (port to destination)', 'pricing_tool(road, leg3)',
             f"${price3['total_usd']:,.2f}")

        options.append({
            'mode': 'intermodal', 'feasible': not violations_i, 'blocked': False,
            'cost_usd': total_cost, 'eta_days': total_eta, 'distance_km': total_km,
            'distance_source': sea_src2, 'path': sea_path2,
            'cost_breakdown': {
                'leg1_road': price1['total_usd'],
                'leg2_sea':  price2['total_usd'],
                'leg3_road': price3['total_usd'],
            },
            'chargeable_kg': float(w),
            'eta_breakdown': {
                'leg1_road': eta1,
                'leg2_sea':  eta2,
                'leg3_road': eta3,
            },
            'risk': {'weather': weather2, 'congestion': cong2},
            'emissions_kg_co2e': total_co2,
            'gap': {'budget_over_usd': over_budget_i, 'deadline_over_days': over_days_i},
            'violations': violations_i, 'score': round(score_i, 4),
            'legs': legs_i,
        })

    # ---- Rank and select ----
    feasible = [r for r in options if r['feasible']]
    key = {'cost': 'cost_usd', 'speed': 'eta_days', 'balanced': 'score'}[objective]
    selected = min(feasible, key=lambda r: (r[key], r['mode'])) if feasible else None
    step('Rank every option that satisfies the hard constraints.', 'score_routes',
         f"{len(feasible)} of {len(options)} options feasible; ranking by {objective}.")
    nearest = None
    if selected:
        step('Pick the best feasible option.', 'select_route',
             f"{selected['mode'].title()} wins on {objective} at ${selected['cost_usd']:,.2f}, {selected['eta_days']} days.")
    else:
        near = [r for r in options if not r['blocked']]
        if near:
            best = min(near, key=lambda r: (
                r['gap']['budget_over_usd'] / float(budget) +
                r['gap']['deadline_over_days'] / float(deadline),
                r['mode']
            ))
            nearest = {
                'mode': best['mode'], 'cost_usd': best['cost_usd'], 'eta_days': best['eta_days'],
                'gap': best['gap'],
                'suggestion': 'To make this work, ' + _gap_text(best['gap'], best['cost_usd'], budget, deadline) + '.',
            }
            step('Nothing fits. Find the closest miss.', 'nearest_miss',
                 f"{best['mode'].title()} misses by the smallest margin. {nearest['suggestion']}")
        else:
            step('Nothing fits and nothing is viable.', 'nearest_miss',
                 'Every mode is blocked by lane, capacity or cargo rules.')

    flags = []
    for r in options:
        if r['blocked']:
            continue
        wl = r['risk']['weather']
        flags.append(f"Weather ({r['mode']}): {wl['level']}, {'; '.join(wl['reasons'])} [{wl['source']}]")
    flags += ['Carrier availability, customs and actual transit unverified']
    if volume is None:
        flags.append('Cargo dimensions missing; chargeable weight may be understated')
    sources = sorted({r['risk'][k]['source'] for r in options if not r['blocked'] for k in r['risk']})
    live = any('live' in s.lower() and 'offline' not in s for s in sources)
    reasoning = (
        f"{selected['mode'].title()} minimizes {objective} among estimated feasible options."
        if selected else (
            f"No option satisfies all modeled constraints. Closest: {nearest['mode']}. {nearest['suggestion']}"
            if nearest else
            'No option satisfies all modeled constraints. Review the violations.'
        )
    )
    return {
        'request': {
            'origin': a, 'destination': b, 'weight_kg': float(w),
            'budget_usd': float(budget), 'deadline_days': float(deadline),
            'volume_m3': float(volume) if volume else None,
            'cargo': cargo, 'objective': objective, 'ship_month': month,
        },
        'status': 'estimated_feasible' if selected else 'no_feasible_route',
        'selected_route': selected, 'nearest_miss': nearest,
        'alternatives': options, 'risk_flags': flags,
        'data_status': 'partial_live' if live else 'offline_simulation',
        'data_sources': sources, 'reasoning': reasoning, 'agent_trace': trace,
    }
