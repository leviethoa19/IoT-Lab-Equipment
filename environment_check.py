import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
import sys,sqlite3,importlib.util,json
result={'python':sys.version,'sqlite':sqlite3.sqlite_version,'hardware_accessed':False,
 'future_packages':{name:bool(importlib.util.find_spec(name)) for name in ['serial','cv2','fastapi','deepface']}}
print(json.dumps(result,ensure_ascii=False,indent=2))
