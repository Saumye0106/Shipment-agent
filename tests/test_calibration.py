"""Benchmark lane tests: lock in cost/ETA ranges so rate calibration cannot silently drift.
Ranges are deliberately wide (cost within an order of magnitude, ETA plausible) —
the goal is to catch model breaks, not assert exact quotes."""
import unittest
from backend.engine import evaluate
from backend.tools import Toolbox

OFF = Toolbox(live=False)


class CalibrationTests(unittest.TestCase):

    def _sea(self, r):
        """Return the sea alternative from an evaluate() result, asserting it is not blocked."""
        opts = [o for o in r['alternatives'] if o['mode'] == 'sea' and not o['blocked']]
        self.assertTrue(opts, 'No unblocked sea option found')
        return opts[0]

    def _air(self, r):
        opts = [o for o in r['alternatives'] if o['mode'] == 'air' and not o['blocked']]
        self.assertTrue(opts, 'No unblocked air option found')
        return opts[0]

    def test_lane_shanghai_losangeles_sea(self):
        """Shanghai → LA sea: transpacific, ~18-28 days, cost realistic for 10 t."""
        r = evaluate({'origin': 'shanghai', 'destination': 'los angeles',
                      'weight_kg': 10000, 'budget_usd': 500000, 'deadline_days': 40}, OFF)
        sea = self._sea(r)
        self.assertGreater(sea['cost_usd'], 500,   'Cost suspiciously low')
        self.assertLess(sea['cost_usd'],    80000,  'Cost suspiciously high')
        self.assertGreater(sea['eta_days'], 15,    'ETA suspiciously fast')
        self.assertLess(sea['eta_days'],    40,    'ETA suspiciously slow')

    def test_lane_dubai_rotterdam_sea(self):
        """Dubai → Rotterdam sea: via Suez, ~18-26 days, standard benchmark lane."""
        r = evaluate({'origin': 'dubai', 'destination': 'rotterdam',
                      'weight_kg': 500, 'budget_usd': 500000, 'deadline_days': 40}, OFF)
        sea = self._sea(r)
        self.assertGreater(sea['cost_usd'], 100)
        self.assertLess(sea['cost_usd'],    8000)
        self.assertGreater(sea['eta_days'], 14)
        self.assertLess(sea['eta_days'],    35)

    def test_lane_mumbai_london_air(self):
        """Mumbai → London air: ~1-2 days flight time + handling."""
        r = evaluate({'origin': 'mumbai', 'destination': 'london',
                      'weight_kg': 200, 'budget_usd': 500000, 'deadline_days': 10}, OFF)
        air = self._air(r)
        self.assertGreater(air['cost_usd'], 100)
        self.assertLess(air['cost_usd'],    15000)
        self.assertGreater(air['eta_days'], 1)
        self.assertLess(air['eta_days'],    8)

    def test_lane_tokyo_losangeles_sea(self):
        """Tokyo → LA sea: transpacific, ~10-18 days."""
        r = evaluate({'origin': 'tokyo', 'destination': 'los angeles',
                      'weight_kg': 5000, 'budget_usd': 500000, 'deadline_days': 30}, OFF)
        sea = self._sea(r)
        self.assertGreater(sea['cost_usd'], 200)
        self.assertLess(sea['cost_usd'],    40000)
        self.assertGreater(sea['eta_days'], 8)
        self.assertLess(sea['eta_days'],    25)

    def test_lane_singapore_hamburg_sea(self):
        """Singapore → Hamburg sea: via Malacca + Suez, ~20-30 days."""
        r = evaluate({'origin': 'singapore', 'destination': 'hamburg',
                      'weight_kg': 8000, 'budget_usd': 500000, 'deadline_days': 40}, OFF)
        sea = self._sea(r)
        self.assertGreater(sea['cost_usd'], 300)
        self.assertLess(sea['cost_usd'],    60000)
        self.assertGreater(sea['eta_days'], 18)
        self.assertLess(sea['eta_days'],    38)

    def test_new_cities_in_catalog(self):
        """All newly added cities are present in the API catalog."""
        from backend.catalog import CITIES
        for city in ('lyon', 'barcelona', 'genoa', 'bangkok', 'jakarta',
                     'ho chi minh', 'nairobi', 'muscat', 'buenos aires', 'lima',
                     'montreal', 'miami'):
            self.assertIn(city, CITIES, f'Missing city: {city}')

    def test_new_sea_ports_have_route(self):
        """New port cities can produce a sea route when paired with a distant established port."""
        from backend.seagraph import sea_route, PORT_HUB
        from backend.catalog import CITIES
        COORDS = {n: (p.lat, p.lon) for n, p in CITIES.items()}
        # Pair each new port with rotterdam (well-connected, different side of the world)
        for city in ('bangkok', 'jakarta', 'ho chi minh', 'buenos aires', 'miami', 'muscat'):
            if city not in PORT_HUB:
                continue
            result = sea_route(city, 'rotterdam', COORDS)
            self.assertIsNotNone(result, f'No sea route found for {city} → rotterdam')
            km, path = result
            self.assertGreater(km, 0, f'Zero-length route for {city}')
            self.assertGreater(len(path), 1, f'Empty path for {city}')


if __name__ == '__main__':
    unittest.main()
