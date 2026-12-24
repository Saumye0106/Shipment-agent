import unittest
from backend.engine import evaluate, parse
from backend.tools import Toolbox, classify_live, seasonal_weather, pricing_tool
from test_engine import BASE

OFF = Toolbox(live=False)


class AgentTests(unittest.TestCase):
    def test_trace_has_three_tool_cycles(self):  # PDR US-14
        actions = [s['action'] for s in evaluate(BASE, OFF)['agent_trace']]
        for tool in ('pricing_tool', 'weather_tool', 'congestion_tool'):
            self.assertGreaterEqual(sum(a.startswith(tool) for a in actions), 2)  # air + sea; road is blocked on this lane
        self.assertTrue(all({'step', 'thought', 'action', 'observation'} <= set(s) for s in evaluate(BASE, OFF)['agent_trace']))

    def test_nearest_miss(self):  # PDR US-19 / FR-11
        r = evaluate(dict(BASE, budget_usd=1000, deadline_days=5), OFF)
        self.assertIsNone(r['selected_route']); nm = r['nearest_miss']
        self.assertIn(nm['mode'], ('air', 'sea')); self.assertGreater(nm['gap']['budget_over_usd'] + nm['gap']['deadline_over_days'], 0)
        self.assertIn('To make this work', nm['suggestion'])

    def test_nearest_miss_absent_when_feasible(self):
        self.assertIsNone(evaluate(BASE, OFF)['nearest_miss'])

    def test_restricted_has_no_nearest_miss(self):
        self.assertIsNone(evaluate(dict(BASE, cargo='restricted'), OFF)['nearest_miss'])

    def test_weather_changes_eta(self):
        calm = evaluate(dict(BASE, origin='shanghai', destination='los angeles', ship_month=3), OFF)['alternatives'][1]
        storm = evaluate(dict(BASE, origin='shanghai', destination='los angeles', ship_month=8), OFF)['alternatives'][1]
        self.assertEqual(calm['risk']['weather']['level'], 'low'); self.assertEqual(storm['risk']['weather']['level'], 'high')
        self.assertGreater(storm['eta_days'], calm['eta_days'])

    def test_eta_breakdown_sums(self):
        for r in evaluate(BASE, OFF)['alternatives']:
            if r['eta_days'] is not None: self.assertAlmostEqual(sum(r['eta_breakdown'].values()), r['eta_days'], delta=.11)

    def test_peak_season_costs_more(self):
        self.assertGreater(pricing_tool('dubai', 'rotterdam', 'sea', 500, 8000, 10)['total_usd'], pricing_tool('dubai', 'rotterdam', 'sea', 500, 8000, 4)['total_usd'])

    def test_pricing_symmetric(self):
        self.assertEqual(pricing_tool('dubai', 'rotterdam', 'air', 500, 5000, 5), pricing_tool('rotterdam', 'dubai', 'air', 500, 5000, 5))

    def test_cross_border_road_delay(self):
        self.assertEqual(Toolbox.congestion('delhi', 'mumbai', 'road', 5)['delay_days'], 0)
        self.assertGreater(Toolbox.congestion('paris', 'berlin', 'road', 5)['delay_days'], 0)

    def test_seasonal_none_in_calm(self):
        self.assertEqual(seasonal_weather('dubai', 'sea', 3)[0], 'low')

    def test_classify_live(self):
        fc = {'daily': {'wind_gusts_10m_max': [20, 82, None], 'precipitation_sum': [0, 3, 1]}}
        self.assertEqual(classify_live('road', fc)[0], 'high')
        self.assertEqual(classify_live('sea', {'daily': {'wind_gusts_10m_max': [10]}}, {'daily': {'wave_height_max': [3.1]}})[0], 'medium')
        self.assertEqual(classify_live('air', {})[0], 'low')

    def test_live_success_and_cache(self):
        calls = []
        def fake(url):
            calls.append(url); return {'daily': {'wind_gusts_10m_max': [90], 'precipitation_sum': [0], 'wave_height_max': [5]}}
        tb = Toolbox(live=True, fetch=fake)
        w = tb.weather('dubai', 'rotterdam', 'sea', 5); self.assertEqual(w['level'], 'high'); self.assertIn('Open-Meteo', w['source'])
        n = len(calls); tb.weather('dubai', 'rotterdam', 'sea', 5); self.assertEqual(len(calls), n)  # cached
        r = evaluate(BASE, tb); self.assertEqual(r['data_status'], 'partial_live')

    def test_live_failure_falls_back(self):
        def boom(url): raise OSError('network down')
        w = Toolbox(live=True, fetch=boom).weather('shanghai', 'los angeles', 'sea', 8)
        self.assertEqual(w['level'], 'high'); self.assertIn('live fetch failed', w['source'])
        self.assertEqual(evaluate(BASE, Toolbox(live=True, fetch=boom))['data_status'], 'offline_simulation')

    def test_parse_missing_asks_clarification(self):
        p = parse('Ship 500 kg from Dubai to Rotterdam'); self.assertEqual(p['missing'], ['budget_usd', 'deadline_days'])
        self.assertIn('budget', p['clarification']); self.assertIsNone(parse('500 kg dubai to rotterdam $4000 30 days')['clarification'])

    def test_parse_variants(self):
        self.assertEqual(parse('ship 2 tonnes from dubai to rotterdam within 5 days under 4,000 dollars')['weight_kg'], 2000)
        self.assertEqual(parse('ship 2 tonnes from dubai to rotterdam within 5 days under 4,000 dollars')['budget_usd'], 4000)

    def test_raw_query_incomplete_raises(self):
        with self.assertRaises(ValueError) as e: evaluate({'raw_query': 'ship 500 kg from dubai to rotterdam'}, OFF)
        self.assertIn('budget', str(e.exception))

    def test_bad_month(self):
        for m in (0, 13, 'x', True):
            with self.assertRaises(ValueError): evaluate(dict(BASE, ship_month=m), OFF)

    def test_selected_never_violates(self):
        for b in (300, 800, 2000, 6000):
            for d in (2, 6, 14, 40):
                for obj in ('cost', 'speed', 'balanced'):
                    r = evaluate(dict(BASE, budget_usd=b, deadline_days=d, objective=obj), OFF)['selected_route']
                    if r: self.assertLessEqual(r['cost_usd'], b); self.assertLessEqual(r['eta_days'], d)

    # ---- Task 8: port-specific congestion seasonality ----

    def test_congestion_shanghai_feb_vs_may(self):
        """Shanghai in Feb (CNY peak) should have higher sea dwell than May."""
        cong_feb = Toolbox.congestion('shanghai', 'rotterdam', 'sea', 2)
        cong_may = Toolbox.congestion('shanghai', 'rotterdam', 'sea', 5)
        self.assertGreater(cong_feb['delay_days'], cong_may['delay_days'],
                           'Shanghai Feb dwell should exceed May dwell (CNY surge)')

    def test_congestion_la_oct_vs_april(self):
        """LA in Oct (retail peak) should have higher sea dwell than April."""
        cong_oct = Toolbox.congestion('dubai', 'los angeles', 'sea', 10)
        cong_apr = Toolbox.congestion('dubai', 'los angeles', 'sea', 4)
        self.assertGreater(cong_oct['delay_days'], cong_apr['delay_days'],
                           'LA Oct dwell should exceed Apr dwell (retail peak)')

    def test_congestion_seasonal_detail_key(self):
        """congestion() result must always include 'seasonal_detail' key."""
        for mode in ('sea', 'air', 'road'):
            cong = Toolbox.congestion('shanghai', 'rotterdam', mode, 2)
            self.assertIn('seasonal_detail', cong,
                          f"'seasonal_detail' missing for mode={mode}")

    def test_congestion_cross_border_road_unchanged(self):
        """Existing cross-border road delay behaviour is preserved."""
        self.assertEqual(Toolbox.congestion('delhi', 'mumbai', 'road', 5)['delay_days'], 0)
        self.assertGreater(Toolbox.congestion('paris', 'berlin', 'road', 5)['delay_days'], 0)

    # ---- Task 5: intermodal in agent trace ----

    def test_intermodal_trace_steps_contain_leg_keyword(self):
        """When intermodal is viable, trace steps should include 'leg' in action names."""
        r = evaluate(dict(origin='delhi', destination='paris', weight_kg=500,
                          budget_usd=500000, deadline_days=60), OFF)
        imodal = next((o for o in r['alternatives'] if o['mode'] == 'intermodal'), None)
        self.assertIsNotNone(imodal, 'intermodal option missing from alternatives')
        if not imodal['blocked']:
            leg_actions = [s['action'] for s in r['agent_trace'] if 'leg' in s['action'].lower()]
            self.assertGreater(len(leg_actions), 0, 'No leg trace steps found')
