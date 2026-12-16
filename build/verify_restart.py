from pathlib import Path
import argparse,json
from build_test012_4e_1 import build
from verify_render_routines import CPU
class JoyCPU(CPU):
 def __init__(self,rom):super().__init__(rom);self.held=False
 def read(self,a):return (0xf7 if self.held else 0xff) if a==0xff00 else super().read(a)
def main():
 p=argparse.ArgumentParser();p.add_argument('--dir',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();rom,m=build((a.dir/'PocketDungeon-Test012.4e.gbc').read_bytes());assert rom==(a.dir/'PocketDungeon-Test012.4e.1.gbc').read_bytes();checks=[]
 def check(n,ok):assert ok,n;checks.append(n)
 c=JoyCPU(rom);c.mem[0xfff1]=255;c.run(0x101,stop=0x150);check('cold boot clears warm marker',c.mem[0xfff1]==0);c.run(0x6700,stop=0x7c00);check('cold diagnostic path retained',c.pc==0x7c00)
 for held in (False,True):
  c=JoyCPU(rom);c.held=held;c.run(0x2acb,stop=0x2c70);check('terminal initial arming '+str(held),c.mem[0xfff0]==int(not held));c.mem[0xc054]=1
  if held:
   c.run(0x2b29,stop=0x2f2);check('held START ignored',c.pc==0x2f2);c.held=False;c.run(0x2b29,stop=0x2f2);check('release arms restart',c.mem[0xfff0]==1)
  c.held=True;c.run(0x2b29,stop=0x150);check('fresh START selects warm initialization '+str(held),c.mem[0xfff1]==1 and c.mem[0xfff0]==0)
  for retry in range(3):
   for addr in (0xc1e0,0xc1e1,0xc05f):c.mem[addr]=3
   c.run(0x6700,stop=0x3800);check(f'warm RNG retry {held}/{retry}',c.mem[0xfff1]==1 and all(c.mem[x]==0 for x in (0xc1e0,0xc1e1,0xc05f)))
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps({'scope':'isolated dispatch instructions, not full game','checks':checks,'PASS':len(checks)},indent=2));print(len(checks),'PASS')
if __name__=='__main__':main()
