#!/usr/bin/env python3
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from build_test013b import build,sha,BASE_SHA
def main():
    p=argparse.ArgumentParser();p.add_argument('--baseline',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    base=a.baseline.read_bytes();b=(ROOT/'roms'/'PocketDungeon-Test013-B.gbc').read_bytes();rebuilt,manifest=build(base)
    allowed=set(range(0x134,0x143))|set(range(0x14d,0x150))|set(range(0x3fa3,0x3fa5))|set(range(0x7800,0x780b))|set(range(0x7820,0x7828))|set(range(0x7c07,0x7c12))|set(range(0x7c1f,0x7c2a))|set(range(0x8500,0x8500+manifest['bank2_new_bytes']))
    changes=[i for i,(x,y) in enumerate(zip(base,b)) if x!=y]
    tests={
      'Exact pinned Test013-A SHA256':sha(base)==BASE_SHA,
      'Reproducible build is byte-identical':b==rebuilt,
      'Manifest checksum and symbols reproduced':json.loads((ROOT/'roms'/'PocketDungeon-Test013-B.manifest.json').read_text())==manifest,
      'No changes outside declared patch ranges':all(i in allowed for i in changes),
      'Gate A mapper and bank 2 journal routine byte-identical':b[0x8000:0x83f4]==base[0x8000:0x83f4] and b[0xc000:]==base[0xc000:],
      'MBC5 battery, 8KiB RAM and 64KiB ROM header':len(b)==65536 and b[0x143]==0x80 and b[0x147:0x14a]==bytes([0x1b,1,2]),
      'Nintendo logo and both checksums valid':b[0x104:0x134]==base[0x104:0x134] and (-sum(b[0x134:0x14d])-25)&255==b[0x14d] and (sum(b)-sum(b[0x14e:0x150]))&65535==int.from_bytes(b[0x14e:0x150],'big')}
    checks=[dict(name=k,status='PASS' if v else 'FAIL',detail=v) for k,v in tests.items()]
    out=a.output;out.mkdir(parents=True,exist_ok=True)
    (out/'report.json').write_text(json.dumps({'checks':checks,'changed_bytes':len(changes),'sha256':sha(b),'baseline_sha256':sha(base)},indent=2)+'\n')
    (out/'report.md').write_text('# Test013-B binary integrity\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
    print(tests);return int(not all(tests.values()))
if __name__=='__main__':raise SystemExit(main())
