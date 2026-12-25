"""Select localhost MQTT or the user's explicitly approved public test broker."""
from pathlib import Path
import argparse
from dotenv import dotenv_values,set_key
R=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('mode',choices=['local','public-test','emqx-test']);a=p.parse_args()
if not (R/'.env').exists():raise SystemExit('Run tools/configure.py first')
host,port={'local':('127.0.0.1','18883'),'public-test':('test.mosquitto.org','8886'),'emqx-test':('broker.emqx.io','8883')}[a.mode]
set_key(R/'.env','MQTT_HOST',host);set_key(R/'.env','MQTT_PORT',port)
print('Broker:',host,'port',port,'— restart application to apply.')
