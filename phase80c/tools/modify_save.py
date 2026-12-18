"""Generate the v3 engine from the frozen, auditable v2 assembly source."""
from pathlib import Path
def make(source):
 s=source
 def rep(old,new,n=1):
  nonlocal s
  assert s.count(old)>=n,old
  s=s.replace(old,new,n)
 rep('STAGE=0xc400; REC_A=0xcb00; REC_B=0xcd00','STAGE=0xc400; REC_A=0xcb00; REC_B=0xccf8\nMETA=0xc1c0; MIX=0xc1c8; VER=0xc1cc; V3PAY=PAYLEN+8; V3BODY=BODY+8; V3REC=RECLEN+8')
 rep('def engine(base,keys_addr):','def engine(base,keys_addr,gen_bridge):')
 rep("a.e(0xfe,3);a.j(0xca,'retire')","a.e(0xfe,4);a.j(0xca,'generate');a.e(0xfe,3);a.j(0xca,'retire')")
 rep("a.load(RESUME);a.e(0xb7);a.j(0xca,'save_active')","a.load(RESUME);a.e(0xb7);a.j(0xca,'new_run')")
 rep("a.call('selected_ptr');a.de(12);a.e(0x19)","a.call('clear_meta');a.call('selected_ptr');a.de(4);a.e(0x19,0x7e);a.store(VER);a.de(8);a.e(0x19)")
 rep("    # Derived rendering", """    a.load(VER);a.e(0xfe,3);a.j(0xc2,'restore_done')
    a.de(META);a.at(0x01,8);a.call('copy16');a.val(MIX,1)
    a.label('restore_done')
    # Derived rendering""")
 rep("    a.label('save_active');", """    a.label('new_run');a.call('generate')
    a.label('save_active');""")
 rep("a.label('version_done')","""a.label('version_done')
    a.load(MIX);a.e(0xb7);a.j(0xca,'header_done');a.val(STAGE+4,3);a.val(STAGE+5,V3PAY&255)
    a.label('header_done');a.load(STAGE+4);a.store(VER)""")
 rep("    a.j(0xc3,'crc_stage')\n    a.label('zero_payload');a.hl(STAGE+12);a.at(0x01,PAYLEN);a.call('zero')","""    a.load(VER);a.e(0xfe,3);a.j(0xc2,'crc_stage')
    a.hl(META);a.at(0x01,8);a.call('copy16');a.j(0xc3,'crc_stage')
    a.label('zero_payload');a.hl(STAGE+12);a.call('payload_bc');a.call('zero')""")
 rep("a.at(0x01,BODY);a.call('crc32')","a.call('body_bc');a.call('crc32')",2)
 rep("a.hl(CRC);a.de(STAGE+BODY);a.at(0x01,4);a.call('copy16');a.val(STAGE+BODY+4,0xa5)","a.hl(STAGE);a.call('body_de');a.e(0x19,0x54,0x5d);a.hl(CRC);a.at(0x01,4);a.call('copy16');a.e(0x3e,0xa5,0x12)")
 rep("a.call('ram_on');a.call('target_ptr');a.de(BODY+4);a.e(0x19,0xaf,0x77,0x7e,0xb7);a.j(0xc2,'write_bad')","""a.call('ram_on')
    for off in (BODY+4,V3BODY+4):
        a.call('target_ptr');a.de(off);a.e(0x19,0xaf,0x77,0x7e,0xb7);a.j(0xc2,'write_bad')""")
 rep("a.at(0x01,BODY+4);a.call('copy16')","a.call('marker_bc');a.call('copy16')")
 rep("a.at(0x01,BODY+4);a.call('equal16')","a.call('marker_bc');a.call('equal16')")
 rep("a.call('target_ptr');a.de(BODY+4);a.e(0x19,0x3e,0xa5,0x77,0xbe)","a.call('target_ptr');a.call('marker_de');a.e(0x19,0x3e,0xa5,0x77,0xbe)")
 rep("a.at(0x01,RECLEN);a.call('equal16')","a.call('record_bc');a.call('equal16')")
 rep("a.at(0x01,RECLEN);a.call('copy16')","a.at(0x01,V3REC);a.call('copy16')")
 rep("a.at(0x01,RECLEN)\n    a.label('blank_loop')","a.at(0x01,V3REC)\n    a.label('blank_loop')")
 rep("a.e(0x2a,0xfe,1);a.j(0xca,'version_ok')\n    a.e(0xfe,2);a.j(0xc2,'invalid')\n    a.label('version_ok')\n    for v in PROD[5:]:a.e(0x2a,0xfe,v);a.j(0xc2,'invalid')","""a.e(0x2a);a.store(VER);a.e(0xfe,1);a.j(0xda,'invalid');a.e(0xfe,4);a.j(0xd2,'invalid')
    a.e(0xfe,3);a.j(0xca,'v3_len');a.e(0x2a,0xfe,PAYLEN&255);a.j(0xc2,'invalid');a.j(0xc3,'len_hi')
    a.label('v3_len');a.e(0x2a,0xfe,V3PAY&255);a.j(0xc2,'invalid')
    a.label('len_hi');a.e(0x2a,0xfe,1);a.j(0xc2,'invalid')""")
 rep("a.de(BODY+4);a.call('ptr_offset')","a.call('marker_de');a.call('ptr_offset')")
 rep("a.de(BODY);a.call('ptr_offset')","a.call('body_de');a.call('ptr_offset')")
 rep("a.at(0x01,PAYLEN)\n    a.label('tomb_loop')","a.call('payload_bc')\n    a.label('tomb_loop')")
 rep("a.j(0xc2,'room_loop');a.e(0x3e,1,0xc9)","""a.j(0xc2,'room_loop')
    a.load(VER);a.e(0xfe,3);a.j(0xc2,'valid')
    a.de(12+PAYLEN);a.call('ptr_offset');a.e(0x2a,0xb7);a.j(0xc2,'invalid')
    a.load(GRAPHSEL);a.e(0x3d,0x47)
    a.label('meta_active');a.e(0x2a,0x4f)
    for mask in (3,12,48):
        a.e(0x79,0xe6,mask,0xfe,mask);a.j(0xca,'invalid')
    a.e(0x05);a.j(0xc2,'meta_active')
    a.load(GRAPHSEL);a.e(0x47,0x3e,8,0x90);a.j(0xca,'valid');a.e(0x47)
    a.label('meta_unused');a.e(0x2a,0xb7);a.j(0xc2,'invalid');a.e(0x05);a.j(0xc2,'meta_unused')
    a.label('valid');a.e(0x3e,1,0xc9)""")
 rep("    a.label('invalid');", """    # Length helpers only clobber A/flags and the documented pair.
    for name,op,lo,hi in [('payload_bc',0x01,PAYLEN,V3PAY),('body_bc',0x01,BODY,V3BODY),('marker_bc',0x01,BODY+4,V3BODY+4),('record_bc',0x01,RECLEN,V3REC),('body_de',0x11,BODY,V3BODY),('marker_de',0x11,BODY+4,V3BODY+4)]:
        a.label(name);a.load(VER);a.e(0xfe,3);a.at(op,lo);a.e(0xc0);a.at(op,hi);a.e(0xc9)
    a.label('clear_meta');a.hl(META);a.at(0x01,9);a.call('zero');a.e(0xc9)
    a.label('generate');a.call('clear_meta')
    # Match live 32-byte graph, leaving original random state and geometry intact.
    a.j(0x21,'graphs0');a.e(0x0e,0)
    a.label('gen_match');a.e(0xc5,0xe5);a.de(0xc1a0);a.e(0x06,32);a.at(0xcd,EQUAL);a.e(0xe1,0xc1);a.j(0xca,'gen_found')
    a.de(32);a.e(0x19,0x0c,0x79,0xfe,20);a.j(0xc2,'gen_match');a.e(0xc9)
    a.label('gen_found');a.e(0x79);a.at(0xcd,gen_bridge);a.val(MIX,1);a.e(0xc9)
    a.label('invalid');""")
 # CRC helpers clobber A but do not alter DE when BC (and vice versa).
 # In writer, validate also sets VER from staged header. Preserve old checks.
 return s
if __name__=='__main__':
 import sys
 Path(sys.argv[2]).write_text(make(Path(sys.argv[1]).read_text()))
