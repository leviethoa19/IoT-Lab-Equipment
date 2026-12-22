from pathlib import Path
import urllib.request,zipfile,hashlib,json
R=Path(__file__).resolve().parents[1]
tools=R/'.tools'; tools.mkdir(exist_ok=True)
name='xpack-arm-none-eabi-gcc-14.2.1-1.1-win32-x64.zip'
p=tools/name
if not p.exists():
 urllib.request.urlretrieve('https://github.com/xpack-dev-tools/arm-none-eabi-gcc-xpack/releases/download/v14.2.1-1.1/'+name,p)
assert hashlib.sha256(p.read_bytes()).hexdigest()=='0b2d496b383ba578182eb57b3f7d35ff510e36eda56257883b902fa07c3bba55'
compiler=tools/'xpack-arm-none-eabi-gcc-14.2.1-1.1'
if not compiler.exists():
 with zipfile.ZipFile(p) as z: z.extractall(tools)
vendor=R/'firmware/vendor';vendor.mkdir(parents=True,exist_ok=True)
sources={
 'system_stm32f4xx.h':'https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-f4/v2.6.10/Include/system_stm32f4xx.h',
 'stm32f429xx.h':'https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-f4/v2.6.10/Include/stm32f429xx.h',
 'LICENSE_ST.md':'https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-f4/v2.6.10/LICENSE.md',
 'core_cm4.h':'https://raw.githubusercontent.com/ARM-software/CMSIS_5/5.9.0/CMSIS/Core/Include/core_cm4.h',
 'cmsis_version.h':'https://raw.githubusercontent.com/ARM-software/CMSIS_5/5.9.0/CMSIS/Core/Include/cmsis_version.h',
 'cmsis_compiler.h':'https://raw.githubusercontent.com/ARM-software/CMSIS_5/5.9.0/CMSIS/Core/Include/cmsis_compiler.h',
 'cmsis_gcc.h':'https://raw.githubusercontent.com/ARM-software/CMSIS_5/5.9.0/CMSIS/Core/Include/cmsis_gcc.h',
 'mpu_armv7.h':'https://raw.githubusercontent.com/ARM-software/CMSIS_5/5.9.0/CMSIS/Core/Include/mpu_armv7.h',
 'LICENSE_ARM.txt':'https://raw.githubusercontent.com/ARM-software/CMSIS_5/5.9.0/LICENSE.txt'}
manifest={}
for name,url in sources.items():
 target=vendor/name
 if not target.exists(): urllib.request.urlretrieve(url,target)
 manifest[name]={'url':url,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
(vendor/'sources.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Toolchain and CMSIS ready.')

name='xpack-openocd-0.12.0-7-win32-x64.zip'
base='https://github.com/xpack-dev-tools/openocd-xpack/releases/download/v0.12.0-7/'
p=tools/name
if not p.exists(): urllib.request.urlretrieve(base+name,p)
expected=urllib.request.urlopen(base+name+'.sha').read().decode().split()[0]
assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
if not (tools/'xpack-openocd-0.12.0-7').exists():
 with zipfile.ZipFile(p) as z: z.extractall(tools)
print('OpenOCD ready. No hardware accessed.')
