import json, unittest
from pathlib import Path
from demo_app import allowed
DATA=json.loads((Path(__file__).resolve().parents[1]/'data/calls.json').read_text())
class TestCall(unittest.TestCase):
    def test_TC_001(self):
        for a,b in DATA['over_limit']: self.assertFalse(allowed(a,b))
    def test_TC_002(self):
        for a,b in DATA['at_limit']: self.assertTrue(allowed(a,b))
    def test_TC_003(self):
        for a,b in DATA['nonpositive']: self.assertFalse(allowed(a,b))
