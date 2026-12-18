"""Local unit tests using actual prior CI PNGs, exact ROM data and fake
frame-pipeline simulations. No PyBoy required; this does not execute a ROM."""
from pathlib import Path
from PIL import Image
import sys,tempfile,unittest,pickle,json
import numpy as np
from phase631_capture import decode_tile,stamp,analyze_pixels,pixel_ok,clip_counts,paired_capture
from phase631_doors import graph_from_bytes,route,blocked,VECTORS
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build'))
from build_test012_4f import artwork

class Memory:
    def __init__(self):
        self.m=bytearray(65536);self.m[0xff40]=0x93
        self.m[0xfe00:0xfe04]=bytes([48,72,1,8])
        self.v=[bytearray(8192),bytearray(8192)]
        self.v[1][16:32]=bytes([0x3c,0]*8)
    def __getitem__(self,k):
        if isinstance(k,tuple):
            bank,s=k
            if isinstance(s,int):
                if not 0x8000<=s<0xa000:raise IndexError(s)
                return self.v[bank][s-0x8000]
            if not 0x8000<=s.start<=s.stop<0xa000:raise IndexError(s)
            return self.v[bank][s.start-0x8000:s.stop-0x8000]
        return self.m[k]
    def __setitem__(self,k,v):self.m[k]=v
class Fake:
    def __init__(self,mode='stable'):
        self.memory=Memory();self.screen=type('Screen',(),{})();self.mode=mode;self.counter=0
        self.draw()
    def draw(self):
        a=np.zeros((144,160,3),dtype=np.uint8);a[:]=[80,80,80]
        if self.memory[0xff40]&2:
            mask=decode_tile(self.memory[1,0x8010:0x8020]);y=self.memory[0xfe00]-16;x=self.memory[0xfe01]-8
            a[y:y+8,x:x+8][mask]=[255,255,255]
        if self.mode=='background' and not self.memory[0xff40]&2:a[0,0]=[0,0,0]
        self.screen.image=Image.fromarray(a)
    def tick(self,n=1,render=True):
        self.counter+=1
        if self.mode=='unstable' or (self.mode=='off_drift' and not self.memory[0xff40]&2):
            self.memory[0xfe00]=48+self.counter%2
        self.draw();return True
    def save_state(self,f):pickle.dump((self.memory,self.counter),f)
    def load_state(self,f):self.memory,self.counter=pickle.load(f);self.draw()

