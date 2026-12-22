import unittest
from gateway.protocol import LineDecoder,command
try:import serial
except ImportError:serial=None
@unittest.skipIf(serial is None,'PySerial not installed; run tests with .venv/Scripts/python.exe')
class PySerialLoopback(unittest.TestCase):
 def test_json_line_over_transport(self):
  with serial.serial_for_url('loop://',timeout=1) as port:
   frame=b'{"type":"card","uid":"A1000001","action":"BORROW"}\n'
   port.write(frame);decoder=LineDecoder();result=[]
   for _ in range(len(frame)):
    chunk=port.read(1)
    if not chunk:break
    result.extend(decoder.feed(chunk))
   self.assertEqual(result,[dict(type='card',uid='A1000001',action='BORROW')])
 def test_command_transport(self):
  with serial.serial_for_url('loop://',timeout=1) as port:
   port.write(command('PING'));self.assertEqual(port.read(5),b'PING\n')
