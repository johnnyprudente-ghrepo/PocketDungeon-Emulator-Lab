"""Phase 6.3: controlled active gameplay, actor-specific visual assertions and scene tests.
Run from any directory. A diagnostic WRAM injection never changes the on-disk ROM.
Both 4e.1 and 4f use the approved protected HUD.
"""
from __future__ import annotations
import argparse, hashlib, io, json, time, traceback
from pathlib import Path
from importlib.metadata import version
from compare_roms import static, oam, tick, pos

ROOT=Path(__file__).resolve().parents[1]
BUILDS={
 'previous':('4e.1','36fddffe873a47ac1d4eeacac506fec6ed4d9f707026a173e3979b28dc334e86'),
 'revised':('4f','af2e7c3c1eb5aa71dafcc5ccca050f73f78b7b9216c5cd69605d463f2c0ec193'), 'candidate':('4f.1','c07abdf152004ea4b144541337fab688f261aea4065d82d1ca873ea66e657b45')
}
DIRECTIONS={'right':(0,1,100,False),'left':(0,-1,100,True),'up':(1,-1,52,False),'down':(1,1,0,False)}
def snapshot(p):
    m=p.memory
    return {'position':pos(p),'player_hp':m[0xc002],'enemy_hp':m[0xc012],
            'frame_counter':m[0xc005],'room':m[0xc055],'boss':m[0xc05f],
            'game_over':m[0xc054],'victory':m[0xc057],'menu':m[0xc058],
            'lcd':m[0xff40],'oam':oam(p)}
def active(s):return not s['game_over'] and not s['victory'] and s['player_hp']>0 and (s['lcd']&0x82)==0x82
def uniform(im):return len(im.getcolors(160*144) or [])==1
def hero_parts(state,direction=None):
    # New deterministic renderer always emits hero TL,TR,BL,BR first.
    entries={e[0]:e for e in state['oam']['entries']}
    if any(i not in entries for i in range(4)):return None
    q=[entries[i] for i in range(4)]
    _,y,x,t,flags=q[0];flip=bool(flags&32);base=t-(1 if flip else 0)
    if base%4!=0 or base<0 or base>=148:return None
    if any((e[1],e[2],e[3],e[4])!=(y+dy,x+dx,base+(i^1 if flip else i),flags) for i,(e,(dy,dx)) in enumerate(zip(q,((0,0),(0,8),(8,0),(8,8))))):return None
    if not flags&8:return None
    if direction is not None:
        _,_,start,want_flip=DIRECTIONS[direction]
        if not (start<=base<start+48 and flip==want_flip):return None
    return {'x':x,'y':y,'tile':base,'flags':flags,'entries':q}
def actor_mask(memory,parts):
    # Return the actual 2bpp color-zero mask, accounting for CGB bank and flip.
    mask=[[False]*16 for _ in range(16)]
    x0,y0=parts['x'],parts['y']
    for _,y,x,t,flags in parts['entries']:
        bank=(flags>>3)&1;raw=list(memory[bank,0x8000+t*16:0x8010+t*16])
        if len(raw)!=16:raise ValueError('VRAM read length')
        for yy in range(8):
            src_y=7-yy if flags&64 else yy
            for xx in range(8):
                src_x=7-xx if flags&32 else xx
                mask[y-y0+yy][x-x0+xx]=bool((raw[2*src_y]|raw[2*src_y+1])&(128>>src_x))
    return mask
