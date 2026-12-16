from pathlib import Path
import hashlib,zipfile
p=Path(__file__).resolve().parent
src=p/'PocketDungeon-Test012.4a.gbc'; original=src.read_bytes(); b=bytearray(original)
assert hashlib.sha256(original).hexdigest()=='f7d0820c6603dbb1291dca64296e539802217e2ea72a92316d0b7d7a3c4cfd20'
# Reuse verified assembler and tile encoder definitions, not the old renderer.
from textwrap import dedent
old=(p/'build_test012_4b.py').read_text()
exec(old[old.index('def tiles('):old.index('data=bytearray()')])
exec(old[old.index('class A:'):old.index('# Load bank 1')])
hero=['0000033333300000','0003322222233000','0032222222222300','0322222222222230','0322111111122230','0321111111111230','0311311113111230','0311331133111230','0311111111111230','0031113311113300','0003333333330000','0000322222300000','0003122222130000','0000322222300000','0000330033000000','0000330033000000']
slime=['0000000000000000','0000000000000000','0000000000000000','0000333333330000','0003222222223000','0032222222222300','0322222222222230','0322322223222230','0322332233222230','0322221122222230','0322222222222230','0032222222222300','0003333333330000','0000000000000000','0000000000000000','0000000000000000']
data=bytearray()
for armor in range(4):
 for frame in range(3):
  r=hero.copy()
  if armor==1:r[11:14]=['0000333333300000','0003123322130000','0000323322300000']
  if armor==2:r[:5]=['0000033333300000','0003322222233000','0032222222222300','0322333333322230','0322111111122230']
  if armor==3:r[:4]=['0300033333300030','0333322222233330','0032222322222300','0322223132222230']
  if frame==1:r[14:]=['0000330033000000','0000330000000000']
  if frame==2:r[14:]=['0000330033000000','0000000033000000']
  data+=tiles(r,16)
data+=tiles(slime,16)
assert not any(b[0x380d:0x380d+len(data)]);b[0x380d:0x380d+len(data)]=data
# Redirect known original OAM writes to a clean logical buffer C800.
refs=[i for i in range(len(original)-2) if original[i] in (0x21,0xea) and original[i+2]==0xfe and original[i+1]<160]
assert len(refs)==61,len(refs)
for i in refs:b[i+2]=0xc8
# Load graphics with LCD off. Clear both buffers and hardware OAM at initialization via original clear (restored).
b[0x1fd]=0xfe
# At room load clear output buffer and install HRAM DMA routine; first frame starts blank.
a=A(0x1334);a.label('load');a.e(0x3e,1,0xe0,0x4f,0x21,0x0d,0x38,0x11,0,0x80,0x01,len(data)&255,len(data)>>8);a.label('copy');a.e(0x2a,0x12,0x13,0x0b,0x78,0xb1);a.j(0xc2,'copy');a.e(0xaf,0xe0,0x4f,0x21,0,0xc8,0x06,160);a.label('clear8');a.e(0x22,0x05);a.j(0xc2,'clear8');a.e(0x21,0,0xc9,0x06,160);a.label('clear9');a.e(0x22,0x05);a.j(0xc2,'clear9');a.e(0x21,0x80,0xff)
for v in bytes.fromhex('3ec9e0463e283d20fdc9'):a.e(0x3e,v,0x22)
a.e(0xfa,0x55,0xc0,0xfe,8);a.addr(0xca,0x6b84);a.addr(0xc3,0x6226)
# DMA at existing VBlank entry, then existing HUD/renderer. No new frame wait.
a.label('vblank');a.e(0xf3);a.addr(0xcd,0xff80);a.addr(0xc3,0x795d)
# Copy logical OAM to output; expand actors in original slots plus 3 free slots.
a.label('render');a.e(0x21,0,0xc8,0x11,0,0xc9,0x06,160);a.label('clone');a.e(0x2a,0x12,0x13,0x05);a.j(0xc2,'clone')
# For each actor use original tile index (40..4b) and original palette. Boss stays 8x8.
for i in range(4):
 a.ld(0xc800+i*4);a.e(0xb7);a.j(0xca,'skip'+str(i))
 if i==1:a.ld(0xc05f);a.e(0xb7);a.j(0xc2,'skip1')
 a.e(0x21,i*4,0xc9);a.ld(0xc800+i*4);a.e(0xd6,4);a.st(0xc9a0);a.e(0x22);a.ld(0xc801+i*4);a.e(0xd6,4);a.st(0xc9a1);a.e(0x22)
 if i==0:a.ld(0xc802);a.e(0xd6,0x40,0xfe,12);a.j(0xda,'valid');a.e(0xaf);a.label('valid');a.e(0x87,0x87)
 else:a.e(0x3e,48)
 a.st(0xc9a2);a.e(0x22);a.ld(0xc803+i*4);a.e(0xe6,7,0xf6,8);a.st(0xc9a3);a.e(0x77)
 for j,(dx,dy) in enumerate([(8,0),(0,8),(8,8)],1):
  a.e(0x06,dx,0x0e,dy,0x16,j);a.j(0xcd,'extra')
 a.label('skip'+str(i))
a.addr(0xc3,0x490d)
a.label('extra');a.e(0x21,0x10,0xc9,0x1e,36);a.label('scan');a.e(0x7e,0xb7);a.j(0xca,'found');a.e(0x23,0x23,0x23,0x23,0x1d);a.j(0xc2,'scan');a.e(0xc9);a.label('found');a.ld(0xc9a0);a.e(0x81,0x22);a.ld(0xc9a1);a.e(0x80,0x22);a.ld(0xc9a2);a.e(0x82,0x22);a.ld(0xc9a3);a.e(0x77,0xc9)
L=a.finish()
for at,expected,label in [(0x6b79,'fa55c0','load'),(0x300,'c35d79','vblank'),(0x400,'c30d49','render')]:
 assert original[at:at+3]==bytes.fromhex(expected);b[at:at+3]=bytes([0xc3,L[label]&255,L[label]>>8])
b[0x134:0x143]=b'POCKET 012.4C  ';b[0x14d]=(-sum(b[0x134:0x14d])-25)&255;b[0x14e:0x150]=b'\0\0';b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
assert len(b)==32768 and (sum(b[0x134:0x14e])+25)&255==0 and (sum(b)-sum(b[0x14e:0x150]))&65535==int.from_bytes(b[0x14e:0x150],'big')
rom=p/'PocketDungeon-Test012.4c.gbc';rom.write_bytes(b)
notes=p/'Test012.4c-README.txt';notes.write_text('Experimental stabilization from 012.4a. Logical OAM C800, output C900, DMA at existing VBlank entry; one-frame sprite pipeline. 16x16 hero and regular enemies; bosses revert to 8x8. Existing palettes, combat and arena logic retained. Sprite allocation may still clip at hardware limits. No emulator testing; menu transitions, animation, transparency and speed require validation. No new directional or action poses.\n')
z=p/'PocketDungeon-Test012.4c.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as f:
 for x in (rom,src,Path(__file__),p/'build_test012_4b.py',notes):f.write(x,x.name)
with zipfile.ZipFile(z) as f:assert f.testzip() is None and f.read(rom.name)==b and f.read(src.name)==original
print(len(b),hashlib.sha256(b).hexdigest(),z.stat().st_size,L)
