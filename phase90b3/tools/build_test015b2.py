#!/usr/bin/env python3
"""Test015-B.2: original native APU audio + four-dungeon victory presentation."""
import argparse,json,math
from pathlib import Path
from PIL import Image,ImageDraw
from build_test015b import Asm,word,sha,pix,CAMP,STAGE,CLEAR,SHARED,BTN,DIR
P=Path(__file__).resolve().parents[1]
REF=P/'roms/PocketDungeon-Test015-B.1.gbc';OUT=P/'roms/PocketDungeon-Test015-B.2.gbc'
BASE_SHA='6ad2362c8e706d11ac7c9f7814a39c3f57b1bbb870ff5b85c2a3cdd51fcd6742'
VBLANK=0x4376;KEYS=0x4323;COPY=0x4619;OAM=0x4387 # oam address verified below from prior engine
RECORD=0x442d
MUSIC=0xc380;TIMER=0xc381;STEP=0xc382;FX=0xc383;FT=0xc384;LASTFX=0xc385;FXCOUNT=0xc386;PREV=0xc387
SEALS=0xc37d
# Composer-authored original melodies; each bar is eight eighth-note steps.
# "-" holds the previous note; "." is a rest. Bass impulses and counterpoint are independently arranged.
WORLD=[
'D5 - A4 B4 F#5 - E5 D5','G5 - F#5 E5 D5 - B4 A4','B4 D5 F#5 A5 G5 - F#5 E5','E5 - C#5 E5 A5 - G5 E5',
'D5 F#5 A5 - B5 A5 F#5 D5','G5 - B5 A5 G5 E5 D5 B4','B4 C#5 D5 F#5 E5 - C#5 A4','D5 - F#5 E5 D5 - - .']
DUNGEON=[
'D4 - . D4 Eb4 - C#4 .','F4 - . E4 Eb4 - D4 .','Ab4 - G4 . F4 Eb4 D4 .','C#4 - D4 . Ab3 - E4 .',
'D4 D4 . F4 Eb4 - C#4 .','Bb3 - D4 . Ab4 - G4 F4','Eb4 - C#4 . D4 G4 F4 Eb4','C#4 - E4 . D4 - - .']
FANFARE=['D5 F#5 A5 D6 - A5 B5 A5','G5 B5 D6 - C#6 A5 D6 -']
def notes(rows):return ' '.join(rows).split()
def freq(note):
 if note=='-':return bytes((0,0xfe))
 if note=='.':return bytes((0,0xff))
 pitch=note[:-1];octave=int(note[-1]);names={'C':0,'C#':1,'D':2,'Eb':3,'E':4,'F':5,'F#':6,'G':7,'Ab':8,'A':9,'Bb':10,'B':11}
 n=12*(octave+1)+names[pitch];hz=440*2**((n-69)/12);v=round(2048-131072/hz);v=max(0,min(2047,v))
 return bytes((v&255,v>>8))
