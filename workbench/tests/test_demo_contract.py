"""Validate synthetic fixture contract without pretending this is browser execution."""
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'starter'/'webqa';sys.path.insert(0,str(ROOT))
from webqa import validate
class DemoContract(unittest.TestCase):
 def test_v06_example_catalog(self):
  p=json.loads((ROOT/'project.json').read_text());c=json.loads((ROOT/'catalog.v06-example.json').read_text());validate(p,c)
if __name__=='__main__':unittest.main()
