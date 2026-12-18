"""Stable-frame capture and pixel diagnostics. No ROM or direct OAM writes.
A required capture that cannot settle is a FAIL (never a guessed alignment).
"""
from __future__ import annotations
import hashlib,io
from collections import Counter
import numpy as np
from PIL import Image,ImageChops
from compare_roms import tick

def raw_oam(p):
    return bytes(p.memory[0xfe00:0xfea0])

def entries(raw):
    return [(i//4,raw[i]-16,raw[i+1]-8,raw[i+2],raw[i+3])
            for i in range(0,160,4) if raw[i] and raw[i+1]
            and 8<raw[i]<160 and raw[i+1]<168]

def read_vram(p,bank,start=0x8000,stop=0xa000):
    """PyBoy validates the exclusive slice endpoint as an address. Never pass A000."""
    if bank not in (0,1) or not 0x8000<=start<=stop<=0xa000:
        raise ValueError('invalid VRAM range')
    if start==stop:return b''
    m=p.memory
    # Scalar last byte avoids the banked slice boundary bug, without dropping it.
    end=stop-1
    result=bytes(m[bank,start:end]) if start<end else b''
    result+=bytes([m[bank,end]])
    if len(result)!=stop-start:raise RuntimeError('short VRAM read')
    return result

def signature(p):
    m=p.memory
    # Compare the entire OAM and both complete VRAM banks, not just the actor.
    # Ignore only the intended LCDC OBJ-enable difference.
    return (raw_oam(p),hashlib.sha256(read_vram(p,0)+read_vram(p,1)).hexdigest(),
            bytes(m[0xc800:0xc8a0]),bytes(m[0xc900:0xc9a0]),m[0xff40]&0xfd,m[0xff42],m[0xff43],m[0xff4a],m[0xff4b],m[0xc055],m[0xc058])
def tile_mask(p,e):
    _,y,x,t,flags=e
    raw=read_vram(p,(flags>>3)&1,0x8000+t*16,0x8010+t*16)
    return decode_indices(raw,flags)!=0
def decode_indices(raw,flags=0):
    assert len(raw)==16
    m=np.array([[((raw[2*j]>>(7-i))&1)|(((raw[2*j+1]>>(7-i))&1)<<1) for i in range(8)] for j in range(8)],dtype=np.uint8)
    if flags&32:m=m[:,::-1]
    if flags&64:m=m[::-1,:]
    return m
def decode_tile(raw,flags=0):return decode_indices(raw,flags)!=0
def stamp(canvas,mask,x,y):
    x0=max(0,x);x1=min(canvas.shape[1],x+mask.shape[1]);y0=max(0,y);y1=min(canvas.shape[0],y+mask.shape[0])
    if x1>x0 and y1>y0:canvas[y0:y1,x0:x1]|=mask[y0-y:y1-y,x0-x:x1-x]
def make_mask(p,es):
    mask=np.zeros((144,160),dtype=bool)
    for e in es:stamp(mask,tile_mask(p,e),e[2],e[1])
    return mask
def render_stable(p,prepare,enabled,want=None,limit=40):
    """Require two consecutive complete ticks with unchanged hardware state
    across each tick, stable framebuffer, and intended OBJ bit. Freeze only
    documented WRAM fixture variables; never write OAM/VRAM or ROM."""
    previous=None
    for i in range(limit):
        prepare(p)
        p.memory[0xff40]=(p.memory[0xff40]|2) if enabled else (p.memory[0xff40]&0xfd)
        before=signature(p);tick(p);after=signature(p)
        image=p.screen.image.copy().convert('RGB')
        valid=before==after and (want is None or after==want) and bool(p.memory[0xff40]&2)==enabled and bool(p.memory[0xff40]&128)
        if valid:
            if previous and previous[0]==after and previous[1].tobytes()==image.tobytes():
                return after,image,i+1
            previous=(after,image)
        else:previous=None
    raise RuntimeError(f'no two consecutive synchronized frames, OBJ={enabled}, limit={limit}')
def paired_capture(p,prepare,out,name):
    """Stable OBJ-on, stable OBJ-off from saved state, stable OBJ-on replay.
    All three must have identical OAM, VRAM, scene, scrolling and LCD settings
    except OBJ-enable. Compare actual framebuffer outside all opaque sprites."""
    from pathlib import Path
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    try:sig,on,a=render_stable(p,prepare,True)
    except Exception:
        p.screen.image.save(out/f'{name}-capture-failed.png');raise
    state=io.BytesIO();p.save_state(state)
    es=entries(sig[0]);indices={e[0]:decode_indices(read_vram(p,(e[4]>>3)&1,0x8000+e[3]*16,0x8010+e[3]*16),e[4]) for e in es};masks={i:v!=0 for i,v in indices.items()}
    try:
        state.seek(0);p.load_state(state)
        _,off,b=render_stable(p,prepare,False,sig)
        state.seek(0);p.load_state(state)
        _,replay,c=render_stable(p,prepare,True,sig)
        if on.tobytes()!=replay.tobytes():raise RuntimeError('OBJ-on replay does not match synchronized first capture')
        diff=np.any(np.asarray(on)!=np.asarray(off),axis=2)
        # A changed pixel outside all sprite bounding boxes indicates capture
        # mismatch or unexpected background changes; invalid, not PASS.
        bounds=np.zeros((144,160),dtype=bool)
        for e in es:stamp(bounds,np.ones((8,8),dtype=bool),e[2],e[1])
        outside=int(np.count_nonzero(diff&~bounds))
        on.save(out/f'{name}-obj-on.png');off.save(out/f'{name}-obj-off.png')
        ImageChops.difference(on,off).save(out/f'{name}-difference.png')
        if outside:raise RuntimeError(f'{outside} pixels changed outside all sprite boxes')
        return {'entries':es,'masks':masks,'diff':diff,'ticks':[a,b,c],'outside':outside,'logical':sig[2],'indices':indices,'on':np.asarray(on),'off':np.asarray(off),'bob_timer':p.memory[0xc05a]}
    except Exception:
        p.screen.image.save(out/f'{name}-capture-failed.png');raise
    finally:
        state.seek(0);p.load_state(state)
        p.memory[0xff40]|=2

def analyze_pixels(entries_,masks,diff,selected):
    """Ignore opaque overlap from other actual sprites (never shift the mask).
    Count exact color-zero preservation and changed non-occluded opaque pixels.
    Scope the transparent cells to the selected tile rectangles."""
    selected=set(selected);target=np.zeros((144,160),dtype=bool);bounds=target.copy();others=target.copy()
    for e in entries_:
        slot,_,_,_,_=e; x,y=e[2],e[1]
        if slot in selected:
            stamp(target,masks[slot],x,y);stamp(bounds,np.ones((8,8),dtype=bool),x,y)
        else:stamp(others,masks[slot],x,y)
    zeros=bounds&~target&~others;opaque=target&~others
    return dict(transparent=int(zeros.sum()),transparent_changed=int((zeros&diff).sum()),
                opaque=int(opaque.sum()),opaque_changed=int((opaque&diff).sum()),
                excluded_overlap=int((bounds&others).sum()),target_pixels=int(target.sum()))
def metrics(pair,selected):
    return analyze_pixels(pair['entries'],pair['masks'],pair['diff'],selected)
def pixel_ok(c,strict=False):
    # Identical palette colors may legitimately match floor, but no eligible
    # transparent pixel may change. A fully hidden sprite is not a pass.
    return c['transparent']>0 and c['transparent_changed']==0 and c['opaque']>=4 and c['opaque_changed']>=max(4,int(np.ceil(c['opaque']*(1 if strict else .85))))

def match_logical(p,slots,pair):
    """Exact multiset match by raw-Y/raw-X/tile/flags, no coordinate tolerance."""
    available={e[0]:tuple((e[1]+16,e[2]+8,e[3],e[4])) for e in pair['entries']}
    ids=[];missing=[]
    for k in slots:
        v=tuple(pair['logical'][4*k:4*k+4])
        candidates=[i for i,q in available.items() if q==v and i not in ids]
        if not v[0] or not v[1] or not candidates:missing.append([k,list(v)])
        else:ids.append(candidates[0])
    return ids,missing

def clip_counts(mask,x,y,viewport=(0,0,160,144),floor=(8,16,152,136)):
    """Count actual opaque artwork pixels, not transparent bounding boxes."""
    yy,xx=np.nonzero(mask);xx=xx+x;yy=yy+y
    def inside(box):
        l,t,r,b=box
        return (xx>=l)&(xx<r)&(yy>=t)&(yy<b)
    view=inside(viewport);play=inside(floor)
    return {'opaque_total':len(xx),'offscreen_opaque':int((~view).sum()),
            'wall_or_hud_overlap':int((view&~play).sum()),'visible_opaque':int(view.sum())}
