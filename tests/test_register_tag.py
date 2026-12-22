import unittest,tempfile,subprocess,sys,sqlite3
from pathlib import Path
from contextlib import closing
from init_db import initialize
from gateway.main import identify
ROOT=Path(__file__).resolve().parents[1]
class RegisterTag(unittest.TestCase):
 def test_replace_tag(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/'db.sqlite3';initialize(db)
   p=subprocess.run([sys.executable,'-m','gateway.register_tag','--db',str(db),'--student-code','DEMO001','--uid','A1:B2:C3:D4'],cwd=ROOT,capture_output=True)
   self.assertEqual(p.returncode,0,p.stderr)
   self.assertEqual(identify(db,'A1B2C3D4')['kind'],'STUDENT')
   self.assertEqual(identify(db,'A1000001')['kind'],'UNKNOWN')
 def test_duplicate_rolls_back(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/'db.sqlite3';initialize(db)
   p=subprocess.run([sys.executable,'-m','gateway.register_tag','--db',str(db),'--student-code','DEMO001','--uid','D1000001'],cwd=ROOT,capture_output=True)
   self.assertNotEqual(p.returncode,0)
   self.assertEqual(identify(db,'A1000001')['kind'],'STUDENT')
   self.assertEqual(identify(db,'D1000001')['kind'],'DEVICE')
