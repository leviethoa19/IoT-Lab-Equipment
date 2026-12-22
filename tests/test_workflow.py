import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import unittest,tempfile,sqlite3
from contextlib import closing
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from init_db import initialize
from services import process
from demo import payload
class Workflow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.db=Path(self.tmp.name)/'test.db'; initialize(self.db)
    def tearDown(self): self.tmp.cleanup()
    def run_request(self,p): return process(self.db,p,allow_simulated_face=True)
    def test_borrow_return(self):
        self.assertTrue(self.run_request(payload('1','BORROW'))['success'])
        self.assertTrue(self.run_request(payload('2','RETURN'))['success'])
        with closing(sqlite3.connect(self.db)) as c, c:
            self.assertEqual(c.execute('SELECT status FROM device_status WHERE id=1').fetchone()[0],'AVAILABLE')
            self.assertEqual(c.execute('SELECT count(*) FROM loans').fetchone()[0],1)
    def test_duplicate(self):
        p=payload('1','BORROW'); self.assertEqual(self.run_request(p),self.run_request(p))
        with closing(sqlite3.connect(self.db)) as c, c: self.assertEqual(c.execute('SELECT count(*) FROM loans').fetchone()[0],1)
    def test_changed_duplicate(self):
        self.run_request(payload('1','BORROW'))
        with self.assertRaises(ValueError): self.run_request(payload('1','RETURN'))
    def test_double_borrow(self):
        self.run_request(payload('1','BORROW'))
        self.assertEqual(self.run_request(payload('2','BORROW','A1000002'))['code'],'DEVICE_UNAVAILABLE')
    def test_wrong_returner(self):
        self.run_request(payload('1','BORROW'))
        self.assertEqual(self.run_request(payload('2','RETURN','A1000002'))['code'],'WRONG_BORROWER')
    def test_return_without_loan(self): self.assertEqual(self.run_request(payload('1','RETURN'))['code'],'NO_OPEN_LOAN')
    def test_unknown_tags(self):
        self.assertEqual(self.run_request(payload('1','BORROW','FFFFFFFF'))['code'],'UNKNOWN_STUDENT')
        self.assertEqual(self.run_request(payload('2','BORROW',device='FFFFFFFF'))['code'],'UNKNOWN_DEVICE')
    def test_maintenance(self):
        with closing(sqlite3.connect(self.db)) as c, c: c.execute('UPDATE devices SET maintenance=1 WHERE id=1')
        self.assertEqual(self.run_request(payload('1','BORROW'))['code'],'DEVICE_MAINTENANCE')
    def test_disabled(self):
        with closing(sqlite3.connect(self.db)) as c, c: c.execute('UPDATE students SET active=0 WHERE id=1')
        self.assertEqual(self.run_request(payload('1','BORROW'))['code'],'STUDENT_DISABLED')
    def test_face_required_by_default(self):
        self.assertEqual(process(self.db,payload('1','BORROW'))['code'],'FACE_VERIFICATION_REQUIRED')
    def test_concurrent_borrow(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(self.run_request,[payload('1','BORROW'),payload('2','BORROW','A1000002')]))
        self.assertEqual(sum(x['success'] for x in results),1)
    def test_integrity(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute('PRAGMA foreign_keys=ON')
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
            with self.assertRaises(sqlite3.IntegrityError): c.execute("INSERT INTO rfid_tags VALUES('A1000001',NULL,1)")
    def test_invalid_action(self):
        with self.assertRaises(ValueError): self.run_request(payload('1','DELETE'))
    def test_no_overwrite(self):
        with self.assertRaises(FileExistsError): initialize(self.db)
if __name__=='__main__': unittest.main()
