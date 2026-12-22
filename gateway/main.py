import argparse,json,sqlite3,sys,time
from pathlib import Path
from contextlib import closing
from .protocol import LineDecoder,ProtocolError,command
if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1]
def identify(db,uid):
 if not Path(db).exists(): return {'kind':'UNKNOWN','reason':'DATABASE_NOT_CREATED'}
 with closing(sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True)) as c:
  row=c.execute('SELECT t.student_id,t.device_id,s.full_name,d.name FROM rfid_tags t LEFT JOIN students s ON s.id=t.student_id LEFT JOIN devices d ON d.id=t.device_id WHERE t.uid=?',(uid,)).fetchone()
 return {'kind':'UNKNOWN'} if row is None else {'kind':'STUDENT' if row[0] else 'DEVICE','name':row[2] or row[3]}
def handle(event,db,send):
 if isinstance(event,ProtocolError): print('PROTOCOL_ERROR',str(event));return
 print('EVENT',json.dumps(event,ensure_ascii=False))
 if event['type']=='hello': send(command('PING'))
 if event['type']=='card':
  found=identify(db,event['uid']);print('LOCAL_LOOKUP',json.dumps(found,ensure_ascii=False))
  # LED only acknowledges known UID. It never means a loan was committed.
  send(command('ERROR' if found['kind']=='UNKNOWN' else 'OK'))
def main():
 p=argparse.ArgumentParser(description='Week 2 serial diagnostic gateway. No real transactions or face verification.')
 p.add_argument('--port');p.add_argument('--list-ports',action='store_true');p.add_argument('--simulate',action='store_true')
 p.add_argument('--db',default=str(ROOT/'database/lab_demo.sqlite3'));p.add_argument('--baud',type=int,default=115200)
 p.add_argument('--seconds',type=float,default=0,help='0 runs until Ctrl+C')
 a=p.parse_args();decoder=LineDecoder()
 if a.simulate:
  print('SIMULATION — no hardware, MQTT or face verification')
  for line in [b'{"type":"hello","protocol":1}\n',b'{"type":"card","uid":"A1000001","action":"BORROW"}\n',b'{"type":"card","uid":"D1000001","action":"BORROW"}\n']:
   for event in decoder.feed(line):handle(event,a.db,lambda b:print('SIMULATED_TX',b.decode().strip()))
  return
 try:
  import serial
  from serial.tools import list_ports
 except ImportError: raise SystemExit('Install PySerial: python -m pip install -r gateway/requirements.txt')
 if a.list_ports:
  ports=list(list_ports.comports())
  for port in ports:print(port.device,port.description)
  if not ports: print('NO_SERIAL_PORTS_FOUND')
  return
 if not a.port:p.error('Specify --port COMx, --list-ports or --simulate')
 try:
  with serial.Serial(a.port,a.baud,timeout=0.2,write_timeout=1) as device:
   print('SERIAL_CONNECTED',a.port,a.baud);device.write(command('PING'));start=time.monotonic()
   while not a.seconds or time.monotonic()-start<a.seconds:
    for event in decoder.feed(device.read(device.in_waiting or 1)):handle(event,a.db,device.write)
 except KeyboardInterrupt: print('STOPPED')
 except (serial.SerialException,OSError) as exc: raise SystemExit('SERIAL_ERROR '+str(exc))
if __name__=='__main__':main()
