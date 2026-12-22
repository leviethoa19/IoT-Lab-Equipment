"""Probe, backup or flash the STM32. No action occurs without a subcommand."""
from pathlib import Path
import argparse,subprocess,os,shutil,datetime
R=Path(__file__).resolve().parent;root=R.parent
p=argparse.ArgumentParser();p.add_argument('action',choices=['probe','backup','flash']);a=p.parse_args()
exe=os.environ.get('OPENOCD') or shutil.which('openocd')
if not exe:
 choices=list((root/'.tools').glob('xpack-openocd-*/bin/openocd.exe'));exe=str(choices[0]) if choices else None
if not exe:raise SystemExit('OpenOCD not found. Run python tools/setup_tools.py or set OPENOCD.')
exe=Path(exe).resolve();scripts=exe.parent.parent/'openocd/scripts'
base=[str(exe)]
if scripts.exists():base+=['-s',str(scripts)]
base+=['-f','board/stm32f429disc1.cfg','-c','adapter speed 1000']
def run(cmd):subprocess.run(base+['-c',cmd],check=True,cwd=root)
if a.action=='probe':run('init; shutdown')
else:
 image=R/'build/station.elf'
 if a.action=='flash' and not image.exists():raise SystemExit('Build firmware first: python firmware/build.py')
 # Preserve internal flash before a firmware write. Fail closed if backup fails.
 backup=root/'.backups'/('before-week2-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.bin')
 backup.parent.mkdir(exist_ok=True)
 run('init; reset halt; dump_image {'+backup.as_posix()+'} 0x08000000 0x200000; reset run; shutdown')
 if backup.stat().st_size!=0x200000:raise SystemExit('Incomplete backup. Firmware was not written.')
 print('Backup:',backup)
 if a.action=='flash':run('program {'+image.as_posix()+'} verify reset exit')
