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
        # Known issue: report true opaque clipping and wall/HUD overlap separately
        # from missing eligible tiles. Do not label a clipped sprite as fully OK.
        for side,xy in [('left',(16,80)),('right',(152,80)),('top',(80,24)),('bottom',(80,144))]:
            try:
                sig,im,steps=render_stable(p,pin(bid,hp,2,xy,(80,80)),True)
                im.save(out/f'{d}-edge-{side}.png')
                pad=12 if n==4 else 8
                x=p.memory[0xc805]-8-pad;y=p.memory[0xc804]-16-pad
                if (p.memory[0xc010],p.memory[0xc011])!=xy:
                    raise RuntimeError(f'edge fixture moved: expected {xy}, actual {(p.memory[0xc010],p.memory[0xc011])}')
                mask=np.array([[int(v)!=0 for v in row] for row in artwork(bid,2)],dtype=bool)
                c=clip_counts(mask,x,y)
                expected=[(y+8*j,x+8*i,176+2*n*n+j*n+i,8|palette)
                          for j in range(n) for i in range(n)]
                eligible=[e for e in expected if -8<e[0]<144 and -8<e[1]<160]
                observed=[e[1:] for e in entries(sig[0]) if e[4]==(8|palette) and 176<=e[3]<176+4*n*n]
                missing=[e for e in eligible if e not in observed]
                unexpected=[e for e in observed if e not in eligible]
                detail={**c,'intended_origin':[x,y],'boss_center':[p.memory[0xc010],p.memory[0xc011]],
                        'eligible_tiles':len(eligible),'observed_tiles':len(observed),'missing_visible':missing,
                        'unexpected':unexpected,'stable_ticks':steps,'peak_scanline':snapshot(p)['oam']['peak']}
                # Actual OAM selection must still contain every viewport-eligible tile.
                check(f'{d} {side} edge eligible tiles',not missing and not unexpected and detail['peak_scanline']<=10,detail)
                mark(f'{d} {side} edge opaque clipping','REVIEW' if c['offscreen_opaque'] or c['wall_or_hud_overlap'] else 'PASS',detail)
            except Exception as exc:
                check(f'{d} {side} edge capture',False,f'{type(exc).__name__}: {exc}')
    finally:
        state.seek(0);p.load_state(state)
