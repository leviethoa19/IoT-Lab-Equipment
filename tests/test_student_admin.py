import unittest,tempfile,re,json,uuid
from pathlib import Path
from datetime import datetime,timezone
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.db import migrate,connect
from services import process
from demo import payload
class StudentManagement(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/'db.sqlite3';migrate(self.db)
  self.app=create_app(self.db,start_hardware=False);self.app.state.faces.root=self.root
  self.client=TestClient(self.app);self.client.__enter__()
  token=re.search('name="lab-token" content="([^"]+)',self.client.get('/').text)[1];self.client.headers['X-Lab-Token']=token
 def tearDown(self):self.client.__exit__(None,None,None);self.tmp.cleanup()
 def student(self,id=1):return next(s for s in self.client.get('/api/students').json() if s['id']==id)
 def fixture_face(self):
  path=self.root/'private_faces/fixture.json';path.parent.mkdir();path.write_text('[0.1,0.2]')
  with connect(self.db) as c:c.execute('INSERT INTO face_profiles VALUES(?,?,?,?,?,?)',(1,'fixture','test','private_faces/fixture.json','now','now'))
  return path
 def fixture_loan(self):return process(self.db,payload('fixture-borrow','BORROW'),allow_simulated_face=True)
 def pending(self):
  st=self.app.state.station;st.pending='pending-test'
  with connect(self.db) as c:c.execute('INSERT INTO pending_transactions(request_id,payload_json) VALUES(?,?)',(st.pending,json.dumps(payload(st.pending,'BORROW'))))
 def test_edit_all_fields_preserves_card_face_history(self):
  face=self.fixture_face();self.fixture_loan()
  r=self.client.patch('/api/students/1',json={'student_code':'NEW001','full_name':'Tên mới','class_name':'Lớp mới','active':False})
  self.assertEqual(r.status_code,200);s=self.student();self.assertEqual(s['full_name'],'Tên mới');self.assertEqual(s['student_code'],'NEW001');self.assertEqual(s['class_name'],'Lớp mới');self.assertEqual(s['active'],0)
  self.assertEqual(s['uid'],'A1000001');self.assertTrue(s['face_enrolled']);self.assertTrue(face.exists())
  with connect(self.db) as c:self.assertEqual(c.execute('SELECT count(*) FROM loans WHERE student_id=1').fetchone()[0],1)
 def test_duplicate_code_rolls_back(self):
  before=self.student();self.assertEqual(self.client.patch('/api/students/1',json={'student_code':'DEMO002','full_name':'Should not save'}).status_code,409);self.assertEqual(self.student(),before)
 def test_invalid_fields_rejected(self):
  for body in [{},{'full_name':''},{'student_code':' '},{'active':'0'},{'rfid_uid':'BAD'},{'full_name':None},{'class_name':'x'*101}]:
   self.assertEqual(self.client.patch('/api/students/1',json=body).status_code,400,body)
 def test_empty_class_allowed(self):self.assertEqual(self.client.patch('/api/students/1',json={'class_name':''}).status_code,200)
 def test_unknown_student(self):
  self.assertEqual(self.client.patch('/api/students/999',json={'full_name':'X'}).status_code,404)
  self.assertEqual(self.client.delete('/api/students/999/tag').status_code,404)
 def test_unassign_preserves_student_face_and_open_loan(self):
  face=self.fixture_face();self.fixture_loan()
  self.assertTrue(self.client.delete('/api/students/1/tag').json()['unassigned']);s=self.student()
  self.assertIsNone(s['uid']);self.assertTrue(s['face_enrolled']);self.assertTrue(face.exists())
  with connect(self.db) as c:self.assertEqual(c.execute('SELECT count(*) FROM loans WHERE student_id=1 AND returned_at IS NULL').fetchone()[0],1)
  self.assertFalse(self.client.delete('/api/students/1/tag').json()['unassigned'])
 def test_new_card_can_return_existing_loan(self):
  self.fixture_loan();self.client.delete('/api/students/1/tag')
  self.assertEqual(self.client.post('/api/tags',json={'kind':'student','owner_id':1,'uid':'AABBCCDD'}).status_code,200)
  self.assertTrue(process(self.db,payload('return-new','RETURN',student='AABBCCDD'))['success'])
 def test_old_card_stops_identifying_student(self):
  self.client.delete('/api/students/1/tag');st=self.app.state.station;st.scan('A1000001')
  self.assertIsNone(st.student);self.assertEqual(st.error,'UNKNOWN_STUDENT')
 def test_replace_duplicate_uid_keeps_old_mapping(self):
  r=self.client.post('/api/tags',json={'kind':'student','owner_id':1,'uid':'A1000002'});self.assertEqual(r.status_code,409);self.assertEqual(self.student()['uid'],'A1000001')
 def test_unassigned_card_can_be_reused(self):
  self.client.delete('/api/students/1/tag')
  r=self.client.post('/api/tags',json={'kind':'student','owner_id':2,'uid':'A1000001'});self.assertEqual(r.status_code,200);self.assertIsNone(self.student()['uid']);self.assertEqual(self.student(2)['uid'],'A1000001')
 def test_changed_details_reset_current_verification_session(self):
  st=self.app.state.station;st.scan('A1000001');generation=st.generation
  self.client.patch('/api/students/1',json={'full_name':'New Name'})
  self.assertIsNone(st.student);self.assertEqual(st.phase,'WAIT_STUDENT');self.assertGreater(st.generation,generation)
 def test_unassign_invalidates_unused_face_proof(self):
  with connect(self.db) as c:c.execute('INSERT INTO face_proofs VALUES(?,?,?,?,NULL,?)',('fixture-proof',1,'station01','2999-01-01',.9))
  self.client.delete('/api/students/1/tag')
  with connect(self.db) as c:self.assertEqual(c.execute('SELECT count(*) FROM face_proofs').fetchone()[0],0)
 def test_pending_affected_student_cannot_change(self):
  self.pending()
  for method,path,body in [('patch','/api/students/1',{'full_name':'New'}),('delete','/api/students/1/tag',None),('post','/api/tags',{'kind':'student','owner_id':1,'uid':'AABBCCDD'})]:
   r=self.client.request(method,path,json=body);self.assertEqual(r.status_code,409)
  self.assertEqual(self.student()['uid'],'A1000001')
 def test_other_student_can_change_while_pending(self):
  self.pending();self.assertEqual(self.client.patch('/api/students/2',json={'class_name':'Other'}).status_code,200)
 def test_pending_device_tag_cannot_change(self):
  self.pending();self.assertEqual(self.client.post('/api/tags',json={'kind':'device','owner_id':1,'uid':'AABBCCDD'}).status_code,409)
 def test_delete_face_only_preserves_card_and_history(self):
  face=self.fixture_face();self.fixture_loan()
  self.assertEqual(self.client.delete('/api/faces/1').status_code,200);self.assertFalse(face.exists());s=self.student();self.assertEqual(s['uid'],'A1000001');self.assertFalse(s['face_enrolled'])
  with connect(self.db) as c:self.assertEqual(c.execute('SELECT count(*) FROM loans').fetchone()[0],1)
 def test_unauthorized_edit_and_remove(self):
  self.client.headers.pop('X-Lab-Token')
  self.assertEqual(self.client.patch('/api/students/1',json={'full_name':'X'}).status_code,401);self.assertEqual(self.client.delete('/api/students/1/tag').status_code,401)
