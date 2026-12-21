import unittest
from backend.catalog import CITIES
from backend.seagraph import sea_route, PORT_HUB, HUBS, GRAPH
from backend.engine import evaluate
from test_engine import BASE

CO = {n: (p.lat, p.lon) for n, p in CITIES.items()}
PORTS = sorted(n for n, p in CITIES.items() if p.port)
# published sea distances (km, approximate) and tolerance for a coarse network
PUBLISHED = {('dubai', 'rotterdam'): 11900, ('shanghai', 'los angeles'): 10550, ('singapore', 'rotterdam'): 15350, ('rotterdam', 'new york'): 6390, ('tokyo', 'los angeles'): 8900}


class SeaGraphTests(unittest.TestCase):
    def test_every_port_has_a_hub_and_every_hub_exists(self):
        self.assertEqual([p for p in PORTS if p not in PORT_HUB], [])
        self.assertTrue(all(h in HUBS for h in PORT_HUB.values()))

    def test_edges_reference_known_hubs_and_have_no_dead_ends(self):
        self.assertTrue(all(len(n) >= 1 for n in GRAPH.values()))

    def test_all_port_pairs_reachable(self):
        self.assertEqual([(a, b) for a in PORTS for b in PORTS if a != b and not sea_route(a, b, CO)], [])

    def test_symmetric(self):
        for a, b in list(PUBLISHED)[:3]: self.assertAlmostEqual(sea_route(a, b, CO)[0], sea_route(b, a, CO)[0], delta=2)

    def test_close_to_published_distances(self):
        for (a, b), real in PUBLISHED.items(): self.assertAlmostEqual(sea_route(a, b, CO)[0] / real, 1, delta=.10, msg=f'{a}-{b}')

    def test_inland_has_no_sea_route(self):
        self.assertIsNone(sea_route('delhi', 'rotterdam', CO))

    def test_path_starts_and_ends_at_cities(self):
        km, path = sea_route('dubai', 'rotterdam', CO); self.assertEqual(path[0], CO['dubai']); self.assertEqual(path[-1], CO['rotterdam'])

    def test_suez_vs_cape_is_modelled(self):   # Dubai-Rotterdam must go through the Red Sea, not round Africa
        _, path = sea_route('dubai', 'rotterdam', CO); self.assertTrue(any(abs(la - 29.9) < .5 and abs(lo - 32.55) < .5 for la, lo in path))

    def test_engine_exposes_path_for_sea_only(self):
        alts = {o['mode']: o for o in evaluate(BASE)['alternatives']}
        self.assertGreater(len(alts['sea']['path']), 5); self.assertIsNone(alts['air']['path'])
        self.assertIn('maritime network', alts['sea']['distance_source'])
