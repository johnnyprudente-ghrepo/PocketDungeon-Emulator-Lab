"""Natural doorway transitions in both ROMs, driven only by D-pad movement.
Read generated neighbour/collision tables to plan routes; never write position,
room, graph, enemy records, kill count or door state. Invulnerability fixture
prevents unrelated death during traversal.
"""
from pathlib import Path
from collections import deque
import argparse,json,traceback,statistics
from phase63_visual import BUILDS,snapshot,active,uniform,hero_parts
from compare_roms import static,tick
ROOT=Path(__file__).resolve().parents[1]
DIRECTIONS=('left','right','up','down')
VECTORS=((-1,0),(1,0),(0,-1),(0,1))
APPROACH=((20,80),(148,80),(80,28),(80,140))
OPPOSITE=(1,0,3,2)
LIMITS=(16,24,152,144)

def graph_from_bytes(raw,n):
    if not 4<=n<=8 or len(raw)!=32:raise ValueError(f'invalid room count/table {n}/{len(raw)}')
    graph=[[None if x==255 else x for x in raw[r*4:r*4+4]] for r in range(n)]
    for r,row in enumerate(graph):
        for d,v in enumerate(row):
            if v is not None and (v>=n or v==r or graph[v][OPPOSITE[d]]!=r):
                raise ValueError(f'invalid reciprocal doorway {r} {d} {v}')
    seen={0};todo=[0]
    while todo:
        for v in graph[todo.pop()]:
            if v is not None and v not in seen:seen.add(v);todo.append(v)
    if len(seen)!=n:raise ValueError('generated graph disconnected')
    return graph

def blocked(point,rect):
    x,y=point;l,t,r,b=LIMITS
    if not(l<=x<=r and t<=y<=b):return True
    a,c,d,e=rect # left,right,top,bottom from actual WRAM
    return a<x<=c and d<y<=e

def route(start,goal,rect):
    """BFS with the legacy player center collision bounds and open corridors."""
    start,goal=tuple(start),tuple(goal)
    if start==goal:return []
    if blocked(goal,rect):raise ValueError(f'approach {goal} blocked by {rect}')
    q=deque([start]);parents={start:None}
    while q:
        u=q.popleft()
        for d,(dx,dy) in enumerate(VECTORS):
            v=(u[0]+dx,u[1]+dy)
            if v in parents or blocked(v,rect):continue
            parents[v]=(u,d)
            if v==goal:
                out=[]
                while parents[v] is not None:
                    v,d=parents[v];out.append(d)
                return out[::-1]
            q.append(v)
    raise ValueError(f'no path {start}->{goal}, rectangle {rect}')

def protection_tick(p):
    p.memory[0xc004]=32;tick(p)

def position(p):return (p.memory[0xc000],p.memory[0xc001])
def room(p):return p.memory[0xc055]

def approach_ok(point,goal):
    x,y=point;gx,gy=goal
    # Actual ROM door apertures: horizontal Y 76..99, vertical X 72..95.
    # Keep a margin from the trigger and avoid requiring an exact pixel.
    if gx==20:return 17<=x<=23 and 78<=y<=96
    if gx==148:return 145<=x<=151 and 78<=y<=96
    if gy==28:return 25<=y<=31 and 74<=x<=93
    if gy==140:return 137<=y<=143 and 74<=x<=93
    return point==goal

def walk_to(p,goal,expected,limit=2000):
    used=0;failed=set();trace=[]
    while used<limit:
        start=position(p)
        if approach_ok(start,goal):return used
        rect=tuple(p.memory[0xc188:0xc18c])
        # Replan from observed coordinates after every short input pulse.
        # Failed directed edges are excluded rather than repeating a stuck move.
        q=deque([start]);parents={start:None};end=None
        while q:
            u=q.popleft()
            if approach_ok(u,goal):end=u;break
            for d,(dx,dy) in enumerate(VECTORS):
                v=(u[0]+dx,u[1]+dy)
                if v in parents or blocked(v,rect) or (u,d) in failed:continue
                # Never step onto a door trigger while approaching.
                if v[0] in (16,152) or v[1] in (24,144):continue
                parents[v]=(u,d);q.append(v)
        if end is None:raise RuntimeError(f'no observed route {start}->{goal}; rect={rect}; blocked={len(failed)}')
        steps=[]
        while parents[end] is not None:
            end,d=parents[end];steps.append(d)
        d=steps[-1];key=DIRECTIONS[d]
        p.button_press(key)
        try:protection_tick(p);used+=1
        finally:p.button_release(key)
        for _ in range(3):protection_tick(p);used+=1
        if room(p)!=expected:raise RuntimeError('unexpected doorway during approach pulse')
        now=position(p);trace.append((start,key,now))
        if now==start:failed.add((start,d))
        if len(trace)>20 and len(set(v[2] for v in trace[-20:]))<=2:
            failed.add((start,d))
    raise RuntimeError(f'route frame limit; goal={goal}, current={position(p)}, last={trace[-12:]}')

def sample(p,i):
    s=snapshot(p);im=p.screen.image.copy().convert('RGB')
    return {'frame':i,'room':s['room'],'position':s['position'],'lcd':s['lcd'],'blank':uniform(im) or not bool(s['lcd']&128),
            'active':active(s),'hero':bool(hero_parts(s)),'peak':s['oam']['peak']},im
