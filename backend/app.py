import asyncio,os,json,secrets,sqlite3,time,threading
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,Request,HTTPException,Depends
from fastapi.responses import HTMLResponse,FileResponse,Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from dotenv import load_dotenv
from .db import connect,migrate
from .faces import FaceService,FaceError
from .station import Station
from .bus import MqttBus
from services import process
ROOT=Path(__file__).resolve().parents[1]
def create_app(db=None,start_hardware=True):
 load_dotenv(ROOT/'.env')
 db=str(db or ROOT/'database/lab_demo.sqlite3');migrate(db)
 token=secrets.token_urlsafe(32)
 def event(kind,message):
  with connect(db) as c:
   c.execute('INSERT INTO runtime_events(kind,message) VALUES(?,?)',(kind,message))
   c.execute('DELETE FROM runtime_events WHERE id<(SELECT COALESCE(MAX(id),0)-500 FROM runtime_events)')
 faces=FaceService(ROOT,db,float(os.environ.get('FACE_THRESHOLD','.45')));station=Station(db,faces,event)
 async def ticker():
  while True:
   try:await asyncio.to_thread(station.tick)
   except Exception:event('error','Lỗi kiểm tra trạng thái giao dịch')
   await asyncio.sleep(1)
 @asynccontextmanager
 async def lifespan(app):
  local_broker=None
  if start_hardware and os.environ.get('MQTT_HOST') in ('127.0.0.1','localhost'):
   from amqtt.broker import Broker
   local_broker=Broker({'listeners':{'default':{'type':'tcp','bind':'127.0.0.1:'+os.environ.get('MQTT_PORT','18883')}},'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
   await local_broker.start()
  if start_hardware:
   key=os.environ.get('MQTT_KEY')
   if not key:raise RuntimeError('Run python tools/configure.py first')
   station.bus=MqttBus(os.environ.get('MQTT_HOST','test.mosquitto.org'),int(os.environ.get('MQTT_PORT','8886')),os.environ['MQTT_NAMESPACE'],key,
    lambda payload:process(db,payload),event,station.response,os.environ.get('MQTT_USERNAME',''),os.environ.get('MQTT_PASSWORD',''))
   station.bus.start()
   try:station.attach(os.environ.get('SERIAL_PORT','COM5'))
   except Exception:station.error='SERIAL_NOT_CONNECTED'
  task=asyncio.create_task(ticker())
  yield
  task.cancel()
  try:await task
  except asyncio.CancelledError:pass
  station.detach()
  if station.bus:station.bus.stop()
  if local_broker:await local_broker.shutdown()
 app=FastAPI(title='LabLink — Quản lý thiết bị phòng thực hành',version='1.0.0',lifespan=lifespan)
 app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
 app.state.station=station;app.state.db=db;app.state.token=token;app.state.faces=faces
 @app.middleware('http')
 async def limits(request,call_next):
  if int(request.headers.get('content-length','0'))>12_000_000:return Response('Payload too large',413)
  response=await call_next(request)
  response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff';response.headers['Referrer-Policy']='no-referrer'
  response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
  return response
 def auth(request:Request):
  supplied=request.headers.get('X-Lab-Token','')
  if not secrets.compare_digest(supplied,token):raise HTTPException(401,'UNAUTHORIZED')
  origin=request.headers.get('origin')
  if origin and origin not in ('http://127.0.0.1:8000','http://localhost:8000','http://testserver'):raise HTTPException(403,'ORIGIN_NOT_ALLOWED')
 def read(sql,args=()):
  with connect(db) as c:return [dict(row) for row in c.execute(sql,args)]
 @app.exception_handler(ValueError)
 async def bad(request,exc):return Response(json.dumps({'detail':str(exc)}),status_code=400,media_type='application/json')
 @app.exception_handler(sqlite3.IntegrityError)
 async def conflict(request,exc):return Response(json.dumps({'detail':'DUPLICATE_OR_INVALID_DATA'}),status_code=409,media_type='application/json')
 @app.get('/',response_class=HTMLResponse)
 def home():return (ROOT/'frontend/index.html').read_text(encoding='utf-8').replace('__SESSION_TOKEN__',token)
 app.mount('/assets',StaticFiles(directory=ROOT/'frontend'),name='assets')
 @app.get('/api/state',dependencies=[Depends(auth)])
 def state():
  result=station.view();result['mqtt_host']=os.environ.get('MQTT_HOST');result['mqtt_scope']='LOCAL' if result['mqtt_host'] in ('127.0.0.1','localhost') else 'INTERNET';result['mqtt_error']=station.bus.last_error if station.bus else '';return result
 @app.get('/api/ports',dependencies=[Depends(auth)])
 def ports():
  from serial.tools import list_ports
  return [{'port':p.device,'description':p.description} for p in list_ports.comports()]
 @app.post('/api/serial',dependencies=[Depends(auth)])
 def serial_attach(data:dict):station.attach(str(data.get('port','')));return station.view()
 @app.post('/api/session',dependencies=[Depends(auth)])
 def session(data:dict):
  action=data.get('action',station.action)
  if action not in ('BORROW','RETURN'):raise ValueError('INVALID_ACTION')
  station.reset(action);return station.view()
 @app.get('/api/students',dependencies=[Depends(auth)])
 def students():return read('SELECT s.*,t.uid,EXISTS(SELECT 1 FROM face_profiles f WHERE f.student_id=s.id) AS face_enrolled FROM students s LEFT JOIN rfid_tags t ON t.student_id=s.id ORDER BY s.id')
 @app.post('/api/students',dependencies=[Depends(auth)])
 def student_create(data:dict):
  code=str(data.get('student_code','')).strip();name=str(data.get('full_name','')).strip()
  if not code or not name or max(len(code),len(name))>100:raise ValueError('INVALID_STUDENT')
  with connect(db) as c:
   cur=c.execute('INSERT INTO students(student_code,full_name,class_name) VALUES(?,?,?)',(code,name,str(data.get('class_name',''))[:100]));return {'id':cur.lastrowid}
 @app.get('/api/devices',dependencies=[Depends(auth)])
 def devices():return read('SELECT d.*,t.uid,s.full_name AS borrower FROM device_status d LEFT JOIN rfid_tags t ON t.device_id=d.id LEFT JOIN students s ON s.id=d.student_id ORDER BY d.id')
 @app.post('/api/devices',dependencies=[Depends(auth)])
 def device_create(data:dict):
  code=str(data.get('device_code','')).strip();name=str(data.get('name','')).strip()
  if not code or not name or max(len(code),len(name))>100:raise ValueError('INVALID_DEVICE')
  with connect(db) as c:
   cur=c.execute('INSERT INTO devices(device_code,name) VALUES(?,?)',(code,name));return {'id':cur.lastrowid}
 @app.post('/api/tags',dependencies=[Depends(auth)])
 def tag_register(data:dict):
  from gateway.protocol import UID
  uid=str(data.get('uid','')).upper().replace(' ','').replace(':','');kind=data.get('kind');owner=int(data.get('owner_id',0))
  if not UID.fullmatch(uid) or kind not in ('student','device'):raise ValueError('INVALID_TAG')
  column='student_id' if kind=='student' else 'device_id'
  with connect(db) as c:
   c.execute(f'DELETE FROM rfid_tags WHERE {column}=?',(owner,));c.execute(f'INSERT INTO rfid_tags(uid,{column}) VALUES(?,?)',(uid,owner))
  return {'registered':True}
 @app.post('/api/devices/{device_id}/select',dependencies=[Depends(auth)])
 def select(device_id:int):station.select_device(device_id);return station.view()
 @app.post('/api/devices/{device_id}/maintenance',dependencies=[Depends(auth)])
 def maintenance(device_id:int,data:dict):
  if not isinstance(data.get('maintenance'),bool):raise ValueError('BOOLEAN_REQUIRED')
  with connect(db) as c:
   if c.execute('SELECT 1 FROM loans WHERE device_id=? AND returned_at IS NULL',(device_id,)).fetchone():raise ValueError('DEVICE_BORROWED')
   cur=c.execute('UPDATE devices SET maintenance=? WHERE id=?',(int(data['maintenance']),device_id))
   if not cur.rowcount:raise ValueError('UNKNOWN_DEVICE')
  return {'updated':True}
 @app.post('/api/faces/{student_id}/enroll',dependencies=[Depends(auth)])
 def enroll(student_id:int,data:dict):
  if data.get('consent') is not True:raise ValueError('CONSENT_REQUIRED')
  faces.enroll(student_id,data.get('images',[]),True);event('enrollment','Đã đăng ký hồ sơ khuôn mặt');return {'enrolled':True}
 @app.delete('/api/faces/{student_id}',dependencies=[Depends(auth)])
 def remove_face(student_id:int):
  faces.delete(student_id)
  with station.lock:
   if station.student and station.student['id']==student_id and not station.pending:station.reset()
  return {'deleted':True}
 @app.post('/api/face/verify',dependencies=[Depends(auth)])
 def verify(data:dict):return {'verified':True,'score':station.verify(data.get('image',''))}
 @app.get('/api/loans',dependencies=[Depends(auth)])
 def loans():return read('SELECT l.*,s.full_name,s.student_code,d.name AS device_name,d.device_code,CASE WHEN l.returned_at IS NOT NULL THEN \'RETURNED\' WHEN julianday(l.due_at)<julianday(\'now\') THEN \'OVERDUE\' ELSE \'BORROWED\' END AS status FROM loans l JOIN students s ON s.id=l.student_id JOIN devices d ON d.id=l.device_id ORDER BY l.id DESC LIMIT 500')
 @app.get('/api/overdue',dependencies=[Depends(auth)])
 def overdue():return [x for x in loans() if x['status']=='OVERDUE']
 @app.get('/api/statistics',dependencies=[Depends(auth)])
 def statistics():
  return {'total':read('SELECT count(*) AS n FROM devices')[0]['n'],'available':read("SELECT count(*) AS n FROM device_status WHERE status='AVAILABLE'")[0]['n'],'borrowed':read('SELECT count(*) AS n FROM loans WHERE returned_at IS NULL')[0]['n'],'overdue':read('SELECT count(*) AS n FROM overdue_loans')[0]['n'],'daily':read("SELECT substr(borrowed_at,1,10) AS day,count(*) AS count FROM loans GROUP BY day ORDER BY day DESC LIMIT 7")}
 @app.get('/api/events',dependencies=[Depends(auth)])
 def events():return read('SELECT * FROM runtime_events ORDER BY id DESC LIMIT 30')
 @app.get('/api/export.csv',dependencies=[Depends(auth)])
 def export():
  import csv,io
  rows=loans();out=io.StringIO();fields=['id','student_code','full_name','device_code','device_name','borrowed_at','due_at','returned_at','status','verification_mode'];w=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore');w.writeheader()
  for row in rows:
   safe={k:("'"+str(v) if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v) for k,v in row.items()};w.writerow(safe)
  return Response('\ufeff'+out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=loans.csv'})
 @app.get('/api/requests/{request_id}',dependencies=[Depends(auth)])
 def request_status(request_id:str):
  rows=read('SELECT response_json FROM requests WHERE request_id=?',(request_id,))
  if not rows:raise HTTPException(404,'NOT_FOUND')
  return json.loads(rows[0]['response_json'])
 return app
