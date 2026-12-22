import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
from pathlib import Path
from tempfile import TemporaryDirectory
from init_db import initialize
from services import process
import sqlite3
from contextlib import closing
def payload(rid,action,student='A1000001',device='D1000001'):
    return dict(request_id=rid,station_id='station01',action=action,student_uid=student,device_uid=device)
if __name__=='__main__':
    print('DEMO CỤC BỘ — UID và xác minh khuôn mặt đều GIẢ LẬP')
    with TemporaryDirectory() as td:
        db=Path(td)/'demo.sqlite3'; initialize(db)
        requests=[payload('demo-1','BORROW'),payload('demo-1','BORROW'),
                  payload('demo-2','BORROW','A1000002'),payload('demo-3','RETURN','A1000002'),
                  payload('demo-4','RETURN')]
        for req in requests:
            print(req['action'],req['request_id'],process(db,req,allow_simulated_face=True))
        with closing(sqlite3.connect(db)) as c, c:
            print('Số lượt mượn đã lưu:',c.execute('SELECT count(*) FROM loans').fetchone()[0])
            print('Trạng thái cuối:',c.execute('SELECT status FROM device_status WHERE id=1').fetchone()[0])