def cross(p,current,d,dest,out,index):
    approach_frames=walk_to(p,APPROACH[d],current)
    before=p.screen.image.copy();before.save(out/f'{index:02}-{current}-{dest}-before.png')
    trace=[];crossed=False;key=DIRECTIONS[d];p.button_press(key)
    try:
        for f in range(36):
            protection_tick(p);s,im=sample(p,f);trace.append(s)
            if s['blank'] or s['room']!=current:im.save(out/f'{index:02}-{current}-{dest}-frame-{f:02}.png')
            if s['room']!=current:
                if s['room']!=dest:raise RuntimeError(f'expected room {dest}, got {s["room"]}')
                crossed=True;break
    finally:p.button_release(key)
    if not crossed:raise RuntimeError(f'door {current} {key} to {dest} never activated at {position(p)}')
    transition_index=len(trace)-1
    for i in range(16):
        protection_tick(p);s,im=sample(p,len(trace));trace.append(s)
        if i<6 or s['blank']:im.save(out/f'{index:02}-{current}-{dest}-settle-{i:02}.png')
        if s['room']!=dest:raise RuntimeError('room changed unexpectedly after crossing')
    final=trace[-1];p.screen.image.save(out/f'{index:02}-{current}-{dest}-after.png')
    hud=list(p.memory[1,0x9800:0x9814])==[143]*20 and p.memory[0,0x9800]==148
    # At least the final four consecutive frames must show restored gameplay.
    restored=all(s['active'] and s['hero'] and not s['blank'] and s['peak']<=10 for s in trace[-4:]) and hud
    return dict(source=current,dest=dest,direction=key,approach_frames=approach_frames,
                blank_frames=sum(s['blank'] for s in trace),post_switch_blank=sum(s['blank'] for s in trace[transition_index:]),
                restored=restored,hud=hud,trace=trace)

def main():
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--static-only',action='store_true');a=a.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    checks=[];results={}
    def mark(name,status,detail):checks.append(dict(name=name,status=status,detail=detail))
    def check(name,ok,detail):mark(name,'PASS' if ok else 'FAIL',detail)
    for label,(suffix,sha) in BUILDS.items():
        path=ROOT/'roms'/f'PocketDungeon-Test012.{suffix}.gbc';s=static(path,sha)
        for name,ok in s.items():check(label+' '+name,ok,ok)
        if a.static_only or not all(s.values()):continue
        from pyboy import PyBoy
        out=a.output/label;out.mkdir(exist_ok=True)
        p=PyBoy(str(path),window='null',sound_emulated=False);p.set_emulation_speed(0)
        try:
            tick(p,240)
            n=p.memory[0xc19f]//3
            graph=graph_from_bytes(bytes(p.memory[0xc1a0:0xc1c0]),n)
            check(label+' valid connected reciprocal graph',room(p)==0 and not p.memory[0xc05f] and p.memory[0xc19f]==3*n,{'rooms':n,'graph':graph})
            visited=set();done=set();crossings=[]
            def traverse(src,d,dest):
                if room(p)!=src:raise RuntimeError(f'route expected {src}, actual {room(p)}')
                result=cross(p,src,d,dest,out,len(crossings)+1);crossings.append(result);done.add((src,d))
                check(f'{label} natural {src} {DIRECTIONS[d]} {dest}',result['restored'],{k:v for k,v in result.items() if k!='trace'})
            def visit(src):
                visited.add(src)
                for d,dest in enumerate(graph[src]):
                    if dest is None or (src,d) in done:continue
                    # Reserve the return direction during recursion to avoid
                    # double traversal of the parent edge.
                    traverse(src,d,dest);done.add((dest,OPPOSITE[d]))
                    if dest not in visited:visit(dest)
                    traverse(dest,OPPOSITE[d],src)
            visit(0)
            expected={(r,d) for r,row in enumerate(graph) for d,v in enumerate(row) if v is not None}
            actually={(x['source'],DIRECTIONS.index(x['direction'])) for x in crossings}
            check(label+' all generated directed doors exercised',actually==expected and len(visited)==n and room(p)==0,{'visited':sorted(visited),'tested':len(actually),'expected':len(expected),'final_room':room(p)})
            results[label]={'graph':graph,'crossings':crossings,'max_blank':max((c['blank_frames'] for c in crossings),default=0),'mean_blank':statistics.mean(c['blank_frames'] for c in crossings) if crossings else 0}
        except Exception:check(label+' natural doorway execution',False,traceback.format_exc())
        finally:p.stop(save=False)
    if set(results)==set(BUILDS):
        b=results['previous']['max_blank'];c=results['candidate']['max_blank']
        # Different random layouts are allowed. Compare observed worst-case;
        # report a review rather than falsely attributing variation to ROM.
        mark('candidate vs baseline doorway blanking','PASS' if c<=b+2 else 'REVIEW',{'previous_max':b,'candidate_max':c,'tolerance_frames':2})
    if a.static_only:mark('Full emulator execution','SKIP','static only')
    report=dict(mode='static' if a.static_only else 'runtime',checks=checks,builds=results,limitations=['Actual D-pad movement in generated rooms. Only temporary player invulnerability is set.','One naturally generated dungeon per ROM; graphs can differ. No claim of all possible seeds or unassisted enemy combat.','At least four restored consecutive active frames required after crossing.'])
    report['summary']={s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','REVIEW','SKIP')}
    (a.output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.output/'report.md').write_text('# Phase 6.3.3 natural doors\n\n'+str(report['summary'])+'\n\n'+'\n'.join(f"- {c['status']}: {c['name']}" for c in checks)+'\n')
    print(report['summary']);return int(any(c['status']=='FAIL' for c in checks))
if __name__=='__main__':raise SystemExit(main())
