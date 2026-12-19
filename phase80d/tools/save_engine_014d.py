"""Transform exact C journal emitter without modifying frozen implementation."""
from pathlib import Path
from types import ModuleType
import sys
BASE=Path(__file__).resolve().parents[2]/'phase80c/tools/save_engine_014c.py'
D=0xc320
def module():
 s=BASE.read_text()
 def rep(old,new):
  nonlocal s
  assert s.count(old)==1,(old,s.count(old))
  s=s.replace(old,new)
 rep('REC_B=0xccf8','REC_B=0xcc80')
 rep('V3REC=RECLEN+8','V3REC=RECLEN+8; D=0xc320; V4PAY=V3PAY+32; V4BODY=V3BODY+32; V4REC=V3REC+32')
 rep('def engine(base,keys_addr,gen_bridge):','def engine(base,keys_addr,gen_bridge):')
 # Restore v3 and v4 metadata; the verified legacy bytes remain unchanged.
 rep("a.load(VER);a.e(0xfe,3);a.j(0xc2,'restore_done')\n    a.de(META);a.at(0x01,8);a.call('copy16');a.val(MIX,1)",
 """a.load(VER);a.e(0xfe,3);a.j(0xda,'restore_done')
    a.de(META);a.at(0x01,8);a.call('copy16');a.val(MIX,1)
    a.load(VER);a.e(0xfe,4);a.j(0xc2,'restore_done')
    a.de(D);a.at(0x01,32);a.call('copy16')""")
 rep("a.label('header_done');a.load(STAGE+4);a.store(VER)",
 """a.label('header_done');a.load(D);a.e(0xb7);a.j(0xca,'header_final');a.val(STAGE+4,4);a.val(STAGE+5,V4PAY&255)
    a.label('header_final');a.load(STAGE+4);a.store(VER)""")
 rep("a.load(VER);a.e(0xfe,3);a.j(0xc2,'crc_stage')\n    a.hl(META);a.at(0x01,8);a.call('copy16');a.j(0xc3,'crc_stage')",
 """a.load(VER);a.e(0xfe,3);a.j(0xda,'crc_stage')
    a.hl(META);a.at(0x01,8);a.call('copy16')
    a.load(VER);a.e(0xfe,4);a.j(0xc2,'crc_stage')
    a.hl(D);a.at(0x01,32);a.call('copy16');a.j(0xc3,'crc_stage')""")
 rep('for off in (BODY+4,V3BODY+4):','for off in (BODY+4,V3BODY+4,V4BODY+4):')
 rep('a.hl(source);a.de(dst);a.at(0x01,V3REC);','a.hl(source);a.de(dst);a.at(0x01,V4REC);')
 rep("a.label('maybe_blank');a.e(0x57);a.at(0x01,V3REC)","a.label('maybe_blank');a.e(0x57);a.at(0x01,V4REC)")
 rep("a.e(0xfe,4);a.j(0xd2,'invalid')\n    a.e(0xfe,3);a.j(0xca,'v3_len')","a.e(0xfe,5);a.j(0xd2,'invalid')\n    a.e(0xfe,4);a.j(0xca,'v4_len');a.e(0xfe,3);a.j(0xca,'v3_len')")
 rep("a.label('v3_len');a.e(0x2a,0xfe,V3PAY&255);a.j(0xc2,'invalid')","a.label('v4_len');a.e(0x2a,0xfe,V4PAY&255);a.j(0xc2,'invalid');a.j(0xc3,'len_hi')\n    a.label('v3_len');a.e(0x2a,0xfe,V3PAY&255);a.j(0xc2,'invalid')")
 rep("a.load(VER);a.e(0xfe,3);a.j(0xc2,'valid')","a.load(VER);a.e(0xfe,3);a.j(0xda,'valid')")
 # Old validators jump valid after checking all room metadata; v4 then checks its tail.
 rep("a.label('valid');a.e(0x3e,1,0xc9)", """a.label('valid');a.load(VER);a.e(0xfe,4);a.j(0xc2,'valid_return')
    a.de(12+V3PAY);a.call('ptr_offset')
    a.e(0x2a,0xfe,1);a.j(0xc2,'invalid') # active
    a.e(0x2a);bound(0,2) # key status
    a.e(0x2a);bound(0,3);a.e(0x47) # root direction
    a.e(0x2a,0x4f,0xb7);a.j(0xca,'invalid');a.load(GRAPHSEL);a.e(0xb9);a.j(0xda,'invalid');a.j(0xca,'invalid')
    # Root direction must actually lead to declared target. Preserve tail HL.
    a.e(0xe5,0xc5);a.de(12+20);a.call('ptr_offset');a.e(0x58,0x16,0,0x19,0x7e,0xc1,0xe1,0xb9);a.j(0xc2,'invalid')
    a.e(0x2a,0x47,0xb7);a.j(0xca,'invalid');a.load(GRAPHSEL);a.e(0xb8);a.j(0xda,'invalid');a.j(0xca,'invalid')
    a.e(0x2a,0x4f,0xb8);a.j(0xca,'invalid');a.e(0xb7);a.j(0xca,'invalid');a.load(GRAPHSEL);a.e(0xb9);a.j(0xda,'invalid');a.j(0xca,'invalid')
    a.e(0x2a,0x47,0xe6,0xe0);a.j(0xc2,'invalid')
    a.e(0xcb,0x50);a.j(0xca,'d_chest_ok');a.e(0x78,0xe6,3,0xfe,3);a.j(0xc2,'invalid')
    a.label('d_chest_ok');a.e(0xcb,0x60);a.j(0xca,'d_secret_ok');a.e(0xcb,0x58);a.j(0xca,'invalid')
    a.label('d_secret_ok');a.e(0x06,25)
    a.label('d_zero_tail');a.e(0x2a,0xb7);a.j(0xc2,'invalid');a.e(0x05);a.j(0xc2,'d_zero_tail')
    a.label('valid_return');a.e(0x3e,1,0xc9)""")
 rep("a.label(name);a.load(VER);a.e(0xfe,3);a.at(op,lo);a.e(0xc0);a.at(op,hi);a.e(0xc9)","a.label(name);a.load(VER);a.e(0xfe,4);a.at(op,hi+32);a.e(0xc8);a.e(0xfe,3);a.at(op,lo);a.e(0xc0);a.at(op,hi);a.e(0xc9)")
 rep("a.label('clear_meta');a.hl(META);a.at(0x01,9);a.call('zero');a.e(0xc9)",
 """a.label('clear_meta');a.hl(META);a.at(0x01,9);a.call('zero')
    a.hl(D);a.at(0x01,40);a.call('zero');a.e(0xc9)""")
 rep("a.label('gen_found');a.e(0x79);a.at(0xcd,gen_bridge);a.val(MIX,1);a.e(0xc9)",
 """a.label('gen_found');a.e(0x79);a.at(0xcd,gen_bridge);a.val(MIX,1)
    a.load(MODE);a.e(0xfe,1,0xc0) # Diagnostics retain exact C behavior.
    a.val(D,1)
    a.load(0xc180);a.e(0xe6,3,0x47)
    a.label('d_dir_loop');a.e(0x78,0x5f,0x16,0);a.hl(0xc1a0);a.e(0x19,0x7e,0xfe,0xff);a.j(0xc2,'d_dir_found');a.e(0x78,0x3c,0xe6,3,0x47);a.j(0xc3,'d_dir_loop')
    a.label('d_dir_found');a.store(D+3);a.e(0x78);a.store(D+2)
    # Select puzzle room from 1..n-1 via seed; secret next cyclic room.
    a.load(0xc19f);a.e(0x06,0)
    a.label('d_div3');a.e(0x04,0xd6,3);a.j(0xc2,'d_div3');a.e(0x05,0x48)
    a.load(0xc180);a.e(0xe6,15)
    a.label('d_mod');a.e(0xb8);a.j(0xda,'d_mod_done');a.e(0x90);a.j(0xc3,'d_mod')
    a.label('d_mod_done');a.e(0x3c);a.store(D+4);a.e(0x3c,0xb9);a.j(0xda,'d_secret_store');a.e(0x3e,1)
    a.label('d_secret_store');a.store(D+5);a.e(0xc9)""")
 m=ModuleType('v4');m.__file__=str(BASE);exec(compile(s,str(BASE),'exec'),m.__dict__);return m
