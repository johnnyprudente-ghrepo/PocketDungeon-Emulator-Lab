#!/usr/bin/env python3
"""Test015-B.1: exact preview ROM patch, forgiving root exit chord."""
import argparse,json
from pathlib import Path
from build_test015b import Asm,word,sha,CAMP
P=Path(__file__).resolve().parents[1]
REF=P/'roms/PocketDungeon-Test015-B-Preview.gbc'
OUT=P/'roms/PocketDungeon-Test015-B.1.gbc'
BASE_SHA='c878fa2013b57041b2fafbf20cea9887509d527e473c06a71763ff93687e4109'
FIRST=0xc37b; GRACE=0xc37c; WINDOW=24
def build(base):
 assert sha(base)==BASE_SHA and len(base)==262144,'unexpected preview reference'
 b=bytearray(base);regions={}
 def put(addr,raw,name,old=None):
  if old is None:assert not any(b[addr:addr+len(raw)]),(name,hex(addr))
  else:assert b[addr:addr+len(old)]==old and len(raw)<=len(old),(name,hex(addr))
  b[addr:addr+len(raw)]=raw;regions[name]=[addr,addr+len(raw)]
 # The original input hook runs before the normal dungeon menu dispatcher.
 # For legacy play preserve its exact handoff. Clear pending campaign inputs
 # when away from root, so a chord cannot survive a room transition.
 a=Asm(0x7f30)
 a.load(CAMP);a.e(0xfe,0xa7);a.at(0xc2,0x7860)
 a.load(0xc055);a.e(0xb7);a.j(0xc2,'nonroot')
 a.e(0x3e,0x10,0xe0,0,0xf0,0,0xf0,0,0x2f,0xe6,0xf,0x47) # button nibble
 a.e(0xe6,6,0xfe,6);a.j(0xca,'exit')
 # Cancel a pending single press when the player chooses A or START instead.
 a.e(0x78,0xe6,9);a.j(0xc2,'cancel')
 a.e(0x78,0xe6,6);a.j(0xc3,'grace')
 a.label('nonroot');a.e(0xaf);a.store(FIRST);a.store(GRACE);a.at(0xc3,0x7860)
 assert len(a.code)<=0x40
 a.code.extend(bytes(0x60-len(a.code)))
 a.label('grace')
 a.e(0x47) # B = current B/SELECT state
 a.load(FIRST);a.e(0xb7);a.j(0xc2,'pending')
 a.e(0x78,0xb7);a.at(0xca,0x4937) # no pending and no new press
 a.store(FIRST);a.j(0xc3,'held')
 a.label('pending')
 a.e(0xb0,0xfe,6);a.j(0xca,'exit') # current | remembered
 a.e(0x78,0xb7);a.j(0xc2,'held') # refresh window as long as first is held
 a.load(GRACE);a.e(0xb7);a.j(0xca,'dispatch');a.e(0x3d);a.store(GRACE);a.at(0xc2,0x4937)
 a.label('dispatch');a.load(FIRST);a.e(0x47,0xaf);a.store(FIRST);a.store(GRACE)
 a.e(0x78,0xfe,2);a.at(0xca,0x4927) # existing merchant entry
 a.at(0xc3,0x492f) # existing inventory entry
 a.label('held');a.val(GRACE,WINDOW);a.at(0xc3,0x4937)
 a.label('cancel');a.e(0xaf);a.store(FIRST);a.store(GRACE);a.at(0xc3,0x4937)
 a.label('exit');a.e(0xaf);a.store(FIRST);a.store(GRACE);a.at(0xc3,0x3658)
 raw=a.finish()
 assert len(raw)<=0xd0,len(raw)
 put(0x7f30,raw[:0x40],'root_input_gate',base[0x7f30:0x7f70])
 put(0x7f90,raw[0x60:],'released_button_grace')
 # No pending input may carry across a cold dungeon entry or game-over reload.
 init_off=8*0x4000+3
 assert base[init_off]==0xc3
 target=int.from_bytes(base[init_off+1:init_off+3],'little')
 r=Asm(0x7f00);r.e(0xaf);r.store(FIRST);r.store(GRACE);r.at(0xc3,target)
 put(8*0x4000+0x3f00,r.finish(),'dungeon_entry_reset')
 put(init_off,b'\xc3'+word(0x7f00),'dungeon_init_redirect',base[init_off:init_off+3])
 # Cartridge dimensions/save schema unchanged, recompute global checksum.
 b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
 return bytes(b),dict(build='Test015-B.1 Exit Shortcut Hotfix',base_sha256=BASE_SHA,sha256=sha(b),regions=regions,grace_frames=WINDOW,scope='In-session preview, no native v5 journal')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,default=REF);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
 b,m=build(args.base.read_bytes());args.output.write_bytes(b);args.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'])
