import unittest,tempfile,asyncio,socket,uuid
from pathlib import Path
from datetime import datetime,timedelta,timezone
from cryptography.fernet import Fernet
from amqtt.broker import Broker
from backend.db import migrate,connect
from backend.bus import MqttBus
from services import process
from demo import payload
class MqttIntegration(unittest.IsolatedAsyncioTestCase):
 async def test_encrypted_roundtrip_duplicate_return(self):
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  broker=Broker({'listeners':{'default':{'type':'tcp','bind':'127.0.0.1:'+str(port)}},'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
  await broker.start()
  try:
   with tempfile.TemporaryDirectory() as td:
    db=Path(td)/'test.db';migrate(db);responses=[]
    bus=MqttBus('127.0.0.1',port,'test/'+uuid.uuid4().hex,Fernet.generate_key(),lambda p:process(db,p),lambda *a:None,responses.append)
    bus.start()
    try:
     for _ in range(50):
      if bus.ready:break
      await asyncio.sleep(.1)
     self.assertTrue(bus.ready)
     with connect(db) as c:c.execute('INSERT INTO face_proofs VALUES(?,?,?,?,NULL,?)',('fixture-proof',1,'station01',(datetime.now(timezone.utc)+timedelta(seconds=90)).isoformat(),.9))
     async def send(p):
      n=len(responses);bus.send(p)
      for _ in range(50):
       if len(responses)>n:return responses[-1]
       await asyncio.sleep(.1)
      self.fail('MQTT_TIMEOUT')
     p=payload('borrow-1','BORROW');p['face_proof_id']='fixture-proof'
     first=await send(p);self.assertTrue(first['success']);self.assertEqual(await send(p),first)
     self.assertTrue((await send(payload('return-1','RETURN')))['success'])
     with connect(db) as c:
      self.assertEqual(c.execute('SELECT count(*) FROM loans').fetchone()[0],1)
      self.assertEqual(c.execute('SELECT status FROM device_status WHERE id=1').fetchone()[0],'AVAILABLE')
    finally:await asyncio.to_thread(bus.stop)
  finally:await broker.shutdown()
