#!/usr/bin/env python3
"""Static ROM, freeze and reproducible build assertions."""
import argparse,json,hashlib,sys,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_test014a import BASE_SHA,build,sha
def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    repo=a.repo.resolve();out=a.output;out.mkdir(parents=True,exist_ok=True)
    base=(ROOT/'roms/PocketDungeon-Test013.gbc').read_bytes();candidate=(ROOT/'roms/PocketDungeon-Test014-A.gbc').read_bytes()
    manifest=json.loads((ROOT/'roms/PocketDungeon-Test014-A.manifest.json').read_text())
    frozen=json.loads((ROOT/'frozen-phase70-identities.json').read_text())
    mismatches=[]
    for item in frozen['files']:
        path=repo/item['path']
        if not path.is_file() or sha(path.read_bytes())!=item['sha256'] or path.stat().st_size!=item['bytes']:
            mismatches.append(item['path'])
    rebuilt,meta=build(base)
    allowed=list(manifest['regions'].values())
    changes=[i for i,(a0,b0) in enumerate(zip(base,candidate)) if a0!=b0]
    checks={
        'Exact accepted Test013 ROM':sha(base)==BASE_SHA,
        'Deployed stable ROM identical to included reference':(repo/'phase70c/roms/PocketDungeon-Test013-C.gbc').read_bytes()==base,
        'Reproducible candidate and complete manifest':rebuilt==candidate and meta==manifest,
        'ROM remains 64 KiB CGB MBC5 RAM battery':len(candidate)==65536 and candidate[0x143]==0x80 and candidate[0x147:0x14a]==bytes([0x1b,1,2]),
        'Nintendo logo identical':candidate[0x104:0x134]==base[0x104:0x134],
        'Header checksum':(-sum(candidate[0x134:0x14d])-25)&255==candidate[0x14d],
        'Global checksum':(sum(candidate)-sum(candidate[0x14e:0x150]))&65535==int.from_bytes(candidate[0x14e:0x150],'big'),
        'All changes inside declared patch ranges':all(any(l<=i<r for l,r in allowed) for i in changes),
        'Full original title and schema-v1 journal bank byte identical':candidate[0x8000:0xc000]==base[0x8000:0xc000],
        'Full original legacy bank 1 byte identical':candidate[0x4000:0x8000]==base[0x4000:0x8000],
        'Original fixed save dispatch, prearena and retirement preserved':candidate[0x7e8:0x800]==base[0x7e8:0x800] and candidate[0x3f00:0x3f65]==base[0x3f00:0x3f65],
        'Original bank3 diagnostic signature preserved and new tiles bounded':candidate[0xc000:0xc100]==base[0xc000:0xc100] and manifest['pause_tiles']<128,
        'Frozen Phase 7.0 and 6.3.3 identities intact':not mismatches and len(frozen['files'])==frozen['count'],
    }
    cases=[dict(name=k,status='PASS' if ok else 'FAIL',detail=ok) for k,ok in checks.items()]
    r=dict(checks=cases,rom_sha256=sha(candidate),baseline_sha256=sha(base),frozen_files=frozen['count'],mismatches=mismatches,changed_bytes=len(changes))
    (out/'report.json').write_text(json.dumps(r,indent=2)+'\n');(out/'report.md').write_text('# Phase 8.0-A ROM integrity\n\n'+'\n'.join(f"- {x['status']}: {x['name']}" for x in cases)+'\n')
    print({k:v for k,v in checks.items()});return int(not all(checks.values()))
if __name__=='__main__':raise SystemExit(main())
