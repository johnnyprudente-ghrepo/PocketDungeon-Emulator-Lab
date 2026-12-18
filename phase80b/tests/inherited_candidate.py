#!/usr/bin/env python3
"""Execute immutable earlier test logic against 014-B with explicit adapters.
Only candidate ROM identity/header/actual menu LCDC and build chain are adapted.
All original files retained separately and original gate rerun unchanged.
"""
import argparse,hashlib,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent
SOURCE=REPO/'phase80a/tests'
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--suite',choices=['pause','persistence','preflight','boss','effects','doors','visual','restart'],required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    p=SOURCE/('phase80a_pause.py' if a.suite=='pause' else 'phase80a_persistence.py' if a.suite=='persistence' else 'phase80a_frozen.py')
    src=p.read_text()
    # Hard-coded reviewed hashes generated from the accepted exact deployment (see identities).
    import json
    pin=json.loads((ROOT/'frozen-identities.json').read_text())
    assert hashlib.sha256(p.read_bytes()).hexdigest()==pin[str(p.relative_to(REPO))]
    def sub(old,new):
        nonlocal src
        assert src.count(old)==1,(old,src.count(old))
        src=src.replace(old,new)
    src=src.replace('ROOT=Path(__file__).resolve().parents[1]',f'ROOT=Path({str(ROOT)!r})',1)
    if a.suite=='pause':
        sub("CAND=ROOT/'roms/PocketDungeon-Test014-A.gbc'","CAND=ROOT/'roms/PocketDungeon-Test014-B.gbc'")
    elif a.suite=='persistence':
        sub('replace("ROM=\'PocketDungeon-Test013-C.gbc\'","ROM=\'PocketDungeon-Test014-A.gbc\'\\nfrom build_test014a import build as build_candidate")',
            'replace("ROM=\'PocketDungeon-Test013-C.gbc\'","ROM=\'PocketDungeon-Test014-B.gbc\'\\nimport sys\\nsys.path.insert(0,"+repr(str(ROOT.parent/"phase80a/tools"))+")\\nfrom build_test014a import build as build_a\\nsys.path.insert(0,"+repr(str(ROOT/"tools"))+")\\nfrom build_test014b import build as build_candidate")')
        sub('assert build_candidate(build(base)[0])[0]==rom','assert build_candidate(build_a(build(base)[0])[0])[0]==rom')
        # Frozen persistence test recognizes menu via original LCDC 0x91.
        # Signed BG private map uses 0x89; assert exact new value instead.
        src=src.replace('if p.memory[0xff40]==0x91:', 'if p.memory[0xce66] and p.memory[0xff40]==0x89:')
        sub("out=a.output.resolve()","replace('assert p.memory[0xff40]==0x91','assert p.memory[0xff40]==0x89')\n    out=a.output.resolve()")
    else:
        sub('from build_test014a import BASE_SHA as C_SHA,sha,build','from build_test014b import BASE_SHA as C_SHA,sha,build')
        sub("candidate=(ROOT/'roms'/'PocketDungeon-Test014-A.gbc').read_bytes()","candidate=(ROOT/'roms'/'PocketDungeon-Test014-B.gbc').read_bytes()")
        sub("c_rom=(C_ROOT/'roms'/'PocketDungeon-Test013-C.gbc').read_bytes()","c_rom=(ROOT/'roms'/'PocketDungeon-Test014-A.gbc').read_bytes()")
        src=src.replace('len(b)==65536','len(b)==131072').replace('bytes([0x1b,1,2])','bytes([0x1b,2,2])').replace('014-A','014-B')
        # Replacement above intentionally excludes reference path.
        src=src.replace("c_rom=(ROOT/'roms'/'PocketDungeon-Test014-B.gbc').read_bytes()","c_rom=(ROOT/'roms'/'PocketDungeon-Test014-A.gbc').read_bytes()")
    with tempfile.TemporaryDirectory(prefix='phase80b-inherited-') as td:
        script=Path(td)/'run.py';script.write_text(src)
        args=[sys.executable,str(script),'--output',str(a.output.resolve())]
        if a.suite not in ('pause','persistence'):args+=['--suite',a.suite]
        result=subprocess.run(args,cwd=REPO)
        return result.returncode
if __name__=='__main__':raise SystemExit(main())
