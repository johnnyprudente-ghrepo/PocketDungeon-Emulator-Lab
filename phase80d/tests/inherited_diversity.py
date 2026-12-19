#!/usr/bin/env python3
"""Run C encounter, theme and legacy-import assertions against D. C's exact
v3-only tests run separately on frozen C; D's version-aware suite covers v4.
The mixed-room stress test plans around the new closed chest."""
from pathlib import Path
import sys,hashlib,json,tempfile,subprocess,argparse
P=Path(__file__).resolve().parents[1];ROOT=P.parent
p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
pin=json.loads((P/'frozen-c-identities.json').read_text())
source=ROOT/'phase80c/tests/phase80c_diversity.py'
assert hashlib.sha256(source.read_bytes()).hexdigest()==pin[str(source.relative_to(ROOT))]
s=source.read_text()
s=s.replace('PHASE=Path(__file__).resolve().parents[1]',f'PHASE=Path({str(ROOT/"phase80c")!r})')
s=s.replace("ROM=PHASE/'roms/PocketDungeon-Test014-C.gbc'",f"ROM=Path({str(P/'roms/PocketDungeon-Test014-D.gbc')!r})")
# Exact predecessor C integrity and v3-only journal tests are rerun separately.
# Here only the 4–8 diagnostic, legacy, randomization and mixed stress checks.
lines=[]
for line in s.splitlines():
 if line.startswith("  test(") and any(line.endswith(','+name+')') for name in ('integrity','new_and_save','torn','retire')):continue
 lines.append(line)
s='\n'.join(lines)+'\n'
old="     go(p,target)\n     l,rgt,t,bot=list(p.memory[0xc188:0xc18c])"
new="""     if not ref and p.memory[0xc320]:
      # Key prerequisite; deterministic coordinate fixture, actual pickup.
      p.memory[0xc000]=72;p.memory[0xc001]=56;tick(p,4);assert p.memory[0xc321]==1
     go(p,target)
     l,rgt,t,bot=list(p.memory[0xc188:0xc18c])"""
assert s.count(old)==1;s=s.replace(old,new)
old='     def clear(x,y):return not(l<x<=rgt and t<y<=bot)'
new='     def clear(x,y):return not(l<x<=rgt and t<y<=bot) and not(p.memory[0xc320] and target==p.memory[0xc324] and 64<x<=88 and 64<y<=88)'
assert s.count(old)==1;s=s.replace(old,new)
with tempfile.TemporaryDirectory() as d:
 t=Path(d)/'run.py';t.write_text(s)
 raise SystemExit(subprocess.run([sys.executable,str(t),'--output',str(a.output.resolve())],cwd=ROOT).returncode)
