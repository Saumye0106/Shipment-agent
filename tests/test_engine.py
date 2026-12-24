import unittest
from backend.engine import evaluate,parse
BASE=dict(origin='dubai',destination='rotterdam',weight_kg=500,budget_usd=4000,deadline_days=30)
class EngineTests(unittest.TestCase):
 def test_parse(self): self.assertEqual(parse('Ship 500 kg from Dubai to Rotterdam within 30 days for $4,000')['budget_usd'],4000)
 def test_select(self): self.assertEqual(evaluate(BASE)['selected_route']['mode'],'sea')
 def test_reverse(self): self.assertEqual(evaluate(BASE)['selected_route']['cost_usd'],evaluate(dict(BASE,origin='rotterdam',destination='dubai'))['selected_route']['cost_usd'])
 def test_negative(self):
  for k in ('weight_kg','budget_usd','deadline_days'):
   with self.assertRaises(ValueError):evaluate(dict(BASE,**{k:-1}))
 def test_no_route(self):self.assertIsNone(evaluate(dict(BASE,budget_usd=1))['selected_route'])
 def test_restricted(self):self.assertIsNone(evaluate(dict(BASE,cargo='restricted'))['selected_route'])
 def test_risk_flags_name_their_source(self):
  flags=evaluate(BASE)['risk_flags']
  self.assertTrue(any('[' in f and 'offline' in f for f in flags)); self.assertTrue(any('unverified' in f for f in flags))
 def test_road(self):self.assertFalse(evaluate(BASE)['alternatives'][2]['feasible'])
 def test_road_india(self):self.assertTrue(evaluate(dict(BASE,origin='delhi',destination='mumbai'))['alternatives'][2]['feasible'])
 def test_volume(self):self.assertGreater(evaluate(dict(BASE,volume_m3=10))['alternatives'][0]['chargeable_kg'],500)
 def test_boundary(self):
  r=evaluate(BASE)['selected_route']; self.assertIsNotNone(evaluate(dict(BASE,budget_usd=r['cost_usd'],deadline_days=r['eta_days']))['selected_route'])
 def test_invalid_city(self):
  with self.assertRaises(ValueError):evaluate(dict(BASE,origin='unknown'))
 def test_nan(self):
  with self.assertRaises(ValueError):evaluate(dict(BASE,weight_kg=float('nan')))
 def test_invariant(self):
  for budget in (100,1000,4000,10000):
   for days in (1,3,15,30,90):
    r=evaluate(dict(BASE,budget_usd=budget,deadline_days=days))['selected_route']
    if r:self.assertLessEqual(r['cost_usd'],budget);self.assertLessEqual(r['eta_days'],days)
 def test_breakdown(self):
  for r in evaluate(BASE)['alternatives']:
   if r['cost_usd'] is not None:self.assertAlmostEqual(sum(r['cost_breakdown'].values()),r['cost_usd'],places=2)

 # ---- Task 3: improved parser ----
 def test_parse_pallets(self):
  self.assertAlmostEqual(parse('2 pallets from dubai to rotterdam in 30 days for $4000')['weight_kg'], 1000.0)

 def test_parse_lbs(self):
  r = parse('1000 lbs from dubai to rotterdam in 30 days for $4000')
  self.assertAlmostEqual(r['weight_kg'], 453.59, places=0)

 def test_parse_teu(self):
  self.assertAlmostEqual(parse('1 TEU from dubai to rotterdam in 30 days for $4000')['weight_kg'], 20000.0)

 def test_parse_tons(self):
  # 2 (metric) tonnes = 2000 kg
  self.assertAlmostEqual(parse('2 tonnes from dubai to rotterdam in 30 days for $4000')['weight_kg'], 2000.0)

 def test_parse_short_tons(self):
  # 2 short tons ≈ 1814 kg
  r = parse('2 short tons from dubai to rotterdam in 30 days for $4000')
  self.assertAlmostEqual(r['weight_kg'], 1814.0, places=0)

 def test_parse_under_budget(self):
  r = parse('500 kg from dubai to rotterdam in 30 days under $5000')
  self.assertAlmostEqual(r['budget_usd'], 5000.0)

 def test_parse_next_month(self):
  r = parse('500 kg from dubai to rotterdam for $4000 by next month')
  self.assertAlmostEqual(r['deadline_days'], 30.0)

 def test_parse_next_week(self):
  r = parse('500 kg from dubai to rotterdam for $4000 by next week')
  self.assertAlmostEqual(r['deadline_days'], 7.0)

 def test_parse_weeks(self):
  r = parse('500 kg from dubai to rotterdam for $4000 in 3 weeks')
  self.assertAlmostEqual(r['deadline_days'], 21.0)

 def test_parse_named_month(self):
  r = parse('500 kg from dubai to rotterdam for $4000 by december')
  self.assertIsNotNone(r['deadline_days'])
  self.assertGreater(r['deadline_days'], 0)

 def test_parse_in_months(self):
  r = parse('500 kg from dubai to rotterdam for $4000 in 2 months')
  self.assertAlmostEqual(r['deadline_days'], 60.0)

 def test_parse_full_natural_sentence(self):
  r = parse('I need to ship 2 pallets from mumbai to chicago by next month for under $3000')
  self.assertAlmostEqual(r['weight_kg'], 1000.0)
  self.assertEqual(r['origin'], 'mumbai')
  self.assertEqual(r['destination'], 'chicago')
  self.assertAlmostEqual(r['budget_usd'], 3000.0)
  self.assertAlmostEqual(r['deadline_days'], 30.0)