def compare_mask(on,off,parts,mask):
    x,y=parts['x'],parts['y'];counts={'transparent':0,'transparent_preserved':0,'opaque':0,'opaque_changed':0}
    if not(0<=x<=144 and 0<=y<=128):return None
    for dy in range(16):
        for dx in range(16):
            changed=on.getpixel((x+dx,y+dy))!=off.getpixel((x+dx,y+dy))
            if mask[dy][dx]:
                counts['opaque']+=1;counts['opaque_changed']+=int(changed)
            else:
                counts['transparent']+=1;counts['transparent_preserved']+=int(not changed)
    return counts

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--static-only',action='store_true');ap.add_argument('--output',type=Path,default=ROOT/'test-results/phase63/visual');ap.add_argument('--build',choices=[*BUILDS,'all'],default='all');args=ap.parse_args()
    out=args.output;out.mkdir(parents=True,exist_ok=True);report={'mode':'static' if args.static_only else 'runtime','checks':[],'builds':{},'limitations':['Controlled invulnerability and WRAM positioning isolate rendering; not proof of unassisted completion or equipment acquisition.','OAM limits count offscreen X entries because hardware scanline selection does.','Pixel-mask comparisons require stable paired frames; failed setup is REVIEW, not PASS.','Boss damage, economy, full dungeon completion and physical hardware still need manual checks.']}
    def mark(name,status,detail):
        report['checks'].append({'name':name,'status':status,'detail':detail})
    selected=BUILDS if args.build=='all' else {args.build:BUILDS[args.build]}
    paths={}
    for label,(suffix,sha) in selected.items():
        path=ROOT/'roms'/f'PocketDungeon-Test012.{suffix}.gbc';paths[label]=path
        try:checks=static(path,sha);report['builds'][label]={'static':checks}
        except Exception as exc:mark(label+' file','FAIL',str(exc));continue
        for name,ok in checks.items():mark(label+' '+name,'PASS' if ok else 'FAIL',ok)
    if args.static_only:
        mark('Full emulator execution','SKIP','Static-only requested. Runtime checks were NOT executed.')
    else:
        try:
            from pyboy import PyBoy
            from PIL import Image,ImageChops
            report['versions']={p:version(p) for p in ('pyboy','Pillow','numpy')}
        except Exception:
            mark('Runtime dependencies','FAIL',traceback.format_exc())
            PyBoy=None
        if PyBoy is not None:
            for label,path in paths.items():
                if not all(report['builds'].get(label,{}).get('static',{}).values()) or not report['builds'].get(label):continue
                strict=True;candidate=label=='candidate';folder=out/label;folder.mkdir(exist_ok=True);r=report['builds'][label]
                def check(name,ok,detail,candidate_only=False):
                    mark(label+' '+name,'PASS' if ok else 'FAIL',detail)
                def review(name,detail):mark(label+' '+name,'REVIEW',detail)
                def start(boss=None):
                    p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
                    if boss:p.button_press('start');p.button_press(boss)
                    tick(p,180)
                    if boss:p.button_release('start');p.button_release(boss)
                    tick(p,60);return p
                def img(p):return p.screen.image.copy().convert('RGB')
                def snap(p,name):im=img(p);im.save(folder/(name+'.png'));return im
                def protect(p):
                    # Controlled long-running render stress: keep invulnerability nonzero.
                    # No player HP overwrite, no combat-stat patch to ROM.
                    p.memory[0xc004]=32
                def hud_ok(p):
                    try:return list(p.memory[1,0x9800:0x9814])==[143]*20 and list(p.memory[0,0x9800:0x9814])[0]==148
                    except Exception:return False
                def scenario(name,fn):
                    try:r[name]=fn()
                    except Exception:mark(label+' '+name+' execution','FAIL',traceback.format_exc())
                def stress():
                    p=start();frames=[];previous=None;prev_state=None;start_time=time.perf_counter();direction=None
                    try:
                        initial=snapshot(p);snap(p,'active-start')
                        dirs=['right','left','down','up']
                        for i in range(600):
                            protect(p)
                            if i%16==0:
                                if direction:p.button_release(direction)
                                direction=dirs[(i//16)%4];p.button_press(direction)
                            if i%20==0:p.button_press('a')
                            if i%20==2:p.button_release('a')
                            tick(p);s=snapshot(p);im=img(p);h=hero_parts(s) if strict else None
                            delta=0 if prev_state is None else (s['frame_counter']-prev_state['frame_counter'])&255
                            diff=0 if previous is None else sum(v!=(0,0,0) for v in ImageChops.difference(previous,im).get_flattened_data())
                            visual=None
                            if h and 0<=h['x']<=144 and 0<=h['y']<=128:
                                visual=len(im.crop((h['x'],h['y'],h['x']+16,h['y']+16)).getcolors(256) or [])
                            rec={'frame':i,'direction':direction,'position':s['position'],'hp':s['player_hp'],'room':s['room'],'boss':s['boss'],'active':active(s),'lcd':s['lcd'],'delta':delta,'uniform':uniform(im),'changed_pixels':diff,'oam_peak':s['oam']['peak'],'over':s['oam']['over'],'actor_complete':bool(h) if strict else None,'hero_crop_colors':visual,'attack_phase':p.memory[0xc007]}
                            frames.append(rec)
                            if i%60==0 or rec['uniform'] or rec['over'] or (strict and not rec['actor_complete']):
                                im.save(folder/f'active-{i:03}.png')
                            previous=im;prev_state=s
                        if direction:p.button_release(direction)
                        p.button_release('a');snap(p,'active-end')
                        all_active=all(f['active'] for f in frames);updates=sum(f['delta'] for f in frames[1:]);peak=max(f['oam_peak'] for f in frames)
                        attacks=sum(f['attack_phase']!=0 for f in frames)
                        check('600 active frames',len(frames)==600 and all_active,{'active_frames':sum(f['active'] for f in frames),'start_hp':initial['player_hp'],'end_hp':frames[-1]['hp']})
                        check('active frame cadence',updates>=int(599*.90),{'game_logic_updates':updates,'emulator_frames':599},True)
                        check('active movement and attacks',len({tuple(f['position']) for f in frames})>12 and attacks>0,{'distinct_positions':len({tuple(f['position']) for f in frames}),'attack_frames':attacks})
                        check('no active blank frames',not any(f['uniform'] for f in frames),[f['frame'] for f in frames if f['uniform']],True)
                        check('active scanline budget',peak<=10,{'peak':peak,'over_frames':sum(f['over']>0 for f in frames)},True)
                        if strict:check('active hero 4 component identity',all(f['actor_complete'] for f in frames),{'complete':sum(f['actor_complete'] for f in frames),'total':600});check('active hero region not uniform',all(f['hero_crop_colors'] is not None and f['hero_crop_colors']>1 for f in frames),{'uniform_or_missing':sum(not f['hero_crop_colors'] or f['hero_crop_colors']==1 for f in frames)})
                        return {'frames':frames,'host_fps':600/max(time.perf_counter()-start_time,1e-9)}
                    finally:p.stop(save=False)
                scenario('active_stress',stress)

                def walking():
                    results={}
                    for direction,(axis,sign,base,flip) in DIRECTIONS.items():
                        p=start();samples=[]
                        try:
                            before=pos(p);p.button_press(direction)
                            for i in range(32):
                                protect(p);tick(p);s=snapshot(p);h=hero_parts(s,direction) if strict else None
                                samples.append({'frame':i,'position':s['position'],'hero':h,'oam_peak':s['oam']['peak']})
                                if i in (0,3,11,19,27,31):snap(p,f'walk-{direction}-{i:02}')
                            p.button_release(direction)
                            distance=[sign*(s['position'][axis]-before[axis]) for s in samples]
                            latency=next((i+1 for i,d in enumerate(distance) if d>0),None)
                            check('walk '+direction,max(distance)>=16 and latency is not None and latency<=3,{'distance':max(distance),'input_response_frames':latency})
                            check('walk '+direction+' scanline',max(s['oam_peak'] for s in samples)<=10, max(s['oam_peak'] for s in samples),True)
                            if strict:
                                # Permit two warm-up pipeline frames. Require exact quadrant and facing identity.
                                valid=samples[2:];parts=[s['hero'] for s in valid]
                                distinct={h['tile'] for h in parts if h}
                                check('walk '+direction+' directional image',all(parts) and len(distinct)>=2,{'complete_correct':sum(h is not None for h in parts),'total':len(parts),'tile_starts':sorted(distinct)})
                            results[direction]={'distance':max(distance),'latency':latency,'samples':samples}
                        finally:p.stop(save=False)
                    return results
                scenario('walking',walking)

                def transparency():
                    if not strict:review('pixel-perfect armor transparency','4d-specific deterministic actor slots; legacy images retained in prior Phase 6');return {}
                    results={}
                    for armor in range(4):
                        p=start()
                        try:
                            # Isolated visual fixture: move away from enemies, set armor tier in WRAM;
                            # this does not claim an in-game upgrade purchase.
                            p.memory[0xc023]=armor;p.button_press('right')
                            for i in range(28):protect(p);tick(p)
                            p.button_release('right')
                            for i in range(4):protect(p);tick(p)
                            saved=io.BytesIO();p.save_state(saved)
                            protect(p);tick(p);on=snap(p,f'armor-{armor}-obj-on');s=snapshot(p);parts=hero_parts(s)
                            if not parts:
                                check(f'armor {armor} actor identity',False,s['position']);continue
                            expected_base=100+armor*12
                            check(f'armor {armor} source tile range',expected_base<=parts['tile']<expected_base+12,parts['tile'])
                            mask=actor_mask(p.memory,parts)
                            saved.seek(0);p.load_state(saved);p.memory[0xff40]&=0xfd;protect(p);tick(p);off=snap(p,f'armor-{armor}-obj-off')
                            if p.memory[0xff40]&2:
                                review(f'armor {armor} transparency','LCDC OBJ bit was rewritten by ROM before paired capture');continue
                            counts=compare_mask(on,off,parts,mask);ImageChops.difference(on,off).save(folder/f'armor-{armor}-difference.png')
                            if counts is None:review(f'armor {armor} transparency','Hero clipped by viewport');continue
                            results[str(armor)]=counts
                            # Transparent cells must be identical; opaque color may equal floor by coincidence.
                            check(f'armor {armor} transparency',counts['transparent']>0 and counts['transparent_preserved']==counts['transparent'] and counts['opaque_changed']>=int(counts['opaque']*.9),counts)
                        finally:p.stop(save=False)
                    return results
                scenario('transparency',transparency)

                def bosses():
                    results={}
                    for direction,bid,hp in [('left',1,8),('up',2,12),('right',3,16)]:
                        p=start(direction)
                        try:
                            initial=snapshot(p);snap(p,f'boss-{direction}-start');check('boss '+direction+' identity',initial['boss']==bid and initial['enemy_hp']==hp,{'id':initial['boss'],'hp':initial['enemy_hp'],'room':initial['room']})
                            if label!='reference':check('boss '+direction+' dedicated arena',initial['room']==8,initial['room'])
                            trace=[];dirs=['up','left','down','right']
                            for move in dirs:
                                p.button_press(move)
                                for f in range(30):
                                    protect(p);tick(p);s=snapshot(p)
                                    trace.append({'position':s['position'],'room':s['room'],'peak':s['oam']['peak'],'over':s['oam']['over'],'active':active(s),'hero':bool(hero_parts(s)) if strict else None,'enemy_pos':[p.memory[0xc010],p.memory[0xc011]],'boss_tile':next((e[3] for e in s['oam']['entries'] if e[0]==4),None) if strict else None})
                                    if f in (0,15,29) or s['oam']['over']:snap(p,f'boss-{direction}-{move}-{f:02}')
                                p.button_release(move)
                            check('boss '+direction+' navigation',len({tuple(t['position']) for t in trace})>4 and all(t['room']==initial['room'] for t in trace),{'distinct_positions':len({tuple(t['position']) for t in trace})})
                            check('boss '+direction+' scanline',all(t['peak']<=10 for t in trace),{'peak':max(t['peak'] for t in trace),'over_frames':sum(t['over']>0 for t in trace)},True)
                            if strict:
                                check('boss '+direction+' hero identity',all(t['hero'] for t in trace),{'frames':len(trace)})
                                check('boss '+direction+' actual boss sprite',all(t['boss_tile'] in range(176,176+4*(16 if bid==3 else 9)) for t in trace) if label!='previous' else all(t['boss_tile']==0xef+bid for t in trace),{'tile_ids':sorted({str(t['boss_tile']) for t in trace})})
                                check('boss '+direction+' active HUD',hud_ok(p),{'row':list(p.memory[0,0x9800:0x9814])})
                                # Controlled position just outside the upper-left pillar: original collision box
                                # accepts x=32 boundary, blocks x>32 with y=48.
                                p.memory[0xc000]=24;p.memory[0xc001]=48;p.button_press('right')
                                corridor=[]
                                for i in range(20):protect(p);tick(p);corridor.append(pos(p))
                                p.button_release('right')
                                check('boss '+direction+' pillar collision',all(x<=32 for x,y in corridor) and max(x for x,y in corridor)>24,corridor)
                                p.memory[0xc000]=80;p.memory[0xc001]=136;p.button_press('down')
                                for i in range(24):protect(p);tick(p)
                                p.button_release('down')
                                check('boss '+direction+' locked arena',p.memory[0xc055]==8 and p.memory[0xc001]<=144,{'room':p.memory[0xc055],'position':pos(p)})
                                snap(p,f'boss-{direction}-exit-attempt')
                                # Test the renderer independently of sword AI: a controlled HP decrement.
                                bar_before=list(p.memory[0,0x9a2f:0x9a33])
                                current_hp=p.memory[0xc012]
                                if current_hp>1:
                                    p.memory[0xc012]=current_hp-1
                                    for _ in range(3):protect(p);tick(p)
                                    bar_after=list(p.memory[0,0x9a2f:0x9a33])
                                    check('boss '+direction+' meter changes with HP',bar_before!=bar_after,{'before':bar_before,'after':bar_after,'diagnostic_hp':current_hp-1})
                                    snap(p,f'boss-{direction}-meter-changed')
                                else:review('boss '+direction+' meter changes with HP','HP fixture not available')
                            results[direction]={'initial':{k:v for k,v in initial.items() if k!='oam'},'frames':trace}
                        finally:p.stop(save=False)
                    return results
                scenario('bosses',bosses)

                def menus():
                    results={}
                    for menu,key in [('inventory','select'),('shop','b')]:
                        p=start()
                        try:
                            before=snap(p,menu+'-before');p.button_press(key);tick(p,2);p.button_release(key);tick(p,12);opened=snap(p,menu+'-open')
                            opened_lcd=p.memory[0xff40];p.button_press('b');tick(p,2);p.button_release('b');tick(p,12);closed=snap(p,menu+'-closed');s=snapshot(p)
                            changed=before.tobytes()!=opened.tobytes() and opened.tobytes()!=closed.tobytes()
                            check(menu+' open and close',changed and not(opened_lcd&2) and active(s),{'opened_lcd':opened_lcd,'closed_lcd':s['lcd'],'changed':changed})
                            if strict:check(menu+' HUD and actor restored',hud_ok(p) and bool(hero_parts(s)),{'hud':hud_ok(p),'hero':bool(hero_parts(s))})
                            results[menu]={'opened_lcd':opened_lcd,'closed_lcd':s['lcd'],'changed':changed}
                        finally:p.stop(save=False)
                    return results
                scenario('menus',menus)
                def polish():
                    from collections import Counter
                    results={}
                    def luminance(rgb):
                        c=[v/255 for v in rgb];c=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in c]
                        return sum(x*y for x,y in zip(c,(.2126,.7152,.0722)))
                    for menu,key in [('inventory','select'),('shop','b')]:
                        p=start();trace=[]
                        try:
                            p.button_press(key)
                            for i in range(16):
                                if i==2:p.button_release(key)
                                tick(p);im=img(p);trace.append({'frame':i,'lcd':p.memory[0xff40],'uniform':uniform(im)})
                                if i<8:snap(p,f'polish-{menu}-entry-{i:02}')
                            im=snap(p,f'polish-{menu}-contrast');colors=Counter(im.get_flattened_data()).most_common(2)
                            ratio=None
                            if len(colors)==2:
                                lum=sorted(luminance(c) for c,n in colors);ratio=(lum[1]+.05)/(lum[0]+.05)
                            check(menu+' measured contrast',ratio is not None and ratio>=4.5,{'ratio':ratio,'dominant_colors':colors},True)
                            p.button_press('b');exit_trace=[]
                            for i in range(16):
                                if i==2:p.button_release('b')
                                tick(p);im=img(p);exit_trace.append({'frame':i,'lcd':p.memory[0xff40],'uniform':uniform(im)})
                                if i<8:snap(p,f'polish-{menu}-exit-{i:02}')
                            results[menu]={'contrast':ratio,'entry':trace,'exit':exit_trace,'blank_frames':sum(x['uniform'] or not x['lcd']&128 for x in trace+exit_trace)}
                        finally:p.stop(save=False)
                    # Deliberately overlap hero with bottom boss strip, then compare
                    # identical saved state with OBJ on/off. HUD should be pixel-identical.
                    p=start('up')
                    try:
                        p.memory[0xc000]=80;p.memory[0xc001]=144
                        for _ in range(4):protect(p);tick(p)
                        saved=io.BytesIO();p.save_state(saved);protect(p);tick(p);on=snap(p,'polish-hud-obj-on');h=hero_parts(snapshot(p))
                        attrs=list(p.memory[1,0x9a20:0x9a33]);saved.seek(0);p.load_state(saved);p.memory[0xff40]&=0xfd;protect(p);tick(p);off=snap(p,'polish-hud-obj-off')
                        overlap=h is not None and h['y']<144 and h['y']+16>136
                        if not overlap or p.memory[0xff40]&2:review('boss HUD overlap fixture','No valid overlapping paired frame')
                        else:
                            diff=ImageChops.difference(on.crop((0,136,152,144)),off.crop((0,136,152,144)))
                            diff.save(folder/'polish-hud-difference.png');changed=sum(v!=(0,0,0) for v in diff.get_flattened_data())
                            check('boss HUD protected pixels',changed==0 and all(a&128 for a in attrs),{'changed_pixels':changed,'attributes':attrs},True)
                            results['hud']={'changed_pixels':changed,'attributes':attrs}
                    finally:p.stop(save=False)
                    # Actual logical and shadow OAM tuples, same renderer output buffer.
                    # A missing optional sprite can be legitimate capacity culling.
                    p=start();samples=[]
                    try:
                        for i in range(120):
                            protect(p)
                            if i%20==0:p.button_press('a')
                            if i%20==2:p.button_release('a')
                            tick(p);m=p.memory;logical=list(m[0xc800:0xc8a0]);shadow=list(m[0xc900:0xc9a0]);out=[tuple(shadow[j:j+4]) for j in range(0,160,4) if shadow[j]]
                            slots={str(k):tuple(logical[k*4:k*4+4]) for k in [19,20,21,22,16,17,18,*range(26,35)] if 9<=logical[k*4]<160 and 0<logical[k*4+1]<168}
                            samples.append({'frame':i,'requested':slots,'present':[k for k,v in slots.items() if v in out],'peak':snapshot(p)['oam']['peak']})
                            if i%20==3:snap(p,f'polish-combat-{i:03}')
                        check('combat scanline budget',all(x['peak']<=10 for x in samples),max(x['peak'] for x in samples),True)
                        requested=sum(len(x['requested']) for x in samples);present=sum(len(x['present']) for x in samples)
                        review('combat effect retention',{'requested':requested,'present':present,'reason':'Tuple evidence only; culling and logical/shadow timing require review; no guaranteed loot fixture.'})
                        results['effects']=samples
                    finally:p.stop(save=False)
                    return results
                scenario('polish',polish)

                def terminal():
                    res={}
                    for mode in ('game_over','victory'):
                        p=start('left' if mode=='victory' else None)
                        try:
                            # Controlled event injection, not an earned victory/death.
                            p.memory[0xc012 if mode=='victory' else 0xc002]=0
                            transition=[]
                            for i in range(16):
                                tick(p);im=snap(p,f'{mode}-{i:02}');s=snapshot(p);transition.append({'lcd':s['lcd'],'uniform':uniform(im),'game_over':s['game_over'],'victory':s['victory']})
                            check(mode+' event',bool(transition[-1][mode]),transition[-1])
                            check(mode+' no LCD blanking',all(t['lcd']&128 and not t['uniform'] for t in transition),transition,True)
                            res[mode]=transition
                        finally:p.stop(save=False)
                    return res
                scenario('terminal',terminal)
                def restarts():
                    p=start();result=[]
                    try:
                        for i in range(5):
                            # Seed nonzero progression, then enter terminal state via player HP.
                            for addr,val in ((0xc020,7),(0xc021,3),(0xc022,3),(0xc023,3),(0xc002,0)):p.memory[addr]=val
                            tick(p,18)
                            if not p.memory[0xc054]:
                                check('restart '+str(i+1),False,'Terminal entry not reached');break
                            p.button_press('start');tick(p);p.button_release('start')
                            found=None
                            for j in range(180):
                                tick(p);s=snapshot(p)
                                if active(s) and p.memory[0xc020]==0 and p.memory[0xc021]==0 and p.memory[0xc022]==1 and p.memory[0xc023]==0:
                                    found={'frame':j+1,'health':s['player_hp'],'room':s['room'],'boss':s['boss'],'victory':s['victory']}
                                    protect(p);break
                            check('restart '+str(i+1),found is not None,found or 'No reset state within 180 frames')
                            if found is None:break
                            result.append(found);snap(p,f'restart-{i+1}')
                        check('five consecutive restart cycles',len(result)==5,len(result))
                        return result
                    finally:p.stop(save=False)
                if strict:scenario('restarts',restarts)
            # Relative movement and cadence across ROMs.
            if 'candidate' in report['builds'] and 'previous' in report['builds']:
                c=report['builds']['candidate'].get('walking',{});q=report['builds']['previous'].get('walking',{})
                for d in DIRECTIONS:
                    if d in c and d in q:
                        x,y=c[d],q[d];ok=x['distance']>=y['distance']-1 and x['latency'] is not None and y['latency'] is not None and x['latency']<=y['latency']
                        mark('candidate relative movement '+d,'PASS' if ok else 'FAIL',{'candidate':x['distance'],'previous':y['distance'],'candidate_latency':x['latency'],'previous_latency':y['latency']})
    # Compare actual transition blank counts; do not claim improvement from cycle estimates.
    if not args.static_only and all(k in report['builds'] for k in ('previous','candidate')):
        for menu in ('inventory','shop'):
            x=report['builds']['candidate'].get('polish',{}).get(menu);y=report['builds']['previous'].get('polish',{}).get(menu)
            if x and y:mark('candidate '+menu+' blank-frame comparison','PASS' if x['blank_frames']<=y['blank_frames'] else 'FAIL',{'candidate':x['blank_frames'],'previous':y['blank_frames']})
        mark('ordinary room transition blanking','REVIEW','Faster upload verified in isolated harness; natural doorway transition not asserted by this suite.')
    report['summary']={s:sum(c['status']==s for c in report['checks']) for s in ('PASS','FAIL','REVIEW','SKIP')}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (out/'report.md').write_text('# Phase 6.3 extended visual regression\n\nMode: '+report['mode']+'\n\n'+str(report['summary'])+'\n\n| Check | Status |\n|---|---|\n'+'\n'.join('| '+c['name']+' | '+c['status']+' |' for c in report['checks'])+'\n\n## Limitations\n'+'\n'.join('- '+x for x in report['limitations'])+'\n\nREVIEW and SKIP are not passes. See JSON and PNG artifacts.\n')
    print(report['summary']);return int(report['summary']['FAIL']>0)
if __name__=='__main__':raise SystemExit(main())
