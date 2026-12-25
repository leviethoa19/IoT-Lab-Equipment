import unittest,tempfile,json,re,uuid
from pathlib import Path
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from fastapi.testclient import TestClient
from cryptography.fernet import Fernet,InvalidToken
from backend.db import migrate,connect
from backend.app import create_app
from backend.faces import FaceService,FaceError
from backend.bus import MqttBus
from backend.station import Station
from services import process
from demo import payload
class FullBackend(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.db=self.root/'test.db';migrate(self.db)
 def tearDown(self):self.temp.cleanup()
 def proof(self,student=1,station='station01',expired=False):
  p=uuid.uuid4().hex
  with connect(self.db) as c:c.execute('INSERT INTO face_proofs VALUES(?,?,?,?,NULL,?)',(p,student,station,(datetime.now(timezone.utc)+timedelta(seconds=-10 if expired else 90)).isoformat(),.9))
  return p
 def borrow(self,rid='borrow',proof=None):
  p=payload(rid,'BORROW');p['face_proof_id']=proof or self.proof();return p
 def test_live_borrow_return(self):
  p=self.borrow();r=process(self.db,p);self.assertTrue(r['success']);self.assertEqual(r['verification_mode'],'FACE_1_TO_1')
  self.assertTrue(process(self.db,payload('return','RETURN'))['success'])
  with connect(self.db) as c:self.assertEqual(c.execute('SELECT verification_mode FROM loans').fetchone()[0],'FACE_1_TO_1')
 def test_no_bypass_by_boolean(self):
  p=payload('a','BORROW');p['face_verified']=True
  with self.assertRaises(ValueError):process(self.db,p)
 def test_missing_proof_rejected(self):self.assertEqual(process(self.db,payload('a','BORROW'))['code'],'FACE_VERIFICATION_REQUIRED')
 def test_expired_proof(self):self.assertFalse(process(self.db,self.borrow(proof=self.proof(expired=True)))['success'])
 def test_wrong_station(self):self.assertFalse(process(self.db,self.borrow(proof=self.proof(station='other')))['success'])
 def test_wrong_person(self):self.assertFalse(process(self.db,self.borrow(proof=self.proof(student=2)))['success'])
 def test_unknown_proof(self):self.assertFalse(process(self.db,self.borrow(proof='unknown'))['success'])
 def test_one_time_proof(self):
  proof=self.proof();self.assertTrue(process(self.db,self.borrow(proof=proof))['success']);process(self.db,payload('r','RETURN'))
  self.assertFalse(process(self.db,self.borrow('b2',proof))['success'])
 def test_exact_retry(self):
  p=self.borrow();r=process(self.db,p);self.assertEqual(process(self.db,p),r)
  with connect(self.db) as c:self.assertEqual(c.execute('SELECT count(*) FROM loans').fetchone()[0],1)
 def test_disabled_can_return(self):
  process(self.db,self.borrow())
  with connect(self.db) as c:c.execute('UPDATE students SET active=0 WHERE id=1')
  self.assertTrue(process(self.db,payload('r','RETURN'))['success'])
 def test_overdue_view(self):
  process(self.db,self.borrow())
  past=(datetime.now(timezone.utc)-timedelta(days=9)).isoformat();due=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat()
  with connect(self.db) as c:
   c.execute('UPDATE loans SET borrowed_at=?,due_at=?',(past,due));self.assertEqual(c.execute('SELECT count(*) FROM overdue_loans').fetchone()[0],1)
 def test_encryption_rejects_other_key(self):
  bus=MqttBus('localhost',1883,'isolated',Fernet.generate_key(),None,lambda *x:None,None)
  data={'request_id':'a'};self.assertEqual(bus.decode(bus.encode(data)),data)
  with self.assertRaises(InvalidToken):bus.decode(Fernet(Fernet.generate_key()).encrypt(b'{}'))
 def test_encryption_bounds(self):
  bus=MqttBus('localhost',1883,'isolated',Fernet.generate_key(),None,lambda *x:None,None)
  with self.assertRaises(ValueError):bus.decode(b'x'*20000)
 def test_session_station(self):
  faces=FaceService(self.root,self.db);st=Station(self.db,faces,lambda *x:None)
  st.scan('A1000001');self.assertEqual(st.phase,'VERIFY_FACE');self.assertEqual(st.student['id'],1)
  with self.assertRaises(ValueError):st.select_device(1)
  st.reset('RETURN');st.scan('A1000001');self.assertEqual(st.phase,'WAIT_DEVICE')
 def test_model_consent(self):
  f=FaceService(self.root,self.db)
  with self.assertRaises(FaceError):f.enroll(1,[],False)
 def test_model_invalid_frame(self):
  f=FaceService(self.root,self.db)
  with self.assertRaises(FaceError):f.feature('not base64')
 def test_model_blank_frame(self):
  import cv2,numpy as np,base64
  f=FaceService(Path(__file__).resolve().parents[1],self.db)
  if not f.ready():self.skipTest('Download official models first')
  _,buf=cv2.imencode('.jpg',np.zeros((480,640,3),np.uint8))
  with self.assertRaisesRegex(FaceError,'NO_FACE'):f.feature(base64.b64encode(buf).decode())
 def test_api_and_permissions(self):
  app=create_app(self.db,start_hardware=False)
  with TestClient(app) as client:
   self.assertEqual(client.get('/api/students').status_code,401)
   token=re.search('name="lab-token" content="([^"]+)',client.get('/').text)[1];client.headers['X-Lab-Token']=token
   self.assertEqual(len(client.get('/api/devices').json()),5)
   self.assertEqual(client.post('/api/session',json={'action':'DESTROY'}).status_code,400)
   self.assertEqual(client.post('/api/students',json={'student_code':'DEMO004','full_name':'Test'}).status_code,200)
   self.assertEqual(client.post('/api/students',json={'student_code':'DEMO004','full_name':'Duplicate'}).status_code,409)
   self.assertEqual(client.post('/api/faces/1/enroll',json={'consent':False,'images':[]}).status_code,400)
   self.assertEqual(client.get('/api/statistics').json()['total'],5)
   self.assertEqual(client.get('/api/export.csv').status_code,200)
   client.headers['Origin']='https://untrusted.example'
   self.assertEqual(client.post('/api/session',json={}).status_code,403)
 def test_registration_duplicate_keeps_old(self):
  app=create_app(self.db,start_hardware=False)
  with TestClient(app) as client:
   token=re.search('name="lab-token" content="([^"]+)',client.get('/').text)[1];client.headers['X-Lab-Token']=token
   self.assertEqual(client.post('/api/tags',json={'kind':'student','owner_id':1,'uid':'D1000001'}).status_code,409)
   self.assertEqual(client.get('/api/students').json()[0]['uid'],'A1000001')
 def test_public_routes_cannot_write(self):
  app=create_app(self.db,start_hardware=False)
  with TestClient(app) as c:
   self.assertEqual(c.post('/api/session',json={'action':'RETURN'}).status_code,401)
   self.assertEqual(c.post('/api/transactions',json={'face_verified':True}).status_code,404)
