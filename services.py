import sys
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
"""Xử lý giao dịch nguyên tử, chống lặp và kiểm tra bằng chứng xác minh."""
import sqlite3,json
from datetime import datetime,timedelta,timezone
def process(db, payload, *, allow_simulated_face=False):
    required={'request_id','station_id','action','student_uid','device_uid'}
    if not required.issubset(payload) or set(payload)-required-{'face_proof_id'} or any(not isinstance(v,str) or not v.strip() for v in payload.values()):
        raise ValueError('Yêu cầu cần 5 trường chuỗi nghiệp vụ và tùy chọn face_proof_id')
    if payload['action'] not in ('BORROW','RETURN'):
        raise ValueError('Action không hợp lệ')
    data=dict(payload)
    for key in ('student_uid','device_uid'):
        data[key]=data[key].upper().replace(' ','').replace(':','')
        if not data[key] or any(c not in '0123456789ABCDEF' for c in data[key]):
            raise ValueError('UID không hợp lệ')
    canonical=json.dumps(data,sort_keys=True,separators=(',',':'))
    now=datetime.now(timezone.utc); stamp=now.isoformat(timespec='microseconds')
    conn=sqlite3.connect(db,timeout=10); conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        conn.execute('BEGIN IMMEDIATE')
        old=conn.execute('SELECT * FROM requests WHERE request_id=?',(data['request_id'],)).fetchone()
        if old:
            if old['payload_json']!=canonical:
                raise ValueError('REQUEST_ID_CONFLICT')
            return json.loads(old['response_json'])
        s=conn.execute('SELECT s.* FROM students s JOIN rfid_tags t ON t.student_id=s.id WHERE t.uid=?',(data['student_uid'],)).fetchone()
        d=conn.execute('SELECT d.* FROM devices d JOIN rfid_tags t ON t.device_id=d.id WHERE t.uid=?',(data['device_uid'],)).fetchone()
        loan=None; code='OK'; proof=None
        if data.get('face_proof_id'):
            proof=conn.execute('SELECT * FROM face_proofs WHERE id=?',(data['face_proof_id'],)).fetchone()
        if not s: code='UNKNOWN_STUDENT'
        elif not d: code='UNKNOWN_DEVICE'
        else:
            loan=conn.execute('SELECT * FROM loans WHERE device_id=? AND returned_at IS NULL',(d['id'],)).fetchone()
            if data['action']=='BORROW':
                if not s['active']: code='STUDENT_DISABLED'
                elif loan: code='DEVICE_UNAVAILABLE'
                elif d['maintenance']: code='DEVICE_MAINTENANCE'
                elif not allow_simulated_face and (not proof or proof['student_id']!=s['id'] or proof['station_id']!=data['station_id'] or proof['expires_at']<=stamp or proof['used_request_id'] is not None): code='FACE_VERIFICATION_REQUIRED'
            else:
                if not loan: code='NO_OPEN_LOAN'
                elif loan['student_id']!=s['id']: code='WRONG_BORROWER'
        result={'request_id':data['request_id'],'success':code=='OK','code':code}
        if code=='OK':
            result['verification_mode']=('SIMULATED' if allow_simulated_face else 'FACE_1_TO_1') if data['action']=='BORROW' else 'NOT_REQUIRED'
        conn.execute('INSERT INTO requests VALUES(?,?,?,?,?)',(data['request_id'],data['station_id'],canonical,json.dumps(result),stamp))
        if code=='OK' and data['action']=='BORROW':
            conn.execute("INSERT INTO loans(student_id,device_id,borrowed_at,due_at,borrow_request_id,verification_mode) VALUES(?,?,?,?,?,?)",
                         (s['id'],d['id'],stamp,(now+timedelta(days=7)).isoformat(timespec='microseconds'),data['request_id'],'SIMULATED' if allow_simulated_face else 'FACE_1_TO_1'))
            if proof and not allow_simulated_face:
                conn.execute('UPDATE face_proofs SET used_request_id=? WHERE id=?',(data['request_id'],proof['id']))
        elif code=='OK':
            conn.execute('UPDATE loans SET returned_at=?,return_request_id=? WHERE id=?',(stamp,data['request_id'],loan['id']))
        conn.execute('INSERT INTO event_logs(request_id,event_type,message,created_at) VALUES(?,?,?,?)',(data['request_id'],data['action'],code,stamp))
        conn.commit(); return result
    except Exception:
        conn.rollback(); raise
    finally:
        conn.close()
