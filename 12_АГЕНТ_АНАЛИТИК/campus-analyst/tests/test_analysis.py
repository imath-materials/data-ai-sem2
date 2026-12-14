import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from analyze import inspect, stats, relationships, load
class TestCampus(unittest.TestCase):
    def test_reference(self):
        a=relationships('campus.csv');self.assertEqual(a['status'],'ok');self.assertEqual(a['n'],108)
        self.assertAlmostEqual(a['overall_r'],-0.785633398935322,places=10)
        self.assertEqual(a['groups']['обычный']['n'],54);self.assertEqual(a['groups']['усиленный']['n'],54)
        self.assertGreater(a['groups']['обычный']['r'],0.9);self.assertGreater(a['groups']['усиленный']['r'],0.9)
        self.assertFalse(a['causal_claim_allowed'])
    def test_missing_group(self):
        a=relationships('missing_group.csv');self.assertEqual(a['status'],'insufficient_context');self.assertEqual(a['groups'],{});self.assertIsNotNone(a['overall_r'])
    def test_bad_number(self):
        self.assertEqual(inspect('bad_value.csv')['invalid_numeric']['co2_ppm'],1);self.assertEqual(relationships('bad_value.csv')['status'],'review_required');self.assertEqual(stats('bad_value.csv')['status'],'review_required')
    def test_single_group(self):
        self.assertEqual(relationships('single_group.csv')['status'],'insufficient_context')
    def test_statistics(self):
        s=stats('campus.csv');self.assertEqual(s['n'],108);self.assertAlmostEqual(s['mean_co2'],878)
    def test_path(self):
        with self.assertRaises(ValueError):load('../secret.txt')
if __name__=='__main__':unittest.main()
