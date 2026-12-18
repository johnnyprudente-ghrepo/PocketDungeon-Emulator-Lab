#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from build_test013c import *
def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    base=a.baseline.read_bytes();rom=(ROOT/'roms'/'PocketDungeon-Test013-C.gbc').read_bytes()
    manifest=json.loads((ROOT/'roms'/'PocketDungeon-Test013-C.manifest.json').read_text())
    rebuilt,meta=build(base)
    # Only declared hooks, header, fixed code, moved probe addresses and title/save bank may differ.
    allowed=[(0x134,0x143),(0x14d,0x150),(0x75d,0x800),(0x3f00,0x3f80),(0x8500,0xc000)]
    allowed += [(x,x+3) for x in (0x400,0x3266,0x6b4b,0x2acb,0x2bf4)]
    allowed += [(x,x+1) for x in (0x80e8,0x80f9,0x828c,0x8291,0x8377)]
    changes=[i for i,(x,y) in enumerate(zip(base,rom)) if x!=y]
    cases={
      'Exact accepted B checksum':sha(base)==BASE_SHA,
      'Reproducible candidate and exact manifest':rebuilt==rom and meta==manifest,
      '64 KiB CGB MBC5+RAM+BATTERY':len(rom)==65536 and rom[0x143]==0x80 and rom[0x147:0x14a]==bytes([0x1b,1,2]),
      'Nintendo logo identical':rom[0x104:0x134]==base[0x104:0x134],
      'Header checksum':(-sum(rom[0x134:0x14d])-25)&255==rom[0x14d],
      'Global checksum':(sum(rom)-sum(rom[0x14e:0x150]))&65535==int.from_bytes(rom[0x14e:0x150],'big'),
      'All changed bytes confined to declared patches':all(any(l<=i<r for l,r in allowed) for i in changes),
      'Payload size and fixed journal boundaries':PAYLEN==268 and RECLEN==285 and len({i for x,n in [(0,RECLEN),(4096,RECLEN),(2048,21),(6144,21)] for i in range(x,x+n) if 0<=i<8192})==2*RECLEN+42,
      'Bank 3 signature and combat artwork preserved':rom[0xc000:]==base[0xc000:] and rom[0x380d:0x3efd]==base[0x380d:0x3efd],
      'Existing graph and arena data preserved':rom[0x6500:0x6a00]==base[0x6500:0x6a00] and rom[0x6b4e:0x7800]==base[0x6b4e:0x7800]}
    checks=[dict(name=k,status='PASS' if v else 'FAIL',detail=v) for k,v in cases.items()]
    a.output.mkdir(parents=True,exist_ok=True)
    r=dict(rom_sha256=sha(rom),baseline_sha256=sha(base),changed_bytes=len(changes),checks=checks)
    (a.output/'report.json').write_text(json.dumps(r,indent=2)+'\n');(a.output/'report.md').write_text('# Phase 7.0-C integrity\n\n'+'\n'.join(f"- {x['status']}: {x['name']}" for x in checks)+'\n')
    print(r);return int(not all(cases.values()))
if __name__=='__main__':raise SystemExit(main())
