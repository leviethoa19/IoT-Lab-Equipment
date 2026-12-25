from pathlib import Path
import urllib.request,json,hashlib,re
R=Path(__file__).resolve().parents[1]
base='https://api.github.com/repos/opencv/opencv_zoo/commits/'+next(iter(json.loads((R/'models/manifest.json').read_text()).values()))['commit'])
req=urllib.request.Request(base,headers={'User-Agent':'IoT-Lab-Equipment'})
commit=json.load(urllib.request.urlopen(req))['sha']
manifest={}
for folder,name in [('face_detection_yunet','face_detection_yunet_2023mar.onnx'),('face_recognition_sface','face_recognition_sface_2021dec.onnx')]:
 path=f'models/{folder}/{name}'
 pointer=urllib.request.urlopen(f'https://raw.githubusercontent.com/opencv/opencv_zoo/{commit}/{path}').read().decode()
 expected=re.search(r'oid sha256:([a-f0-9]+)',pointer)[1]
 target=R/'models'/name;target.parent.mkdir(exist_ok=True)
 url=f'https://media.githubusercontent.com/media/opencv/opencv_zoo/{commit}/{path}'
 if not target.exists():urllib.request.urlretrieve(url,target)
 assert hashlib.sha256(target.read_bytes()).hexdigest()==expected
 license_url=f'https://raw.githubusercontent.com/opencv/opencv_zoo/{commit}/models/{folder}/LICENSE'
 try:license_text=urllib.request.urlopen(license_url).read().decode()
 except Exception:license_text='See https://github.com/opencv/opencv_zoo/tree/'+commit+'/models/'+folder
 (R/'models'/(folder+'_LICENSE.txt')).write_text(license_text,encoding='utf-8')
 manifest[name]={'url':url,'sha256':expected,'commit':commit}
(R/'models/manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Official OpenCV model downloads verified.')
