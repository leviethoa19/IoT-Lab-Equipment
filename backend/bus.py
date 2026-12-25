"""Two MQTT clients model the station and backend, exchanging authenticated ciphertext."""
import json,threading,time,uuid,ssl
import paho.mqtt.client as mqtt
from cryptography.fernet import Fernet,InvalidToken
class MqttBus:
 def __init__(self,host,port,namespace,key,processor,event,on_response,username='',password=''):
  self.host=host;self.port=port;self.base=namespace;self.fernet=Fernet(key);self.processor=processor;self.event=event;self.on_response=on_response
  self.username=username;self.password=password;self.server_ready=threading.Event();self.station_ready=threading.Event();self.clients=[];self.last_error=''
 def encode(self,data):return self.fernet.encrypt(json.dumps(data,separators=(',',':')).encode())
 def decode(self,raw):
  if len(raw)>16000:raise ValueError('PAYLOAD_TOO_LARGE')
  data=json.loads(self.fernet.decrypt(raw,ttl=300))
  if not isinstance(data,dict):raise ValueError('EXPECTED_OBJECT')
  return data
 @property
 def ready(self):return self.server_ready.is_set() and self.station_ready.is_set()
 def start(self):
  for role,ready,subscription in [('server',self.server_ready,'request'),('station',self.station_ready,'response')]:
   client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='lab-'+role+'-'+uuid.uuid4().hex[:12])
   if self.host not in ('127.0.0.1','localhost'):client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
   if self.username:client.username_pw_set(self.username,self.password)
   def connected(c,u,f,rc,p,ready=ready,subscription=subscription):
    if rc.is_failure:self.last_error=str(rc);return
    c.subscribe(self.base+'/'+subscription,qos=1)
   def subscribed(c,u,mid,reason,p,ready=ready):
    if any(x.is_failure for x in reason):self.last_error='SUBSCRIPTION_DENIED';return
    ready.set();self.event('mqtt','MQTT đã kết nối và đăng ký topic')
   def disconnected(c,u,flags,reason,p,ready=ready):ready.clear()
   def message(c,u,msg,role=role):
    try:
     data=self.decode(msg.payload)
     if role=='server':
      try:result=self.processor(data)
      except ValueError as exc:result={'request_id':data.get('request_id',''),'success':False,'code':str(exc)}
      c.publish(self.base+'/response',self.encode(result),qos=1,retain=False)
     else:self.on_response(data)
    except (InvalidToken,ValueError,TypeError,KeyError):self.event('mqtt_rejected','Đã bỏ qua gói MQTT không hợp lệ')
    except Exception:self.event('mqtt_error','Lỗi xử lý MQTT, kiểm tra nhật ký server')
   client.on_connect=connected;client.on_subscribe=subscribed;client.on_disconnect=disconnected;client.on_message=message
   client.reconnect_delay_set(1,15);client.connect_async(self.host,self.port,keepalive=30);client.loop_start();self.clients.append(client)
 def send(self,data):
  if not self.ready:raise ConnectionError('MQTT_OFFLINE')
  result=self.clients[1].publish(self.base+'/request',self.encode(data),qos=1,retain=False)
  if result.rc!=mqtt.MQTT_ERR_SUCCESS:raise ConnectionError('MQTT_PUBLISH_FAILED')
 def stop(self):
  for c in self.clients:c.disconnect();c.loop_stop()
  self.server_ready.clear();self.station_ready.clear()
