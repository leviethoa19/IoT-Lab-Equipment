from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from backend.app import create_app
app=create_app(start_hardware=False);schema=app.openapi()
schema['components'].setdefault('securitySchemes',{})['LabSession']={'type':'apiKey','in':'header','name':'X-Lab-Token','description':'Read session token from localhost home page or use Postman Home request.'}
for path,verbs in schema['paths'].items():
 if path.startswith('/api/'):
  for verb,spec in verbs.items():
   if isinstance(spec,dict):spec['security']=[{'LabSession':[]}]
(R/'contracts/openapi.json').write_text(json.dumps(schema,ensure_ascii=False,indent=2),encoding='utf-8')
print('OpenAPI exported without credentials or user data.')
