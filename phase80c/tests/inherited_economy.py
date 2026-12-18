#!/usr/bin/env python3
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 orig=REPO/'phase80b/tests/phase80b_economy.py';src=orig.read_text()
 src=src.replace('ROOT=Path(__file__).resolve().parents[1]',f'ROOT=Path({str(ROOT)!r})',1)
 src=src.replace("from build_test014b import build,sha,PRICES,PAGE,SEL,NOTICE,ACTIVE","sys.path.insert(0,str(REPO/'phase80b/tools'))\nfrom build_test014b import sha,PRICES,PAGE,SEL,NOTICE,ACTIVE\nfrom build_test014c import build")
 src=src.replace("ROM=ROOT/'roms/PocketDungeon-Test014-B.gbc'; BASE=ROOT/'roms/PocketDungeon-Test014-A.gbc'","ROM=ROOT/'roms/PocketDungeon-Test014-C.gbc'; BASE=REPO/'phase80b/roms/PocketDungeon-Test014-A.gbc'; BASE_B=ROOT/'roms/PocketDungeon-Test014-B.gbc'")
 src=src.replace("(ROOT/'assets/runtime-scroll.json')","(REPO/'phase80b/assets/runtime-scroll.json')")
 src=src.replace("assert build(base)[0]==rom","assert build(BASE_B.read_bytes())[0]==rom")
 src=src.replace("      def integrity():\n","      def integrity():\n        base=BASE_B.read_bytes()\n")
 src=src.replace("else:b[off+4]=3","else:b[off+4]=4")
 with tempfile.TemporaryDirectory(prefix='pd014c-economy-') as td:
  s=Path(td)/'run.py';s.write_text(src)
  return subprocess.run([sys.executable,str(s),'--output',str(a.output.resolve())],cwd=REPO).returncode
if __name__=='__main__':raise SystemExit(main())
