from pathlib import Path
import uuid
from cryptography.fernet import Fernet
R=Path(__file__).resolve().parents[1]
p=R/'.env'
if not p.exists():
 p.write_text('MQTT_HOST=127.0.0.1\nMQTT_PORT=18883\nMQTT_NAMESPACE=lab/'+uuid.uuid4().hex+'\nMQTT_KEY='+Fernet.generate_key().decode()+'\nMQTT_USERNAME=\nMQTT_PASSWORD=\nSERIAL_PORT=COM5\nFACE_THRESHOLD=0.45\n',encoding='utf-8')
print('Local configuration ready. Secrets were not printed.')
