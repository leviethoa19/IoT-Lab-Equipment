"""Connection-only diagnostic. No card or transaction data published."""
from pathlib import Path
import os,threading,ssl
from dotenv import load_dotenv
import paho.mqtt.client as mqtt
R=Path(__file__).resolve().parents[1];load_dotenv(R/'.env')
host=os.environ.get('MQTT_HOST','127.0.0.1');port=int(os.environ.get('MQTT_PORT','18883'))
ready=threading.Event();client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
if host not in ('localhost','127.0.0.1'):client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
if os.environ.get('MQTT_USERNAME'):client.username_pw_set(os.environ['MQTT_USERNAME'],os.environ.get('MQTT_PASSWORD',''))
def connected(c,u,f,rc,p):
 if not rc.is_failure:ready.set()
client.on_connect=connected;client.connect_async(host,port);client.loop_start()
try:
 ok=ready.wait(10);print(host,port,'MQTT_CONNECTED' if ok else 'NO_CONNACK')
finally:client.disconnect();client.loop_stop()
if not ok:raise SystemExit(1)
