import unittest,tempfile,sqlite3,json
from pathlib import Path
from contextlib import closing
from gateway.protocol import LineDecoder,ProtocolError,parse_event,command
from gateway.main import identify,handle
from init_db import initialize
class SerialProtocol(unittest.TestCase):
 def test_fragmented_frame(self):
  d=LineDecoder();self.assertEqual(d.feed(b'{"type":"po'),[])
  self.assertEqual(d.feed(b'ng"}\r\n'),[{'type':'pong'}])
 def test_multiple_frames(self):self.assertEqual(len(LineDecoder().feed(b'{"type":"pong"}\n{"type":"pong"}\n')),2)
 def test_invalid_json_recovers(self):
  result=LineDecoder().feed(b'bad\n{"type":"pong"}\n');self.assertIsInstance(result[0],ProtocolError);self.assertEqual(result[1]['type'],'pong')
 def test_overflow_recovers(self):
  result=LineDecoder(24).feed(b'x'*1000+b'\n{"type":"pong"}\n');self.assertIsInstance(result[0],ProtocolError);self.assertEqual(result[1]['type'],'pong')
 def test_bad_uid(self):
  for uid in ['abc','A1B2','G1000001','a1000001']:
   with self.assertRaises(ProtocolError):parse_event(json.dumps(dict(type='card',uid=uid,action='BORROW')))
 def test_uid_lengths(self):
  for n in (8,14,20):self.assertEqual(parse_event(json.dumps(dict(type='card',uid='A'*n,action='RETURN')))['uid'],'A'*n)
 def test_commands(self):
  self.assertEqual(command('OK'),b'OK\n')
  with self.assertRaises(ProtocolError):command('OK\nERROR')
 def test_unknown_event(self):
  with self.assertRaises(ProtocolError):parse_event('{"type":"transfer"}')
 def test_lookup_and_no_transactions(self):
  with tempfile.TemporaryDirectory() as td:
   db=Path(td)/'db.sqlite3';initialize(db);sent=[]
   self.assertEqual(identify(db,'A1000001')['kind'],'STUDENT')
   self.assertEqual(identify(db,'D1000001')['kind'],'DEVICE')
   handle(dict(type='card',uid='A1000001',action='BORROW'),db,sent.append)
   handle(dict(type='card',uid='FFFFFFFF',action='BORROW'),db,sent.append)
   self.assertEqual(sent,[b'OK\n',b'ERROR\n'])
   with closing(sqlite3.connect(db)) as c:self.assertEqual(c.execute('SELECT count(*) FROM loans').fetchone()[0],0)
 def test_missing_db_not_created(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'absent.db';self.assertEqual(identify(p,'A1000001')['kind'],'UNKNOWN');self.assertFalse(p.exists())
