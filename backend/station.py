import json,threading,time,uuid
from .db import connect
from gateway.protocol import LineDecoder,ProtocolError,command
class Station:
 def __init__(self,db,faces,event):
  self.db=db;self.faces=faces;self.event=event;self.lock=threading.RLock();self.id='station01';self.bus=None;self.serial=None;self.port='';self.stop=threading.Event();self.thread=None
  self.phase='WAIT_STUDENT';self.action='BORROW';self.student=None;self.proof=None;self.last_uid='';self.last_card_at=0;self.result=None;self.pending=None;self.since=time.monotonic();self.generation=0;self.error='';self.reader=None;self.last_display=''
  with connect(db) as c:row=c.execute('SELECT request_id FROM pending_transactions WHERE resolved=0 ORDER BY created_at DESC LIMIT 1').fetchone()
  if row:self.pending=row[0];self.phase='WAIT_SERVER'
 def reset(self,action=None):
  with self.lock:
   if self.pending:raise ValueError('TRANSACTION_PENDING')
   if action:self.action=action
   self.phase='WAIT_STUDENT';self.student=None;self.proof=None;self.result=None;self.since=time.monotonic();self.generation+=1
 def view(self):
  with self.lock:
   return dict(phase=self.phase,action=self.action,student=self.student,last_uid=self.last_uid,serial_connected=self.serial is not None,port=self.port,mqtt_connected=bool(self.bus and self.bus.ready),result=self.result,pending=self.pending,error=self.error,reader=self.reader,face_ready=self.faces.ready(),seconds_remaining=max(0,90-int(time.monotonic()-self.since)))
 def send_led(self,ok):
  with self.lock:
   if self.serial:
    try:self.serial.write(command('OK' if ok else 'ERROR'))
    except Exception:pass
 def lookup(self,uid):
  with connect(self.db) as c:
   s=c.execute('SELECT s.id,s.student_code,s.full_name,s.active,EXISTS(SELECT 1 FROM face_profiles f WHERE f.student_id=s.id) AS face_enrolled FROM students s JOIN rfid_tags t ON t.student_id=s.id WHERE t.uid=?',(uid,)).fetchone()
   d=c.execute('SELECT d.id,d.name FROM devices d JOIN rfid_tags t ON t.device_id=d.id WHERE t.uid=?',(uid,)).fetchone()
  return dict(s) if s else None,dict(d) if d else None
 def scan(self,uid,action=None):
  from gateway.protocol import UID
  if not UID.fullmatch(uid):raise ValueError('INVALID_UID')
  with self.lock:
   self.last_uid=uid;self.last_card_at=time.monotonic();self.event('scan','Đã đọc thẻ RFID')
   if self.phase=='RESULT':self.reset(action)
   if self.pending:return
   if self.phase=='WAIT_STUDENT':
    if action:self.action=action
    student,_=self.lookup(uid)
    if not student:self.error='UNKNOWN_STUDENT';self.send_led(False);return
    if not student['active'] and self.action=='BORROW':self.error='STUDENT_DISABLED';self.send_led(False);return
    self.student=student;self.error='';self.phase='VERIFY_FACE' if self.action=='BORROW' else 'WAIT_DEVICE';self.since=time.monotonic()
   elif self.phase=='WAIT_DEVICE':
    _,device=self.lookup(uid)
    if not device:self.error='UNKNOWN_DEVICE';self.send_led(False);return
    self.submit(uid,'RFID')
 def verify(self,image):
  with self.lock:
   if self.phase!='VERIFY_FACE' or not self.student:raise ValueError('NO_STUDENT_SESSION')
   generation=self.generation;student_id=self.student['id']
  proof,score=self.faces.verify(student_id,image,self.id)
  with self.lock:
   if generation!=self.generation or self.phase!='VERIFY_FACE':raise ValueError('SESSION_CHANGED')
   self.proof=proof;self.phase='WAIT_DEVICE';self.error='';self.since=time.monotonic();self.event('face','Xác minh khuôn mặt thành công')
  return score
 def select_device(self,device_id):
  with self.lock:
   if self.phase!='WAIT_DEVICE':raise ValueError('SCAN_STUDENT_FIRST')
   with connect(self.db) as c:row=c.execute('SELECT d.status,d.maintenance,d.student_id,t.uid FROM device_status d LEFT JOIN rfid_tags t ON t.device_id=d.id WHERE d.id=?',(device_id,)).fetchone()
   if not row:raise ValueError('UNKNOWN_DEVICE')
   if self.action=='BORROW':
    if row['maintenance'] or row['status']=='MAINTENANCE':raise ValueError('DEVICE_MAINTENANCE')
    if row['status']!='AVAILABLE':raise ValueError('DEVICE_UNAVAILABLE')
   else:
    if row['status']!='BORROWED':raise ValueError('NO_OPEN_LOAN')
    if not self.student or row['student_id']!=self.student['id']:raise ValueError('WRONG_BORROWER')
   if not row['uid']:raise ValueError('DEVICE_TAG_NOT_REGISTERED')
   self.submit(row['uid'],'WEB_SELECTION')
 def submit(self,device_uid,source):
  if not self.bus or not self.bus.ready:raise ValueError('MQTT_OFFLINE')
  with connect(self.db) as c:row=c.execute('SELECT uid FROM rfid_tags WHERE student_id=?',(self.student['id'],)).fetchone()
  payload=dict(request_id=str(uuid.uuid4()),station_id=self.id,action=self.action,student_uid=row[0],device_uid=device_uid)
  if self.action=='BORROW':
   if not self.proof:raise ValueError('FACE_VERIFICATION_REQUIRED')
   payload['face_proof_id']=self.proof
  with connect(self.db) as c:c.execute('INSERT INTO pending_transactions(request_id,payload_json) VALUES(?,?)',(payload['request_id'],json.dumps(payload)))
  self.pending=payload['request_id'];self.phase='WAIT_SERVER';self.since=time.monotonic();self.event('request','Gửi giao dịch qua MQTT · '+source)
  try:self.bus.send(payload)
  except ConnectionError:self.error='WAITING_RECONNECT'
 def response(self,data):
  with self.lock:
   if data.get('request_id')!=self.pending:return
   # Only a committed result in the local backend DB can settle a pending request.
   with connect(self.db) as c:
    row=c.execute('SELECT response_json FROM requests WHERE request_id=?',(self.pending,)).fetchone()
    if not row:return
    result=json.loads(row[0]);c.execute('UPDATE pending_transactions SET resolved=1 WHERE request_id=?',(self.pending,))
   self.result=result;self.pending=None;self.proof=None;self.phase='RESULT';self.error='';self.send_led(result['success']);self.event('result',result['code'])
 def tick(self):
  with self.lock:
   display=('SUCCESS' if self.result and self.result.get('success') else 'ERROR') if self.phase=='RESULT' else self.phase
   if self.serial and display!=self.last_display:
    try:self.serial.write(('DISPLAY '+display+'\n').encode());self.last_display=display
    except Exception:pass
   if self.pending:
    with connect(self.db) as c:row=c.execute('SELECT payload_json FROM pending_transactions WHERE request_id=?',(self.pending,)).fetchone()
    if row and self.bus and self.bus.ready and time.monotonic()-self.since>5:
     self.since=time.monotonic()
     try:self.bus.send(json.loads(row[0]))
     except ConnectionError:pass
   elif self.phase in ('VERIFY_FACE','WAIT_DEVICE') and time.monotonic()-self.since>90:
    self.reset();self.error='SESSION_EXPIRED'
 def attach(self,port):
  import serial
  from serial.tools import list_ports
  if port not in [p.device for p in list_ports.comports()]:raise ValueError('SERIAL_PORT_NOT_FOUND')
  self.detach();device=serial.Serial(port,115200,timeout=.2,write_timeout=1)
  with self.lock:self.serial=device;self.port=port;self.stop.clear();self.reader=None;self.last_display='';self.last_display=''
  self.thread=threading.Thread(target=self._serial_loop,args=(device,),daemon=True);self.thread.start();device.write(command('PING'))
 def detach(self):
  self.stop.set()
  if self.thread and self.thread is not threading.current_thread():self.thread.join(timeout=2)
  with self.lock:
   if self.serial:
    try:self.serial.close()
    except Exception:pass
   self.serial=None;self.port=''
 def _serial_loop(self,device):
  decoder=LineDecoder()
  try:
   while not self.stop.is_set():
    for event in decoder.feed(device.read(device.in_waiting or 1)):
     if isinstance(event,ProtocolError):continue
     if event['type']=='card':
      try:self.scan(event['uid'])
      except ValueError as exc:self.error=str(exc);self.send_led(False)
     elif event['type']=='mode':
      with self.lock:
       if not self.pending:self.reset(event['action'])
     elif event['type']=='reader':self.reader=event
     elif event['type']=='hello':device.write(command('PING'))
  except Exception:
   with self.lock:self.serial=None;self.error='SERIAL_DISCONNECTED'
  finally:
   try:device.close()
   except Exception:pass
