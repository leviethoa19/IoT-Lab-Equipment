"""OpenCV YuNet + SFace 1:1 verification. No camera capture at import or startup."""
import base64,json,threading,uuid
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .db import connect
class FaceError(ValueError):pass
class FaceService:
 def __init__(self,root,db,threshold=.45):
  self.root=Path(root);self.db=db;self.threshold=threshold;self.lock=threading.RLock();self.detector=None;self.recognizer=None
 def ready(self):return all((self.root/'models'/n).exists() for n in ['face_detection_yunet_2023mar.onnx','face_recognition_sface_2021dec.onnx'])
 def _load(self):
  import cv2
  if not self.ready():raise FaceError('MODELS_NOT_READY')
  if self.detector is None:
   self.detector=cv2.FaceDetectorYN.create(str(self.root/'models/face_detection_yunet_2023mar.onnx'),'',(640,480),.9,.3,5000)
   self.recognizer=cv2.FaceRecognizerSF.create(str(self.root/'models/face_recognition_sface_2021dec.onnx'),'')
 def feature(self,image):
  import cv2,numpy as np
  if not isinstance(image,str) or len(image)>3_000_000:raise FaceError('IMAGE_TOO_LARGE')
  try:raw=base64.b64decode(image.split(',')[-1],validate=True)
  except Exception:raise FaceError('INVALID_IMAGE') from None
  if len(raw)>2_000_000:raise FaceError('IMAGE_TOO_LARGE')
  img=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
  if img is None:raise FaceError('INVALID_IMAGE')
  h,w=img.shape[:2]
  if min(h,w)<120 or max(h,w)>1920:raise FaceError('IMAGE_DIMENSIONS')
  with self.lock:
   self._load();self.detector.setInputSize((w,h));_,faces=self.detector.detect(img)
   if faces is None or len(faces)==0:raise FaceError('NO_FACE')
   if len(faces)!=1:raise FaceError('MULTIPLE_FACES')
   if min(faces[0][2:4])<80:raise FaceError('FACE_TOO_SMALL')
   aligned=self.recognizer.alignCrop(img,faces[0]);f=self.recognizer.feature(aligned).reshape(-1).astype(float)
   return f/np.linalg.norm(f)
 def enroll(self,student_id,images,consent):
  import numpy as np
  if not consent:raise FaceError('CONSENT_REQUIRED')
  if len(images)<3 or len(images)>5:raise FaceError('NEED_3_TO_5_IMAGES')
  with self.lock:
   features=[self.feature(x) for x in images]
   if any(float(np.dot(features[0],x))<self.threshold for x in features[1:]):raise FaceError('INCONSISTENT_FACE')
   mean=np.mean(features,axis=0);mean/=np.linalg.norm(mean)
   folder=self.root/'private_faces';folder.mkdir(exist_ok=True)
   target=folder/(uuid.uuid4().hex+'.json');target.write_text(json.dumps(mean.tolist()),encoding='utf-8')
   now=datetime.now(timezone.utc).isoformat();old=None
   try:
    with connect(self.db) as c:
     if not c.execute('SELECT id FROM students WHERE id=?',(student_id,)).fetchone():raise FaceError('UNKNOWN_STUDENT')
     row=c.execute('SELECT embedding_path FROM face_profiles WHERE student_id=?',(student_id,)).fetchone();old=row[0] if row else None
     c.execute('INSERT INTO face_profiles VALUES(?,?,?,?,?,?) ON CONFLICT(student_id) DO UPDATE SET model_name=excluded.model_name,model_version=excluded.model_version,embedding_path=excluded.embedding_path,consent_at=excluded.consent_at,registered_at=excluded.registered_at',(student_id,'SFace','2021dec',str(target.relative_to(self.root)),now,now))
   except Exception:target.unlink(missing_ok=True);raise
   if old:
    p=(self.root/old).resolve()
    if p.is_relative_to(folder.resolve()):p.unlink(missing_ok=True)
 def verify(self,student_id,image,station_id):
  import numpy as np
  with self.lock:
   with connect(self.db) as c:row=c.execute('SELECT embedding_path FROM face_profiles WHERE student_id=?',(student_id,)).fetchone()
   if not row:raise FaceError('FACE_NOT_ENROLLED')
   path=(self.root/row[0]).resolve()
   if not path.is_relative_to((self.root/'private_faces').resolve()):raise FaceError('INVALID_PROFILE_PATH')
   try:template=np.array(json.loads(path.read_text(encoding='utf-8')))
   except (OSError,ValueError):raise FaceError('PROFILE_MISSING') from None
   feature=self.feature(image);score=float(np.dot(template,feature))
   if score<self.threshold:raise FaceError('FACE_MISMATCH')
   proof=uuid.uuid4().hex
   with connect(self.db) as c:
    c.execute('DELETE FROM face_proofs WHERE expires_at<? AND used_request_id IS NULL',(datetime.now(timezone.utc).isoformat(),))
    c.execute('INSERT INTO face_proofs VALUES(?,?,?,?,NULL,?)',(proof,student_id,station_id,(datetime.now(timezone.utc)+timedelta(seconds=90)).isoformat(),score))
   return proof,score
 def delete(self,student_id):
  with self.lock:
   with connect(self.db) as c:
    row=c.execute('SELECT embedding_path FROM face_profiles WHERE student_id=?',(student_id,)).fetchone()
    c.execute('DELETE FROM face_profiles WHERE student_id=?',(student_id,));c.execute('DELETE FROM face_proofs WHERE student_id=? AND used_request_id IS NULL',(student_id,))
   if row:
    path=(self.root/row[0]).resolve()
    if path.is_relative_to((self.root/'private_faces').resolve()):path.unlink(missing_ok=True)
