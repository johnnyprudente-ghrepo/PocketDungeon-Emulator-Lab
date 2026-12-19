#!/usr/bin/env python3
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 orig=REPO/'phase80a/tests/phase80a_pause.py';pin=json.loads((REPO/'phase80b/frozen-identities.json').read_text());assert hashlib.sha256(orig.read_bytes()).hexdigest()==pin[str(orig.relative_to(REPO))]
 src=orig.read_text().replace('ROOT=Path(__file__).resolve().parents[1]',f'ROOT=Path({str(ROOT)!r})',1)
 src=src.replace("CAND=ROOT/'roms/PocketDungeon-Test014-A.gbc'","CAND=ROOT/'roms/PocketDungeon-Test014-D.gbc'")
 src=src.replace('from phase631_capture import read_vram',"""from phase631_capture import read_vram
import zlib
def parse(raw,i):
    # Existing assertions concern canonical 268-byte fields; v3 checks
    # actual longer CRC and commit marker before exposing that same prefix.
    off=i*4096;h=raw[off:off+12]
    assert h[:4]==b'PDSV' and h[4] in (1,2,3,4)
    n=int.from_bytes(h[5:7],'little')
    assert n==(308 if h[4]==4 else 276 if h[4]==3 else 268)
    raw=raw[off:off+12+n+5]
    assert raw[-1]==165 and zlib.crc32(raw[:-5])==int.from_bytes(raw[-5:-1],'little')
    return int.from_bytes(h[8:12],'little'),h[7],raw[12:280]
""")
 # Baseline helper checkpoint used with Test013-C (direct START); left untouched.
 with tempfile.TemporaryDirectory(prefix='pd014d-pause-') as td:
  s=Path(td)/'run.py';s.write_text(src)
  return subprocess.run([sys.executable,str(s),'--output',str(a.output.resolve())],cwd=REPO).returncode
if __name__=='__main__':raise SystemExit(main())
