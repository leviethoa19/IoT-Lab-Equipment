import unittest,tempfile
from pathlib import Path
from unittest.mock import Mock
from backend.db import migrate,connect
from backend.station import Station
from services import process
from demo import payload
class StationSelection(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/'db.sqlite3';migrate(self.db)
  self.station=Station(self.db,Mock(),lambda *x:None);self.station.phase='WAIT_DEVICE';self.station.student={'id':1};self.station.submit=Mock()
 def tearDown(self):self.tmp.cleanup()
 def test_maintenance_rejected_before_publish(self):
  with connect(self.db) as c:c.execute('UPDATE devices SET maintenance=1 WHERE id=1')
  with self.assertRaisesRegex(ValueError,'DEVICE_MAINTENANCE'):self.station.select_device(1)
  self.station.submit.assert_not_called()
 def test_already_borrowed_not_selectable_for_borrow(self):
  process(self.db,payload('first','BORROW'),allow_simulated_face=True)
  with self.assertRaisesRegex(ValueError,'DEVICE_UNAVAILABLE'):self.station.select_device(1)
  self.station.submit.assert_not_called()
 def test_available_borrow_can_submit(self):
  self.station.select_device(1);self.station.submit.assert_called_once_with('D1000001','WEB_SELECTION')
 def test_return_other_students_device_rejected(self):
  process(self.db,payload('first','BORROW',student='A1000002'),allow_simulated_face=True);self.station.action='RETURN'
  with self.assertRaisesRegex(ValueError,'WRONG_BORROWER'):self.station.select_device(1)
  self.station.submit.assert_not_called()
 def test_return_only_open_loan(self):
  self.station.action='RETURN'
  with self.assertRaisesRegex(ValueError,'NO_OPEN_LOAN'):self.station.select_device(1)
  self.station.submit.assert_not_called()
 def test_return_own_device_can_submit(self):
  process(self.db,payload('first','BORROW'),allow_simulated_face=True);self.station.action='RETURN';self.station.select_device(1)
  self.station.submit.assert_called_once_with('D1000001','WEB_SELECTION')
 def test_device_returned_since_ui_refresh_rejected(self):
  process(self.db,payload('first','BORROW'),allow_simulated_face=True);process(self.db,payload('second','RETURN'));self.station.action='RETURN'
  with self.assertRaisesRegex(ValueError,'NO_OPEN_LOAN'):self.station.select_device(1)
