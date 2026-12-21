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
