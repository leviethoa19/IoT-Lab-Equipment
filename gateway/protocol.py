"""Bounded JSON-lines decoder. Does not perform borrow/return transactions."""
import json,re
UID=re.compile(r'(?:[0-9A-F]{8}|[0-9A-F]{14}|[0-9A-F]{20})\Z')
class ProtocolError(ValueError): pass
def parse_event(raw):
 try: data=json.loads(raw)
 except (ValueError,UnicodeDecodeError) as exc: raise ProtocolError('INVALID_JSON') from exc
 if not isinstance(data,dict): raise ProtocolError('EXPECTED_OBJECT')
 kind=data.get('type')
 if kind not in {'hello','reader','pong','ack','mode','card','error'}: raise ProtocolError('UNKNOWN_EVENT')
 if kind=='card':
  if not isinstance(data.get('uid'),str) or not UID.fullmatch(data['uid']): raise ProtocolError('INVALID_UID')
  if data.get('action') not in ('BORROW','RETURN'): raise ProtocolError('INVALID_ACTION')
 if kind=='hello' and data.get('protocol')!=1: raise ProtocolError('UNSUPPORTED_PROTOCOL')
 if kind=='mode' and data.get('action') not in ('BORROW','RETURN'): raise ProtocolError('INVALID_ACTION')
 return data
class LineDecoder:
 def __init__(self,limit=512): self.buffer=bytearray();self.limit=limit;self.dropping=False
 def feed(self,data):
  result=[]
  for byte in data:
   if byte==10:
    if self.dropping: result.append(ProtocolError('LINE_TOO_LONG'))
    elif self.buffer:
     try: result.append(parse_event(bytes(self.buffer)))
     except ProtocolError as exc: result.append(exc)
    self.buffer.clear();self.dropping=False
   elif not self.dropping:
    if len(self.buffer)>=self.limit: self.buffer.clear();self.dropping=True
    else: self.buffer.append(byte)
  return result
def command(name):
 if name not in ('PING','OK','ERROR'): raise ProtocolError('INVALID_COMMAND')
 return (name+'\n').encode('ascii')
