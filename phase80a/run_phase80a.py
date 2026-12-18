#!/usr/bin/env python3
"""Run all Phase 8.0-A suites locally or in CI, without editing frozen sources.
Run from the repo root (phase70, phase70b, phase70c, phase80a siblings).
"""
import argparse,subprocess,sys,tempfile
from pathlib import Path
PHASE=Path(__file__).resolve().parent
ROOT=PHASE.parent
SUITES=('preflight','boss','effects','doors','visual','restart')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--part',choices=('all','stable','candidate','summary'),default='all');ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    failed=[]
    def run(path,*args,log=None):
        cmd=[sys.executable,str(ROOT/path),*map(str,args)]
        print('RUN',*cmd,flush=True)
        if log:
            log.parent.mkdir(parents=True,exist_ok=True)
            with log.open('w') as f:r=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
            print(log.read_text(),end='')
        else:r=subprocess.run(cmd,cwd=ROOT)
        if r.returncode:failed.append(path)
    if a.part in ('all','stable'):
        stable=out/'stable-gate';stable.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='phase80a-rebuild-') as td:
            aa=Path(td)/'a.gbc';bb=Path(td)/'b.gbc'
            run('phase70/build/build_test013a.py','--base',ROOT/'phase70/roms/PocketDungeon-Test012.4f.1.gbc','--output',aa)
            if not aa.is_file() or aa.read_bytes()!=(ROOT/'phase70/roms/PocketDungeon-Test013-A.gbc').read_bytes():failed.append('Rebuild A')
            else:
                run('phase70b/tools/build_test013b.py','--base',aa,'--output',bb)
                if not bb.is_file() or bb.read_bytes()!=(ROOT/'phase70b/roms/PocketDungeon-Test013-B.gbc').read_bytes():failed.append('Rebuild B')
        run('phase70c/tests/phase70c_frozen.py','--verify-repository',ROOT)
        run('phase70c/tests/phase70c_integrity.py','--baseline',ROOT/'phase70b/roms/PocketDungeon-Test013-B.gbc','--output',stable/'integrity')
        run('phase70c/tests/phase70c_persistence.py','--output',stable/'persistence')
        run('phase70b/tests/phase70b_integrity.py','--baseline',ROOT/'phase70/roms/PocketDungeon-Test013-A.gbc','--output',stable/'baseline/integrity')
        run('phase70b/tests/phase70b_menu.py','--baseline',ROOT/'phase70/roms/PocketDungeon-Test013-A.gbc','--output',stable/'baseline/menu')
        run('phase70b/tests/phase70b_persistence.py','--output',stable/'baseline/live')
        run('phase70/build/verify_test013a.py','--rom-dir',ROOT/'phase70/roms','--output',stable/'baseline/routines')
        run('phase70/frozen/tests/test_phase631_helpers.py',log=stable/'helpers.log')
        run('phase70/frozen/tests/test_phase633_oracles.py',log=stable/'oracles.log')
        for s in SUITES:run('phase70c/tests/phase70c_frozen.py','--suite',s,'--output',stable/'frozen'/s)
        run('phase70c/tests/phase70c_summary.py','--root',stable)
    if a.part in ('all','candidate'):
        run('phase80a/tests/phase80a_integrity.py','--repo',ROOT,'--output',out/'integrity')
        run('phase80a/tests/phase80a_pause.py','--output',out/'pause')
        run('phase80a/tests/phase80a_persistence.py','--output',out/'persistence')
        for s in SUITES:run('phase80a/tests/phase80a_frozen.py','--suite',s,'--output',out/'frozen'/s)
        run('phase80a/tests/phase80a_integrity.py','--repo',ROOT,'--output',out/'integrity')
    if a.part in ('all','summary'):run('phase80a/tests/phase80a_summary.py','--root',out)
    if failed:print('FAILED COMMANDS:',failed)
    return int(bool(failed))
if __name__=='__main__':raise SystemExit(main())
