"""Phase 4 reference validation; run from repository root."""
import argparse, hashlib, json, time, traceback
from pathlib import Path
from importlib.metadata import version

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / 'roms/PocketDungeon-Test012.3a.gbc'
EXPECTED = 'ffcfedbf65e6baa365a1b3ef853bc0239f53bec9794829d502153b0505ba97c9'
LOGO = bytes.fromhex('ceed6666cc0d000b03730083000c000d0008111f8889000edccc6ee6dddd d999bbbb67636e0eecccdddc999fbbb9333e'.replace(' ',''))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--static-only', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT/'test-results/reference')
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    report = {'rom': ROM.name, 'mode': 'static' if args.static_only else 'runtime', 'checks': [], 'diagnostics': {}}
    checks = report['checks']
    def check(name, ok, detail):
        checks.append({'name':name,'status':'PASS' if ok else 'FAIL','detail':detail})
    def skip(name, detail):
        checks.append({'name':name,'status':'SKIP','detail':detail})
    def finish():
        report['summary'] = {s:sum(c['status']==s for c in checks) for s in ('PASS','FAIL','SKIP')}
        (out/'report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        lines = ['# Pocket Dungeon reference validation', '', f"Mode: {report['mode']}", '', '| Check | Status | Detail |','|---|---|---|']
        lines += [f"| {c['name']} | {c['status']} | {str(c['detail']).replace('|','/').replace(chr(10),' ')} |" for c in checks]
        lines += ['', '## Diagnostics', '```json', json.dumps(report['diagnostics'], indent=2), '```', '', 'Host FPS is emulator throughput, not game movement speed. OAM statistics are diagnostic, not proof of transparency or absence of flicker.']
        (out/'report.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
        print(json.dumps(report['summary']))
        return int(any(c['status']=='FAIL' for c in checks))
    try:
        b = ROM.read_bytes()
        digest = hashlib.sha256(b).hexdigest()
        check('ROM SHA-256', digest==EXPECTED, digest)
        check('ROM size', len(b)==32768, len(b))
        if len(b)<0x150: raise ValueError('ROM header truncated')
        check('Nintendo logo', b[0x104:0x134]==LOGO, '48-byte header logo')
        check('CGB compatibility', b[0x143] in (0x80,0xc0), hex(b[0x143]))
        check('Header checksum', (-sum(b[0x134:0x14d])-25)&255==b[0x14d], hex(b[0x14d]))
        check('Global checksum', (sum(b)-b[0x14e]-b[0x14f])&65535==int.from_bytes(b[0x14e:0x150],'big'), b[0x14e:0x150].hex())
        if args.static_only or any(c['status']=='FAIL' for c in checks):
            skip('Runtime checks','Static-only mode or invalid ROM')
            return finish()
        from pyboy import PyBoy
        report['diagnostics']['versions'] = {p:version(p) for p in ('pyboy','Pillow')}
        def start():
            p = PyBoy(str(ROM), window='null', sound_emulated=False)
            p.set_emulation_speed(0)
            return p
        def tick(p,n):
            if not p.tick(n, render=True): raise RuntimeError('Emulator stopped')
        def pos(p): return [p.memory[0xc000],p.memory[0xc001]]
        def snap(p,name):
            im=p.screen.image.copy().convert('RGB'); im.save(out/(name+'.png')); return im
        def boot(p):
            tick(p,180)
            # Reference build starts gameplay automatically; no Start modifier.
            tick(p,60)
        p=start()
        try:
            check('Headless initialization',True,'PyBoy null window')
            boot(p)
            im=snap(p,'boot')
            colors=len(im.getcolors(160*144) or [])
            check('Boot screen nonuniform', im.size==(160,144) and colors>1, f'{im.size}, {colors} colors')
            x,y=pos(p)
            check('Player coordinates initialized',16<=x<=152 and 24<=y<=144,[x,y])
            t=time.perf_counter(); tick(p,120); elapsed=time.perf_counter()-t
            report['diagnostics']['host_fps']=round(120/max(elapsed,1e-9),2)
            check('120-frame execution',True,f'{elapsed:.3f} seconds')
            raw=[p.memory[a] for a in range(0xfe00,0xfea0)]
            sprites=[{'slot':i//4,'y':raw[i]-16,'x':raw[i+1]-8,'tile':raw[i+2],'flags':raw[i+3]} for i in range(0,160,4)]
            height=16 if p.memory[0xff40]&4 else 8
            visible=[s for s in sprites if -8<s['x']<160 and -height<s['y']<144]
            occupancy=[sum(s['y']<=y<s['y']+height for s in sprites) for y in range(144)]
            report['diagnostics']['sprites']={'height':height,'visible_count':len(visible),'peak_scanline_oam_entries':max(occupancy),'scanlines_over_10':sum(n>10 for n in occupancy),'entries':sprites}
            snap(p,'after-benchmark')
            check('OAM captured',len(raw)==160,f'{len(visible)} visible entries; diagnostic only')
        finally: p.stop(save=False)
        for direction,axis,sign in [('right',0,1),('left',0,-1),('up',1,-1),('down',1,1)]:
            p=start()
            try:
                boot(p); before=pos(p); snap(p,direction+'-before')
                p.button_press(direction)
                samples=[]
                try:
                    for frame in range(1,25):
                        tick(p,1); samples.append(pos(p))
                        if frame in (1,8,16,24): snap(p,f'{direction}-{frame:02}')
                finally: p.button_release(direction)
                tick(p,1)
                deltas=[sign*(s[axis]-before[axis]) for s in samples]
                latency=next((i+1 for i,d in enumerate(deltas) if d>0),None)
                report['diagnostics'][direction]={'start':before,'samples':samples,'first_positive_frame':latency,'peak_displacement_px':max(deltas)}
                check('Move '+direction,latency is not None, f'start={before}, peak={max(deltas)} px, first movement frame={latency}; collision may block movement')
            finally: p.stop(save=False)
    except Exception as exc:
        check('Execution exception',False,str(exc)); report['diagnostics']['traceback']=traceback.format_exc()
    return finish()

if __name__=='__main__': raise SystemExit(main())
