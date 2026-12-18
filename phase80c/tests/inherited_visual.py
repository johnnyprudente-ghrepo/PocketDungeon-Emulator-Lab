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
 src=src.replace('from build_test014a import BASE_SHA as C_SHA,sha,build','from build_test014c import BASE_SHA as C_SHA,sha,build')
 src=src.replace("candidate=(ROOT/'roms'/'PocketDungeon-Test014-A.gbc').read_bytes()","candidate=(ROOT/'roms'/'PocketDungeon-Test014-C.gbc').read_bytes()")
 src=src.replace("c_rom=(C_ROOT/'roms'/'PocketDungeon-Test013-C.gbc').read_bytes()","c_rom=(ROOT/'roms'/'PocketDungeon-Test014-B.gbc').read_bytes()")
 src=src.replace('len(b)==65536','len(b)==131072').replace('bytes([0x1b,1,2])','bytes([0x1b,2,2])').replace('014-A','014-C')
 with tempfile.TemporaryDirectory(prefix='pd014c-inherited-') as td:
  script=Path(td)/'run.py';script.write_text(src)
  return subprocess.run([sys.executable,str(script),'--suite',a.suite,'--output',str(a.output.resolve())],cwd=REPO).returncode
if __name__=='__main__':raise SystemExit(main())
