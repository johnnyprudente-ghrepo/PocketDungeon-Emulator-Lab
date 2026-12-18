"""Phase 6.3.1 synchronized boss transparency / edge diagnostics.
Phase selection pins the existing timer and motion-hold state in emulator WRAM;
it does not substitute sprite IDs, change VRAM, or alter the cartridge.
"""
from phase631_capture import paired_capture,render_stable,entries,metrics,pixel_ok,clip_counts
from phase63_boss import boss_parts
from build_test012_4f import art,artwork,PALETTES
import numpy as np,io
from compare_roms import tick
from phase63_visual import snapshot

def pin(bid,hp,phase,boss=(80,56),hero=(80,128)):
    # c005 is incremented before boss chase; choose an interior timer value
    # avoiding modulo 2/4/8 movement ticks, and animation phase boundaries.
    timer=[2,34,2,10][phase]
    def prepare(p):
        m=p.memory
        for addr,v in ((0xc000,hero[0]),(0xc001,hero[1]),(0xc010,boss[0]),(0xc011,boss[1]),
                       (0xc012,hp),(0xc004,32),(0xc003,0),(0xc007,0),(0xc005,timer),
                       (0xc9a9,boss[0]),(0xc9aa,boss[1]),(0xc9ab,10 if phase>=2 else 0),
                       (0xc05a,0),(0xc05b,0),(0xc050,0),(0xc051,0),(0xc052,0),(0xc053,0)):
            m[addr]=v
    return prepare

def run_boss_capture(p,bid,d,hp,n,out,check,mark):
    palette=PALETTES[bid]
    state=io.BytesIO();p.save_state(state)
    try:
        for phase in range(4):
            try:
                pair=paired_capture(p,pin(bid,hp,phase),out,f'{d}-phase-{phase}')
                # Exact complete shape, requested actual phase, actual tile readback.
                part=boss_parts({'oam':{'entries':pair['entries']}},n,palette)
                valid=part is not None and part['frame']==phase and 0<=part['x']<=160-n*8 and 8<=part['y']<=136-n*8
                check(f'{d} phase {phase} synchronized composite',valid,{'part':part,'stable_ticks':pair['ticks'],'outside_changed':pair['outside']})
                actual=bytes(p.memory[1,0x8b00:0x8b00+len(art(bid))])
                check(f'{d} phase {phase} uploaded tiles exact',actual==art(bid),{'bytes':len(actual)})
                if not valid:
                    check(f'{d} phase {phase} transparency',False,'requested phase or interior composite not obtained');continue
                c=metrics(pair,[e[0] for e in part['entries']])
                # No other actor overlap is allowed in this isolated fixture.
                check(f'{d} phase {phase} transparency',pixel_ok(c) and c['excluded_overlap']==0,c)
            except Exception as exc:
                check(f'{d} phase {phase} synchronized transparency',False,f'{type(exc).__name__}: {exc}')
        # Full phase × boundary coverage. Expect every tile, exact phase, zero
        # opaque clipping and actual synchronized transparency, not just geometry.
        boundaries=[('left',(16,80)),('right',(152,80)),('top',(80,24)),('bottom',(80,144)),
                    ('top-left',(16,24)),('top-right',(152,24)),('bottom-left',(16,144)),('bottom-right',(152,144))]
        for phase in range(4):
            for side,xy in boundaries:
                name=f'{d}-phase-{phase}-edge-{side}'
                try:
                    pair=paired_capture(p,pin(bid,hp,phase,xy,(80,80)),out,name)
                    if (p.memory[0xc010],p.memory[0xc011])!=xy:
                        raise RuntimeError(f'edge fixture moved: expected {xy}, actual {(p.memory[0xc010],p.memory[0xc011])}')
                    pad=4*(n-1)
                    want_x=max(8,min(152-n*8,pair['logical'][5]-8-pad))
                    want_y=max(16,min(136-n*8,pair['logical'][4]-16-pad))
                    part=boss_parts({'oam':{'entries':pair['entries']}},n,palette)
                    valid=part is not None and part['frame']==phase and (part['x'],part['y'])==(want_x,want_y)
                    mask=np.array([[v!='0' for v in row] for row in artwork(bid,phase)],dtype=bool)
                    c=clip_counts(mask,part['x'],part['y']) if part else clip_counts(mask,want_x,want_y)
                    peak=snapshot(p)['oam']['peak']
                    detail={**c,'expected_origin':[want_x,want_y],'part':part,'boss_center':list(xy),
                            'stable_ticks':pair['ticks'],'peak_scanline':peak}
                    check(name+' complete bounded composite',valid and peak<=10 and c['offscreen_opaque']==0 and c['wall_or_hud_overlap']==0,detail)
                    if not valid:
                        check(name+' transparency',False,'missing or incorrectly placed phase');continue
                    px=metrics(pair,[e[0] for e in part['entries']])
                    check(name+' transparency',pixel_ok(px) and px['excluded_overlap']==0,px)
                except Exception as exc:
                    check(name+' capture',False,f'{type(exc).__name__}: {exc}')
    finally:
        state.seek(0);p.load_state(state)
