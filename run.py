from pathlib import Path
import sys,subprocess,os
if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
R=Path(__file__).resolve().parent
if __name__=='__main__':
 if not (R/'.env').exists():subprocess.run([sys.executable,str(R/'tools/configure.py')],check=True)
 from backend.app import create_app
 import uvicorn
 print('Mở ứng dụng tại http://127.0.0.1:8000 — chỉ chạy trên laptop này.')
 uvicorn.run(create_app(start_hardware=os.environ.get('LAB_CONTAINER')!='1'),host='0.0.0.0' if os.environ.get('LAB_CONTAINER')=='1' else '127.0.0.1',port=8000,log_level='info',access_log=False)
