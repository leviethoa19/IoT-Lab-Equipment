"""Build firmware with GNU Arm GCC. Does not flash or touch hardware."""
from pathlib import Path
import subprocess,os,shutil,sys,json,hashlib
R=Path(__file__).resolve().parent;root=R.parent
gcc=os.environ.get('ARM_GCC') or shutil.which('arm-none-eabi-gcc')
if not gcc:
 candidates=list((root/'.tools').glob('*/bin/arm-none-eabi-gcc.exe'))
 gcc=str(candidates[0]) if candidates else None
if not gcc: raise SystemExit('Set ARM_GCC to arm-none-eabi-gcc executable, or add its bin directory to PATH.')
gcc=Path(gcc);out=R/'build';out.mkdir(exist_ok=True)
flags=['-mcpu=cortex-m4','-mthumb','-mfpu=fpv4-sp-d16','-mfloat-abi=hard','-Os','-g3','-std=c11','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections','-I'+str(R/'vendor'),'-I'+str(R/'src')]
objects=[]
for src in sorted((R/'src').glob('*.c')):
 obj=out/(src.stem+'.o'); subprocess.run([str(gcc),*flags,'-c',str(src),'-o',str(obj)],check=True);objects.append(str(obj))
elf=out/'station.elf'
subprocess.run([str(gcc),*flags,*objects,'-T'+str(R/'stm32f429.ld'),'-nostartfiles','--specs=nano.specs','--specs=nosys.specs','-Wl,--gc-sections','-Wl,-Map='+str(out/'station.map'),'-o',str(elf)],check=True)
suffix='.exe' if gcc.suffix=='.exe' else ''
for fmt,ext in [('binary','bin'),('ihex','hex')]:
 subprocess.run([str(gcc.parent/('arm-none-eabi-objcopy'+suffix)),'-O',fmt,str(elf),str(out/('station.'+ext))],check=True)
size=subprocess.run([str(gcc.parent/('arm-none-eabi-size'+suffix)),str(elf)],capture_output=True,text=True,check=True).stdout
print(size)
version=subprocess.run([str(gcc),'--version'],capture_output=True,text=True,check=True).stdout.splitlines()[0]
(out/'build-report.json').write_text(json.dumps({'compiler':version,'size':size,'hardware_tested':False,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob('station.*') if p.suffix in ('.elf','.bin','.hex')}},indent=2),encoding='utf-8')
