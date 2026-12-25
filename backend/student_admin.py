"""Student details and RFID assignment are independent of face enrollment."""
import json
from fastapi import Depends,HTTPException
from .db import connect
from gateway.protocol import UID

class StudentAdmin:
 def __init__(self,db,station):self.db=db;self.station=station
 def guard(self,c,kind,owner):
  if not self.station.pending:return
  row=c.execute('SELECT payload_json FROM pending_transactions WHERE request_id=?',(self.station.pending,)).fetchone()
  if not row:return
  pending=json.loads(row[0]);column='student_id' if kind=='student' else 'device_id'
  uid=c.execute(f'SELECT uid FROM rfid_tags WHERE {column}=?',(owner,)).fetchone()
  if uid and uid[0]==pending.get('student_uid' if kind=='student' else 'device_uid'):raise HTTPException(409,'TRANSACTION_PENDING')
 def invalidate(self,c,student_id):
  c.execute('DELETE FROM face_proofs WHERE student_id=? AND used_request_id IS NULL',(student_id,))
 def reset_current(self,student_id):
  if self.station.student and self.station.student['id']==student_id and not self.station.pending:self.station.reset()
 def edit(self,student_id,data):
  allowed={'student_code','full_name','class_name','active'}
  if not data or set(data)-allowed:raise ValueError('INVALID_STUDENT_FIELDS')
  changes={}
  for field,value in data.items():
   if field=='active':
    if not isinstance(value,bool):raise ValueError('BOOLEAN_REQUIRED')
    changes[field]=int(value)
   else:
    if not isinstance(value,str):raise ValueError('INVALID_STUDENT')
    value=value.strip()
    if len(value)>100 or (field!='class_name' and not value):raise ValueError('INVALID_STUDENT')
    changes[field]=value
  with self.station.lock:
   with connect(self.db) as c:
    c.execute('BEGIN IMMEDIATE')
    if not c.execute('SELECT 1 FROM students WHERE id=?',(student_id,)).fetchone():raise HTTPException(404,'UNKNOWN_STUDENT')
    self.guard(c,'student',student_id)
    c.execute('UPDATE students SET '+','.join(k+'=?' for k in changes)+' WHERE id=?',(*changes.values(),student_id))
    self.invalidate(c,student_id)
    c.execute("INSERT INTO runtime_events(kind,message) VALUES('student_edit','Đã cập nhật thông tin sinh viên')")
   self.reset_current(student_id)
  return {'updated':True}
 def assign(self,kind,owner,uid):
  if kind not in ('student','device') or not isinstance(owner,int) or isinstance(owner,bool) or owner<=0:raise ValueError('INVALID_TAG')
  if not isinstance(uid,str):raise ValueError('INVALID_TAG')
  uid=uid.upper().replace(' ','').replace(':','')
  if not UID.fullmatch(uid):raise ValueError('INVALID_TAG')
  column='student_id' if kind=='student' else 'device_id';table='students' if kind=='student' else 'devices'
  with self.station.lock:
   with connect(self.db) as c:
    c.execute('BEGIN IMMEDIATE')
    if not c.execute(f'SELECT 1 FROM {table} WHERE id=?',(owner,)).fetchone():raise HTTPException(404,'UNKNOWN_OWNER')
    self.guard(c,kind,owner)
    c.execute(f'DELETE FROM rfid_tags WHERE {column}=?',(owner,))
    c.execute(f'INSERT INTO rfid_tags(uid,{column}) VALUES(?,?)',(uid,owner))
    if kind=='student':self.invalidate(c,owner)
    c.execute("INSERT INTO runtime_events(kind,message) VALUES('tag_assign','Đã cập nhật gán thẻ RFID')")
   if kind=='student':self.reset_current(owner)
  return {'registered':True}
 def unassign(self,student_id):
  with self.station.lock:
   with connect(self.db) as c:
    c.execute('BEGIN IMMEDIATE')
    if not c.execute('SELECT 1 FROM students WHERE id=?',(student_id,)).fetchone():raise HTTPException(404,'UNKNOWN_STUDENT')
    self.guard(c,'student',student_id)
    cur=c.execute('DELETE FROM rfid_tags WHERE student_id=?',(student_id,));removed=cur.rowcount
    self.invalidate(c,student_id)
    c.execute("INSERT INTO runtime_events(kind,message) VALUES('tag_unassign','Đã hủy gán thẻ sinh viên')")
   self.reset_current(student_id)
  return {'unassigned':bool(removed)}

def install_routes(app,auth,admin):
 @app.patch('/api/students/{student_id}',dependencies=[Depends(auth)])
 def edit_student(student_id:int,data:dict):return admin.edit(student_id,data)
 @app.delete('/api/students/{student_id}/tag',dependencies=[Depends(auth)])
 def remove_student_tag(student_id:int):return admin.unassign(student_id)
