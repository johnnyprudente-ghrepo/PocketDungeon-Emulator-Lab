"""Live PyBoy API and synchronized renderer gate; no ROM or VRAM writes."""
import argparse,json,traceback
from pathlib import Path
from importlib.metadata import version
from phase63_visual import BUILDS
from phase631_capture import read_vram,signature,paired_capture,metrics,pixel_ok,match_logical
from phase631_effects import boot,sword_pin

def main():
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a=a.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True)
    checks=[]
    for label,(suffix,sha) in BUILDS.items():
        try:
            with boot(Path(__file__).resolve().parents[1]/'roms'/f'PocketDungeon-Test012.{suffix}.gbc') as p:
                for bank in (0,1):
                    data=read_vram(p,bank)
                    assert len(data)==8192 and data[-1]==p.memory[bank,0x9fff]
                    assert data[:16]==bytes(p.memory[bank,0x8000:0x8010])
                signature(p)
                checks.append(dict(name=label+' complete bank reads',status='PASS'))
                pair=paired_capture(p,sword_pin(1,0),out,label+'-sword')
                ids,missing=match_logical(p,[19],pair);c=metrics(pair,ids)
                assert len(ids)==1 and not missing and pixel_ok(c),c
                checks.append(dict(name=label+' live synchronized sword capture',status='PASS',detail=c))
        except Exception:checks.append(dict(name=label+' preflight',status='FAIL',detail=traceback.format_exc()))
    report=dict(pyboy=version('pyboy'),checks=checks)
    (out/'report.json').write_text(json.dumps(report,indent=2));(out/'report.md').write_text('# Live preflight\n\n'+ '\n'.join(f"- {c['status']}: {c['name']}" for c in checks))
    print(json.dumps(report,indent=2));return int(any(c['status']=='FAIL' for c in checks))
if __name__=='__main__':raise SystemExit(main())