def arrangement(lead,chords,tempo,menace=False):
 melody=notes(lead);out=bytearray()
 assert len(melody)==8*len(chords)
 for i,top in enumerate(melody):
  chord=chords[i//8].split();k=i%8
  if menace:
   harmony=[chord[1],'-','.',chord[2],chord[1],'-','.',chord[2]][k]
   bass=[chord[0],'-','.',chord[0],chord[0],'-','.',chord[0]][k]
  else:
   harmony=[chord[1],chord[2],chord[1],chord[2],chord[2],chord[1],chord[2],chord[1]][k]
   bass=[chord[0],'-','.',chord[0],chord[0],'-','.',chord[0]][k]
  for note in (top,harmony,bass):out.extend(freq(note))
  out.append(1 if k in (0,4) else (2 if k in (2,6) else 0))
 return bytes(out)
TRACKS=[
 arrangement(WORLD,['D3 F#4 A4','G3 B3 D4','B2 D4 F#4','A2 C#4 E4','D3 F#4 A4','G3 B3 D4','A2 C#4 E4','D3 F#4 A4'],15),
 arrangement(DUNGEON,['D3 Ab3 D4','Eb3 Bb3 G3','D3 Ab3 F3','C#3 G3 E3','D3 F3 Ab3','Bb2 F3 D4','Eb3 Bb3 G3','D3 Ab3 F3'],18,True),
 arrangement(FANFARE,['D3 F#4 A4','G3 B3 D4'],10)]
# Native 5x7 pixel lettering.
GLYPHS={
 'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
 'C':"01111 10000 10000 10000 10000 10000 01111",'D':"11110 10001 10001 10001 10001 10001 11110",
 'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
 'G':"01111 10000 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
 'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 10010 10010 01100",
 'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
 'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 11001 10101 10011 10001 10001 10001",
 'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
 'Q':"01110 10001 10001 10001 10101 10010 01101",'R':"11110 10001 10001 11110 10100 10010 10001",
 'S':"01111 10000 10000 01110 00001 00001 11110",'T':"11111 00100 00100 00100 00100 00100 00100",
 'U':"10001 10001 10001 10001 10001 10001 01110",'V':"10001 10001 10001 10001 10001 01010 00100",
 'W':"10001 10001 10001 10101 10101 11011 10001",'X':"10001 10001 01010 00100 01010 10001 10001",
 'Y':"10001 10001 01010 00100 00100 00100 00100",'Z':"11111 00001 00010 00100 01000 10000 11111",
 '4':"00010 00110 01010 10010 11111 00010 00010",'!':"00100 00100 00100 00100 00100 00000 00100",
 '/':"00001 00010 00010 00100 01000 01000 10000",' ':"00000 00000 00000 00000 00000 00000 00000"}
def rgb555(rgb):return (rgb[0]//8)|((rgb[1]//8)<<5)|((rgb[2]//8)<<10)
BG=(16,24,32)
PALETTES=[(BG,(48,64,80),(136,104,48),(224,184,88)),(BG,(112,72,32),(240,184,64),(255,248,200)),
 (BG,(72,88,104),(144,168,192),(240,248,255)),(BG,(40,88,56),(88,160,88),(216,248,152)),
 (BG,(72,48,104),(144,112,208),(240,200,255)),(BG,(112,56,24),(224,144,40),(255,232,136)),
 (BG,(40,40,40),(0,248,0),(248,248,248)),(BG,(32,40,48),(56,64,72),(88,96,104))]
def victory_art():
 im=Image.new('L',(160,144),0);d=ImageDraw.Draw(im);attrs=[[0]*32 for _ in range(18)]
 def attr(x,y,w,h,p):
  for ty in range(y//8,(y+h-1)//8+1):
   for tx in range(x//8,(x+w-1)//8+1):attrs[ty][tx]=p
 def txt(s,y,scale=1,color=3,pal=1,shadow=False):
  width=len(s)*6*scale-scale;x=(160-width)//2
  attr(x,y,width,7*scale+int(shadow),pal)
  for k,c in enumerate(s):
   for j,row in enumerate(GLYPHS[c].split()):
    for i,v in enumerate(row):
     if v=='1':
      xx=x+k*6*scale+i*scale;yy=y+j*scale
      if shadow:d.rectangle((xx+1,yy+1,xx+scale,yy+scale),fill=2)
      d.rectangle((xx,yy,xx+scale-1,yy+scale-1),fill=color)
 # Stone/gold ornamental frame with restrained stars.
 d.rectangle((2,2,157,141),outline=2);d.rectangle((5,5,154,138),outline=1)
 for x,y in [(10,10),(149,10),(10,133),(149,133),(28,59),(131,59),(42,79),(117,79),(52,35),(107,35)]:
  d.line((x-2,y,x+2,y),fill=3);d.line((x,y-2,x,y+2),fill=3);d.point((x,y),fill=2)
 txt('VICTORY!',13,2,3,1,True);d.line((24,34,135,34),fill=2)
 txt('ALL 4 DUNGEONS',40);txt('CONQUERED!',49,color=2)
 # Approved sprite at native 2x pixel scale, armor tint changed in hardware.
 hero=Image.open(P/'assets/hero-existing.png').convert('RGBA');colors={(40,40,40,255):1,(0,248,0,255):2,(248,248,248,255):3,(0,0,0,0):0}
 attr(64,56,32,32,6)
 for y in range(16):
  for x in range(16):
   c=colors[hero.getpixel((x,y))]
   if c:d.rectangle((64+2*x,56+2*y,65+2*x,57+2*y),fill=c)
 # Aureole / laurels in the surrounding BG tiles.
 for x,sgn in [(55,-1),(104,1)]:
  d.line((x,85,x+sgn*15,65),fill=2,width=1)
  for j in range(4):
   xx=x+sgn*(3+j*3);yy=82-j*5
   d.line((xx,yy,xx+sgn*5,yy-1),fill=3,width=2)
   d.line((xx,yy,xx-sgn*1,yy-5),fill=2,width=2)
 # Four shield-shaped crests, lit one at a time by attribute changes.
 for n,x in enumerate((16,48,80,112)):
  y=96;attr(x,y,24,24,7)
  d.polygon([(x+2,y+1),(x+21,y+1),(x+21,y+12),(x+18,y+17),(x+12,y+22),(x+5,y+17),(x+2,y+12)],fill=1,outline=3)
  d.polygon([(x+5,y+4),(x+18,y+4),(x+18,y+12),(x+12,y+18),(x+5,y+12)],fill=2)
  if n==0:
   for yy in (y+6,y+10,y+14):d.line((x+6,yy,x+17,yy),fill=1)
   d.line((x+11,y+6,x+11,y+10),fill=1);d.line((x+14,y+10,x+14,y+14),fill=1)
  elif n==1:
   d.polygon([(x+7,y+14),(x+8,y+7),(x+16,y+5),(x+16,y+11),(x+12,y+15)],fill=3);d.line((x+7,y+16,x+15,y+7),fill=1)
  elif n==2:
   d.ellipse((x+7,y+5,x+16,y+15),fill=3);d.ellipse((x+11,y+4,x+18,y+12),fill=2)
  else:
   d.polygon([(x+12,y+4),(x+16,y+9),(x+17,y+13),(x+12,y+17),(x+7,y+13),(x+9,y+9)],fill=3);d.polygon([(x+12,y+10),(x+14,y+14),(x+12,y+16),(x+10,y+14)],fill=1)
 txt('PRESS A / START',128)
 # Footer is hidden until all crests are revealed.
 atlas=[];maps=[];aout=[]
 def add(t):
  if t not in atlas:atlas.append(t)
  return atlas.index(t)
 for y in range(18):
  r=[add(pix([[im.getpixel((x*8+i,y*8+j)) for i in range(8)] for j in range(8)])) for x in range(20)]
  maps.extend(r+[0]*12);aout.extend(attrs[y])
 prompt=bytes(maps[16*32+1:16*32+19]);blank=add(bytes(16))
 # Only glyph row (border tiles at columns 0 and 19 retained)
 maps[16*32+1:16*32+19]=[blank]*18
 assert len(atlas)<=256
 return b''.join(atlas),bytes(maps),bytes(aout),b''.join(word(rgb555(c)) for p in PALETTES for c in p),prompt

# Entire audio driver and data are in bank 8 (existing campaign program bank).
def audio():
 a=Asm(0x5000)
 def io(reg,v):a.e(0x3e,v,0xe0,reg)
 def mute():io(0x26,0)
 def trigger(lo,hi,envreg,env,notestr):
  f=freq(notestr);io(envreg,env);io(lo,f[0]);io(hi,f[1]|0x80)
 # Stable entry vectors.
 for lab in ('world_tick','dungeon_tick','victory_tick','silence'):a.j(0xc3,lab)
 a.label('world_tick');a.e(0x3e,1);a.j(0xc3,'tick')
 a.label('dungeon_tick');a.e(0x3e,2);a.j(0xc3,'tick')
 a.label('victory_tick');a.e(0x3e,3);a.j(0xc3,'tick')
 a.label('silence');mute();a.e(0xaf);a.store(MUSIC);a.e(0xc9)
 a.label('tick');a.e(0x47);a.load(MUSIC);a.e(0xb8);a.j(0xca,'same')
 a.e(0x78);a.store(MUSIC);a.e(0xaf)
 for addr in (TIMER,STEP,FX,FT,LASTFX):a.store(addr)
 # APU initialization and waveform upload.
 mute();io(0x26,0x80);io(0x24,0x55);io(0x25,0xff);io(0x10,0);io(0x11,0x80);io(0x16,0x40);io(0x1a,0)
 for i,v in enumerate((0x89,0xab,0xcd,0xef,0xfe,0xdc,0xba,0x98,0x76,0x54,0x32,0x10,0x01,0x23,0x45,0x67)):io(0x30+i,v)
 a.call('snapshot');a.j(0xc3,'music')
 a.label('same');a.load(MUSIC);a.e(0xfe,2);a.j(0xc2,'music')
 # Detect ordinary actual state changes, priority damage > pickup > attack.
 a.e(0x0e,0);a.load(0xc002);a.e(0x47);a.load(PREV);a.e(0xb8);a.j(0xda,'pickup');a.j(0xc2,'hurt')
 # Compare high gold digit first, then low, potion stock, equipment.
 for i,mem in enumerate((0xc021,0xc020,0xc059,0xc022,0xc023),1):
  a.load(mem);a.e(0x47);a.load(PREV+i);a.e(0xb8);a.j(0xda,'pickup')
  if i==1:a.j(0xc2,'other_pickup')
  if i==1:continue
  if i==2:a.label('other_pickup')
 a.load(0xc007);a.e(0x47);a.load(PREV+6);a.e(0xb8);a.j(0xda,'slash');a.j(0xc3,'snapshot_and_music')
 a.label('hurt');a.e(0x0e,3);a.j(0xc3,'event')
 a.label('pickup');a.e(0x0e,2);a.j(0xc3,'event')
 a.label('slash');a.e(0x0e,1)
 a.label('event');a.e(0x79);a.store(FX);a.store(LASTFX);a.val(FT,12);a.load(FXCOUNT);a.e(0x3c);a.store(FXCOUNT)
 a.label('snapshot_and_music');a.call('snapshot')
 a.label('music');a.load(TIMER);a.e(0xb7);a.j(0xca,'next_note');a.e(0x3d);a.store(TIMER);a.j(0xc3,'effects')
 a.label('next_note');a.load(MUSIC);a.e(0xfe,3);a.j(0xc2,'loop_track');a.load(STEP);a.e(0xfe,16);a.j(0xd2,'effects')
 a.label('loop_track');a.load(STEP);a.e(0x47,0x6f,0x26,0,0x29,0x29,0x29,0x58,0x16,0,0xab if False else 0x00) # HL = step*8; subtract original step
 a.e(0x7d,0x93,0x6f,0x7c,0x9a,0x67) # HL=step*7
 a.load(MUSIC);a.e(0xfe,1);a.j(0xca,'song1');a.e(0xfe,2);a.j(0xca,'song2')
 a.j(0x11,'track3');a.val(TIMER,9);a.j(0xc3,'songptr')
 a.label('song1');a.j(0x11,'track1');a.val(TIMER,14);a.j(0xc3,'songptr')
 a.label('song2');a.j(0x11,'track2');a.val(TIMER,17)
 a.label('songptr');a.e(0x19)
 # Read voice event and trigger pulse lead.
 def voice(tag,lo,hi,envreg,env,skip=False,wave=False):
  a.e(0x2a,0x47,0x2a,0x4f)
  if skip:
   a.load(FT);a.e(0xb7);a.j(0xc2,tag+'_done')
  a.e(0x79,0xfe,0xfe);a.j(0xca,tag+'_done');a.e(0xfe,0xff);a.j(0xca,tag+'_rest')
  if wave:io(0x1a,0x80);io(0x1b,128);io(0x1c,0x40)
  else:io(envreg,env)
  a.e(0x78,0xe0,lo,0x79,0xf6,0xc0 if wave else 0x80,0xe0,hi);a.j(0xc3,tag+'_done')
  a.label(tag+'_rest');io(0x1a if wave else envreg,0)
  a.label(tag+'_done')
 voice('lead',0x13,0x14,0x12,0x92)
 voice('harmony',0x18,0x19,0x17,0x62,skip=True)
 voice('bass',0x1d,0x1e,0,0,wave=True)
 a.e(0x2a,0x47);a.load(FT);a.e(0xb7);a.j(0xc2,'advance')
 a.e(0x78,0xb7);a.j(0xca,'advance');a.e(0xfe,1);a.j(0xc2,'hat');io(0x21,0x52);io(0x22,0x54);a.j(0xc3,'drum')
 a.label('hat');io(0x21,0x31);io(0x22,0x23)
 a.label('drum');io(0x23,0x80)
 a.label('advance');a.load(STEP);a.e(0x3c,0xe6,63);a.store(STEP)
 a.label('effects');a.load(FT);a.e(0xb7,0xc8);a.e(0x47,0x3d);a.store(FT);a.load(FX);a.e(0xfe,1);a.j(0xca,'swipe');a.e(0xfe,2);a.j(0xca,'coin')
 # short downwards "ow" tone & low noise on damage.
 a.e(0x78,0xfe,12);a.j(0xc2,'ow_second');trigger(0x18,0x19,0x17,0xb1,'A4');io(0x21,0x71);io(0x22,0x64);io(0x23,0x80);a.e(0xc9)
 a.label('ow_second');a.e(0xfe,7,0xc0);trigger(0x18,0x19,0x17,0x91,'Eb4');a.e(0xc9)
 a.label('coin');a.e(0x78,0xfe,12);a.j(0xc2,'coin_second');trigger(0x18,0x19,0x17,0x91,'G5');a.e(0xc9)
 a.label('coin_second');a.e(0xfe,7,0xc0);trigger(0x18,0x19,0x17,0xa1,'D6');a.e(0xc9)
 a.label('swipe');a.e(0x78,0xfe,12);a.j(0xc2,'swipe_second');io(0x21,0x91);io(0x22,0x35);io(0x23,0x80);a.e(0xc9)
 a.label('swipe_second');a.e(0xfe,8,0xc0);io(0x22,0x53);a.e(0xc9)
 a.label('snapshot')
 for i,mem in enumerate((0xc002,0xc021,0xc020,0xc059,0xc022,0xc023,0xc007)):a.load(mem);a.store(PREV+i)
 a.e(0xc9)
 for i,track in enumerate(TRACKS,1):a.label('track'+str(i));a.code.extend(track)
 return a.finish(),a.labels

def victory_screen():
 tiles,mp,attr,pal,prompt=victory_art()
 a=Asm(0x6000)
 a.label('after_record');a.at(0xcd,RECORD);a.load(CLEAR);a.e(0xfe,4,0xc0)
 a.val(STAGE,2);a.val(SEALS,0);a.at(0xcd,VBLANK);a.e(0xaf,0xe0,0x40,0xe0,0x42,0xe0,0x43,0xe0,0x4f)
 def copy(tag,addr,count):a.j(0x21,tag);a.de(addr);a.at(0x01,count);a.at(0xcd,COPY)
 copy('tiles',0x8000,len(tiles));copy('map',0x9800,len(mp))
 a.e(0x3e,1,0xe0,0x4f);copy('attr',0x9800,len(attr))
 a.e(0x3e,0x80,0xe0,0x68);a.j(0x21,'pal');a.e(0x06,64);a.label('pal_loop');a.e(0x2a,0xe0,0x69,0x05);a.j(0xc2,'pal_loop')
 # Adapt hero tunic color to shared armor tier.
 a.load(SHARED+4);a.e(0xe6,3,0x87,0x5f,0x16,0);a.j(0x21,'armor');a.e(0x19,0x3e,0xb4,0xe0,0x68,0x2a,0xe0,0x69,0x7e,0xe0,0x69)
 a.e(0xaf,0xe0,0x4f);a.e(0x3e,0x91,0xe0,0x40)
 # Four illuminating seals, 20 frames per crest. Use vblank for bounded VRAM writes.
 for i in range(4):
  a.val(0xc37e,20)
  a.label('wait'+str(i));a.at(0xcd,VBLANK);a.at(0xcd,0x5006);a.load(0xc37e);a.e(0x3d);a.store(0xc37e);a.j(0xc2,'wait'+str(i))
  a.at(0xcd,VBLANK);a.e(0x3e,1,0xe0,0x4f);a.e(0x3e,2+i)
  for dy in range(3):
   a.hl(0x9800+(12+dy)*32+2+i*4);a.e(0x22,0x22,0x77)
  a.e(0xaf,0xe0,0x4f);a.val(SEALS,i+1);a.at(0xcd,0x5006)
 # Reveal prompt and require all previous keys released before acknowledging.
 a.at(0xcd,VBLANK);copy('prompt',0x9800+16*32+1,len(prompt))
 a.label('release');a.at(0xcd,VBLANK);a.at(0xcd,0x5006);a.at(0xcd,KEYS);a.load(BTN);a.e(0xb7);a.j(0xc2,'release')
 a.label('ack');a.at(0xcd,VBLANK);a.at(0xcd,0x5006);a.at(0xcd,KEYS);a.load(BTN);a.e(0xe6,9);a.j(0xca,'ack');a.e(0xc9)
 for tag,data in [('tiles',tiles),('map',mp),('attr',attr),('pal',pal),('prompt',prompt),('armor',b''.join(word(rgb555(c)) for c in [(0,248,0),(208,136,64),(184,192,208),(248,200,40)]))]:
  a.label(tag);a.code.extend(data)
 return a.finish(),a.labels

def build(base):
 assert sha(base)==BASE_SHA and len(base)==262144
 b=bytearray(base);regions={}
 def put(off,data,name,old=None):
  if old is None:assert not any(b[off:off+len(data)]),(name,hex(off))
  else:assert b[off:off+len(old)]==old and len(old)==len(data),(name,hex(off))
  b[off:off+len(data)]=data;regions[name]=[off,off+len(data)]
 bank=8*0x4000
 raw,syms=audio();assert len(raw)<0x1000;put(bank+0x1000,raw,'native_audio')
 raw,vs= victory_screen();assert len(raw)<0x1e00;put(bank+0x2000,raw,'victory_screen')
 put(bank+0xc0,b'\xcd'+word(vs['after_record']),'final_victory_hook',b'\xcd'+word(RECORD))
 # Existing overworld frame routine (bank 8): call vblank; call oam; ret.
 # Find its exact pattern from the frozen engine.
 start=bank+(0x4376-0x4000)-7
 old=base[start:start+7];assert old[:3]==b'\xcd'+word(VBLANK) and old[3]==0xcd and old[6]==0xc9,old.hex()
 oam=int.from_bytes(old[4:6],'little')
 a=Asm(0x4f00);a.at(0xcd,VBLANK);a.at(0xcd,oam);a.at(0xc3,0x5000)
 put(bank+0xf00,a.finish(),'overworld_audio_frame')
 put(start,b'\xc3'+word(0x4f00)+bytes(4),'overworld_audio_hook',old)
 # Fixed bridge called in the dungeon input path: bank switch and restore
 # before processing controls; no writes to gameplay state.
 a=Asm(0x2fc0);a.e(0xf5,0xc5,0xd5,0xe5);a.val(0x2000,8);a.at(0xcd,0x5003);a.val(0x2000,1);a.e(0xe1,0xd1,0xc1,0xf1);a.at(0xc3,0x7f30)
 a.label('title');a.e(0xaf,0xe0,0x26);a.store(MUSIC);a.store(FXCOUNT);a.at(0xc3,0x36d4) # replace with discovered original cold target below
 # cold title redirect target taken from existing JP.
 assert base[0x3f80]==0xc3
 orig=int.from_bytes(base[0x3f81:0x3f83],'little')
 raw=bytearray(a.finish());raw[-2:]=word(orig)
 assert len(raw)<=0x40
 put(0x2fc0,raw,'fixed_audio_bridge')
 put(0x490d,b'\xc3'+word(0x2fc0),'dungeon_audio_hook',b'\xc3'+word(0x7f30))
 put(0x3f80,b'\xc3'+word(a.labels['title']),'title_audio_reset',base[0x3f80:0x3f83])
 b[0x14e:0x150]=bytes(2);b[0x14e:0x150]=(sum(b)&65535).to_bytes(2,'big')
 return bytes(b),dict(build='Test015-B.2 Campaign Victory and Audio',base_sha256=BASE_SHA,sha256=sha(b),regions=regions,original_compositions=['Wayfarer March','Shadows Below','Four Seals Triumphant'],scope='Native APU + final victory, in-session campaign, v5 deferred')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--base',type=Path,default=REF);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
 b,m=build(args.base.read_bytes());args.output.write_bytes(b);args.output.with_suffix('.manifest.json').write_text(json.dumps(m,indent=2)+'\n');print(m['sha256'])
