"""ROM-read expectations. Fail closed if machine-code structure changes."""
import numpy as np
from phase631_capture import stamp,metrics,decode_indices
SWORD_CODE=bytes.fromhex('fa22c03d87878780c64c22')
def sword_tile(rom,tier,phase):
    if not all(rom[0x47ac+0x2c*i:0x47ac+0x2c*i+len(SWORD_CODE)]==SWORD_CODE for i in range(8)):
        raise ValueError('unexpected sword tile instruction')
    if tier not in (1,2,3) or not 0<=phase<8:raise ValueError('invalid sword fixture')
    return 0x4c+8*(tier-1)+phase

def bob_offsets(rom,timer):
    for a,o in ((0x60b2,0),(0x60cd,48),(0x60e8,96)):
        if rom[a:a+5]!=bytes([0xfa,0x5a,0xc0,0xc6,o]) or rom[a+14:a+17]!=bytes.fromhex('212060'):
            raise ValueError('unexpected bob lookup instruction')
    table=rom[0x6020:0x60b0]
    if len(table)!=144 or set(table)!=set(range(5)):raise ValueError('unexpected loot bob table')
    return [table[(timer+offset)%144] for offset in (0,48,96)]

def palette(rom,index):
    # Normal-room OBJ palettes, exact loader opcodes and RGB555 expansion used
    # by the pinned PyBoy build (verified against actual Phase 6.3.2 screenshots).
    addr=0x5589+(index-5)*36
    if index not in (5,6,7) or rom[addr:addr+4]!=bytes([0x3e,0x80+8*index,0xe0,0x6a]):
        raise ValueError('unexpected palette loader')
    if not all(rom[addr+4+4*i]==0x3e and rom[addr+6+4*i:addr+8+4*i]==bytes.fromhex('e06b') for i in range(8)):
        raise ValueError('unexpected palette writes')
    raw=bytes(rom[addr+5+4*i] for i in range(8))
    return np.array([[((int.from_bytes(raw[2*i:2*i+2],'little')>>s)&31)*8 for s in (0,5,10)] for i in range(4)],dtype=np.uint8)

def sword_pickup_indices(rom):
    result={}
    for j,addr in enumerate((0x5800,0x5833,0x5866,0x5899)):
        if rom[addr:addr+3]!=bytes([0x21,0x70+16*j,0x86]):raise ValueError('unexpected sword pickup loader')
        if not all(rom[addr+3+3*i]==0x3e and rom[addr+5+3*i]==0x22 for i in range(16)):raise ValueError('unexpected sword pickup tile data')
        result[j+0x67]=decode_indices(bytes(rom[addr+4+3*i] for i in range(16)))
    return result

def palette_metrics(pair,selected,colors):
    selected=set(selected);others=np.zeros((144,160),dtype=bool)
    for e in pair['entries']:
        if e[0] not in selected:stamp(others,pair['masks'][e[0]],e[2],e[1])
    want=np.zeros((144,160,3),dtype=np.uint8);cover=np.zeros((144,160),dtype=bool)
    for slot,y,x,t,flags in pair['entries']:
        if slot not in selected:continue
        if not(0<=x<=152 and 0<=y<=136):raise ValueError('pickup fixture clipped')
        idx=pair['indices'][slot];mask=idx!=0
        want[y:y+8,x:x+8][mask]=colors[idx[mask]];cover[y:y+8,x:x+8]|=mask
    visible=cover&~others
    contrast=visible&np.any(want!=pair['off'],axis=2)
    matched=visible&np.all(want==pair['on'],axis=2)
    return {**metrics(pair,selected),'palette_matches':int(matched.sum()),'palette_pixels':int(visible.sum()),
            'expected_contrast':int(contrast.sum()),'observed_contrast':int((contrast&pair['diff']).sum())}
def palette_ok(c):
    # Matching the actual palette, including the floor-colored outline, is mandatory.
    return c['transparent']>0 and c['transparent_changed']==0 and c['palette_pixels']>=4 and c['palette_matches']==c['palette_pixels'] and c['expected_contrast']>=4 and c['observed_contrast']==c['expected_contrast']