class Tests(unittest.TestCase):
    def test_full_bank_boundary(self):
        from phase631_capture import read_vram,signature
        p=Fake();p.memory.v[0][-1]=123;p.memory.v[1][-1]=231
        self.assertEqual(read_vram(p,0),bytes(p.memory.v[0]))
        self.assertEqual(read_vram(p,1),bytes(p.memory.v[1]))
        self.assertEqual(read_vram(p,1,0x9fff,0xa000),bytes([231]))
        a=signature(p);p.memory.v[1][-1]=232;self.assertNotEqual(a,signature(p))
        with self.assertRaises(IndexError):p.memory[1,0x8000:0xa000]
    def test_stable_round_trip(self):
        from phase631_capture import metrics
        with tempfile.TemporaryDirectory() as d:
            p=Fake();pair=paired_capture(p,lambda _:None,Path(d),'fake')
            c=metrics(pair,[0]);self.assertEqual(c['opaque_changed'],32);self.assertEqual(c['transparent_changed'],0)
            self.assertTrue(pixel_ok(c,strict=True));self.assertEqual(p.memory[0xff40]&2,2)
    def test_reject_moving_oam(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError,'synchronized'):paired_capture(Fake('unstable'),lambda _:None,Path(d),'bad')
    def test_reject_off_branch_oam_drift(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError,'synchronized'):paired_capture(Fake('off_drift'),lambda _:None,Path(d),'bad')
    def test_reject_background_change(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError,'outside'):paired_capture(Fake('background'),lambda _:None,Path(d),'bad')
    def test_mask_flips(self):
        raw=bytes([128,0]+[0]*14);m=decode_tile(raw)
        self.assertTrue(m[0,0]);self.assertTrue(decode_tile(raw,32)[0,7]);self.assertTrue(decode_tile(raw,64)[7,0])
    def test_clipping_counts(self):
        c=clip_counts(np.ones((32,32),bool),144,16)
        self.assertEqual(c['offscreen_opaque'],512);self.assertEqual(c['wall_or_hud_overlap'],256)
        self.assertEqual(c['visible_opaque'],512)
    def test_mask_overlap_exclusion(self):
        es=[(0,32,64,0,8),(1,32,64,1,8)];ms={0:np.eye(8,dtype=bool),1:np.fliplr(np.eye(8,dtype=bool))}
        delta=np.zeros((144,160),dtype=bool)
        for i,e in enumerate(es):stamp(delta,ms[i],e[2],e[1])
        c=analyze_pixels(es,ms,delta,[0]);self.assertEqual(c['transparent_changed'],0);self.assertEqual(c['excluded_overlap'],8)
    def test_transparent_pixel_change_is_failure(self):
        es=[(0,32,64,0,8)];mask=np.zeros((8,8),dtype=bool);mask[1:7,1:7]=True
        delta=np.zeros((144,160),dtype=bool);stamp(delta,mask,64,32);delta[32,64]=True
        c=analyze_pixels(es,{0:mask},delta,[0]);self.assertEqual(c['transparent_changed'],1)
        self.assertFalse(pixel_ok(c))
    def test_transparent_border_does_not_count_as_clipping(self):
        mask=np.zeros((16,16),dtype=bool);mask[:,0:8]=True
        self.assertEqual(clip_counts(mask,152,40)['offscreen_opaque'],0)
    def test_prior_actual_ci_images_aligned(self):
        fixture=ROOT/'fixtures/phase63-ci'
        evidence=json.loads((fixture/'original-diagnostic.json').read_text())
        for i,d in enumerate(('left','up','right')):
            a=np.asarray(Image.open(fixture/f'{d}-boss-obj-on.png').convert('RGB'));b=np.asarray(Image.open(fixture/f'{d}-boss-obj-off.png').convert('RGB'))
            delta=np.any(a!=b,axis=2);e=evidence[i]['aligned']
            art=np.array([[int(c)!=0 for c in r] for r in artwork(i+1,2)])
            x,y=e['x'],e['y'];n=art.shape[0]
            self.assertTrue(np.array_equal(delta[y:y+n,x:x+n],art),d)
            self.assertEqual(int(delta[:90].sum()),int(art.sum()),d)
            # Reject the exact previous one-pixel-alignment fault rather than
            # silently searching a best alignment within the runtime test.
            shifted=delta[y+1:y+1+n,x:x+n]
            self.assertFalse(np.array_equal(shifted,art),d)
    def test_all_original_graph_tables(self):
        b=(ROOT/'roms/PocketDungeon-Test012.4f.gbc').read_bytes()
        for i in range(20):
            count=4+i//4;g=graph_from_bytes(b[0x7400+32*i:0x7420+32*i],count)
            self.assertEqual(len(g),count)
    def test_door_aperture_accepts_prior_stall(self):
        from phase631_doors import approach_ok
        self.assertTrue(approach_ok((21,80),(20,80)))
        self.assertFalse(approach_ok((21,75),(20,80)))
        self.assertTrue(approach_ok((80,139),(80,140)))
    def test_feedback_navigation_with_delayed_input(self):
        from phase631_doors import walk_to,approach_ok,DIRECTIONS
        class Walker:
            def __init__(self):
                self.memory=bytearray(65536);self.memory[0xc000]=80;self.memory[0xc001]=80
                self.memory[0xc188:0xc18c]=bytes([24,39,88,111]);self.queue=[None,None];self.key=None
            def button_press(self,key):self.key=key
            def button_release(self,key):self.key=None
            def tick(self,n=1,render=True):
                self.queue.append(self.key);key=self.queue.pop(0)
                if key:
                    dx,dy=VECTORS[DIRECTIONS.index(key)];x,y=self.memory[0xc000:0xc002];v=(x+dx,y+dy)
                    if not blocked(v,tuple(self.memory[0xc188:0xc18c])):self.memory[0xc000:0xc002]=bytes(v)
                return True
        p=Walker();self.assertLess(walk_to(p,(20,80),0),2000)
        self.assertTrue(approach_ok(tuple(p.memory[0xc000:0xc002]),(20,80)))
    def test_routes_all_obstacles(self):
        b=(ROOT/'roms/PocketDungeon-Test012.4f.gbc').read_bytes()
        for i in range(4):
            rect=tuple(b[0x6500+8*i:0x6504+8*i])
            for goal in ((20,88),(148,88),(80,28),(80,140)):
                v=(80,80)
                for direction in route(v,goal,rect):
                    dx,dy=VECTORS[direction];v=(v[0]+dx,v[1]+dy);self.assertFalse(blocked(v,rect))
                self.assertEqual(v,goal)
if __name__=='__main__':unittest.main(verbosity=2)
