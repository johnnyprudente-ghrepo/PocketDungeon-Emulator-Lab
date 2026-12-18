#!/usr/bin/env python3
"""Run the exact C production persistence assertions on 014-A, adapting only
the changed control (START then Save then Resume) and diagnostic pause behavior.
The frozen source is hash checked; no original files are edited.
"""
import argparse,hashlib,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
C=ROOT.parent/'phase70c'
if not C.exists():C=ROOT.parent/'test013c'
SOURCE_SHA='bf890decc0953d7b8954d4b8a6968b7d5cebda374fc5616995d447200ab56c22'
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    source=C/'tests/phase70c_persistence.py';raw=source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE_SHA
    s=raw.decode()
    def replace(old,new):
        nonlocal s
        assert s.count(old)==1,old
        s=s.replace(old,new)
    replace('ROOT=Path(__file__).resolve().parents[1]',f'ROOT=Path({str(ROOT)!r})')
    replace("sys.path.insert(0,str(ROOT/'tools'))",f"sys.path.insert(0,{str(C/'tools')!r})\nsys.path.insert(0,str(ROOT/'tools'))")
    replace("ROM='PocketDungeon-Test013-C.gbc'","ROM='PocketDungeon-Test014-A.gbc'\nfrom build_test014a import build as build_candidate")
    replace('assert build(base)[0]==rom',"assert build_candidate(build(base)[0])[0]==rom")
    old=s[s.index('def checkpoint(p):'):s.index('def worker(a):')]
    replace(old,'''def checkpoint(p,held=False):
    wait(p,lambda:p.memory[0xc007]==0)
    old=state(p)['seq'];oldpos=state(p)['position']
    press(p,'start',hold=8,after=12);assert p.memory[0xcf5b]==1
    assert p.memory[0xcf5c]==0 and p.memory[0xcf5e]==0
    press(p,'down',hold=8,after=12);assert p.memory[0xcf5c]==1
    p.button_press('a');frames=wait(p,lambda:state(p)['seq']!=old,120)
    if held:
        tick(p,100);expect(p,seq=old+1)
    p.button_release('a');tick(p,15);expect(p,result=1)
    assert p.memory[0xcf5b]==1
    press(p,'b',hold=8,after=2);wait(p,lambda:p.memory[0xcf5b]==0)
    return frames,oldpos
''')
    replace("p.button_press('start');wait(p,lambda:state(p)['seq']==3);tick(p,100);expect(p,seq=3);p.button_release('start');tick(p,4)","checkpoint(p,held=True);expect(p,seq=3)")
    replace("press(p,'start');expect(p,mode=0)", """press(p,'start');expect(p,mode=0)
                    if p.memory[0xff40]==0x91:
                        # Cold SELECT manual boss diagnostic also opens inventory in the inherited ROM.
                        assert p.memory[0xcf5b]==0
                        press(p,'b');wait(p,lambda:p.memory[0xff40]==0x93)
                        press(p,'start')
                    assert p.memory[0xcf5b]==1;press(p,'b');assert p.memory[0xcf5b]==0""")
    # Midboss check now opens a pause menu; explicitly attempt Save and resume.
    replace("press(p,'start');expect(p,seq=2)","press(p,'start');assert p.memory[0xcf5b]==1 and p.memory[0xcf5e]==1;press(p,'down');press(p,'a');expect(p,seq=2);press(p,'b');assert p.memory[0xcf5b]==0")
    replace("held START, real journal","held Save confirm, real journal")
    replace("# Freeze input and save; held START must produce exactly one commit.","# Freeze input and save; held A must produce exactly one commit.")
    replace("# a short natural run, then let real START serialize the state.","# a short natural run, then let real pause menu Save serialize the state.")
    out=a.output.resolve()
    with tempfile.TemporaryDirectory(prefix='phase80a-persistence-') as td:
        script=Path(td)/'adapted.py';script.write_text(s)
        proc=subprocess.run([sys.executable,str(script),'--output',str(out)])
        if (out/'report.json').exists():
            import json
            r=json.loads((out/'report.json').read_text());r['adapter']={'source_sha256':SOURCE_SHA,'original_assertions':'unchanged except replacing direct hold-START checkpoint with real pause/Save and confirming diagnostic/arena pause release','candidate':True}
            (out/'report.json').write_text(json.dumps(r,indent=2)+'\n')
        return proc.returncode
if __name__=='__main__':raise SystemExit(main())
