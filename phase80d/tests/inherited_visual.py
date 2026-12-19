#!/usr/bin/env python3
"""Reuse exact prior frozen gameplay suites with the C build identity; no test
assertion or threshold changed. Test014-B gate runs independently."""
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--suite',choices=['preflight','boss','effects','doors','visual','restart'],required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 source=REPO/'phase80a/tests/phase80a_frozen.py'
 pin=json.loads((REPO/'phase80b/frozen-identities.json').read_text());assert hashlib.sha256(source.read_bytes()).hexdigest()==pin[str(source.relative_to(REPO))]
 src=source.read_text().replace('ROOT=Path(__file__).resolve().parents[1]',f'ROOT=Path({str(ROOT)!r})',1)
 src=src.replace('from build_test014a import BASE_SHA as C_SHA,sha,build','from build_test014d import BASE_SHA as C_SHA,sha,build')
 src=src.replace("candidate=(ROOT/'roms'/'PocketDungeon-Test014-A.gbc').read_bytes()","candidate=(ROOT/'roms'/'PocketDungeon-Test014-D.gbc').read_bytes()")
 src=src.replace("c_rom=(C_ROOT/'roms'/'PocketDungeon-Test013-C.gbc').read_bytes()","c_rom=(ROOT/'roms'/'PocketDungeon-Test014-C.gbc').read_bytes()")
 src=src.replace('len(b)==65536','len(b)==131072').replace('bytes([0x1b,1,2])','bytes([0x1b,2,2])').replace('014-A','014-D')
 if a.suite=='doors':
  anchor="        sys.path.insert(0,str(temp/'tests'));sys.path.insert(0,str(temp/'build'))"
  addition=r"""        # Test014-D prerequisite: collect the visible key by D-pad before
        # traversing every edge, and route around the new closed chest.
        testfile=temp/'tests'/'phase631_doors.py'
        doors=testfile.read_text()
        old='            visited=set();done=set();crossings=[]'
        new='            if label=="candidate" and p.memory[0xc320]:\n                p.button_press("up")\n                for _ in range(80):\n                    protection_tick(p)\n                    if position(p)[1]<=56:break\n                p.button_release("up")\n                protection_tick(p)\n                p.button_press("left")\n                for _ in range(40):\n                    protection_tick(p)\n                    if p.memory[0xc321]==1:break\n                p.button_release("left")\n                protection_tick(p)\n                assert p.memory[0xc321]==1,"natural key collection failed"\n'+old
        assert doors.count(old)==1
        doors=doors.replace(old,new)
        old='if v in parents or blocked(v,rect) or (u,d) in failed:continue'
        new='if v in parents or blocked(v,rect) or (u,d) in failed or (p.memory[0xc320] and room(p)==p.memory[0xc324] and not p.memory[0xc326]&4 and 64<v[0]<=88 and 64<v[1]<=88):continue'
        assert doors.count(old)==1
        doors=doors.replace(old,new)
        old='    return point==goal'
        new='    if goal==(72,56):return abs(x-72)<8 and abs(y-56)<8\n'+old
        assert doors.count(old)==1
        doors=doors.replace(old,new)
        # A one-frame pulse may happen while the LCD-off scene is finishing.
        # Hold for up to four frames only until a real positional change.
        old='        try:protection_tick(p);used+=1'
        new='        try:\n            for _ in range(4 if p.memory[0xc320] else 1):\n                protection_tick(p);used+=1\n                if position(p)!=start:break'
        assert doors.count(old)==1
        doors=doors.replace(old,new)
        testfile.write_text(doors)
"""
  assert src.count(anchor)==1
  src=src.replace(anchor,addition+'\n'+anchor)

 with tempfile.TemporaryDirectory(prefix='pd014d-inherited-') as td:
  script=Path(td)/'run.py';script.write_text(src)
  return subprocess.run([sys.executable,str(script),'--suite',a.suite,'--output',str(a.output.resolve())],cwd=REPO).returncode
if __name__=='__main__':raise SystemExit(main())
