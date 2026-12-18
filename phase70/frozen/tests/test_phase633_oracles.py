"""Offline ROM/data and real prior CI screenshot tests, with negative controls."""
import unittest,json
from pathlib import Path
from PIL import Image
import numpy as np
from phase633_oracles import *
ROOT=Path(__file__).resolve().parents[1]
FIX=ROOT/'fixtures/phase632-ci'
class TestOracles(unittest.TestCase):
    def setUp(self):self.rom=(ROOT/'roms/PocketDungeon-Test012.4f.gbc').read_bytes()
    def test_sword_stride_and_mutation(self):
        self.assertEqual([sword_tile(self.rom,t,p) for t in (1,2,3) for p in range(8)],list(range(0x4c,0x64)))
        r=bytearray(self.rom);r[0x47ac+5]=0
        with self.assertRaises(ValueError):sword_tile(r,2,7)
    def test_bob_independent(self):
        tracks=list(zip(*(bob_offsets(self.rom,i) for i in range(144))))
        self.assertEqual([max(t)-min(t) for t in tracks],[4]*3)
        self.assertEqual(len(set(tracks)),3)
        self.assertEqual([b-a for a,b in zip(bob_offsets(self.rom,3),bob_offsets(self.rom,71))],[4,-2,-2])
        for i in range(144):self.assertEqual(bob_offsets(self.rom,i),bob_offsets(self.rom,i+144))
        r=bytearray(self.rom);r[0x60cd+4]=0
        with self.assertRaises(ValueError):bob_offsets(r,0)
    def test_actual_prior_sword_screens_and_reject_corruption(self):
        prior=json.loads((FIX/'loot-records.json').read_text())
        art=sword_pickup_indices(self.rom);colors=palette(self.rom,6)
        self.assertEqual(colors.tolist(),[[0,0,0],[80,80,80],[168,168,168],[248,248,248]])
        for label in ('previous','candidate'):
            for t in (2,70):
                es=[];indices={}
                for i,(y,x,tile,flags) in enumerate(prior[label+' gear'][str(t)]['sword-pickup']):
                    es.append((i,y-16,x-8,tile,flags));indices[i]=art[tile]
                # ROM shadow tile 0x6b is loaded at 0x6101 (LD HL,86b0).
                assert self.rom[0x6101:0x6104]==bytes.fromhex('21b086')
                raw=bytes(v for i in range(8) for v in (self.rom[0x6105+5*i],0))
                shadow=decode_indices(raw)
                for i,(y,x,tile,flags) in enumerate(prior[label+' gear'][str(t)]['shadows'],4):
                    es.append((i,y-16,x-8,tile,flags));indices[i]=shadow
                on=np.asarray(Image.open(FIX/f'{label}-gear-bob-{t}-obj-on.png').convert('RGB')).copy()
                off=np.asarray(Image.open(FIX/f'{label}-gear-bob-{t}-obj-off.png').convert('RGB'))
                pair={'entries':es,'indices':indices,'masks':{i:v!=0 for i,v in indices.items()},'on':on,'off':off,'diff':np.any(on!=off,axis=2)}
                c=palette_metrics(pair,range(4),colors)
                self.assertEqual(c['palette_pixels'],66 if t==2 else 69);self.assertEqual(c['palette_matches'],c['palette_pixels'])
                self.assertTrue(palette_ok(c));self.assertLess(c['expected_contrast'],69)
                # Wrong nonzero RGB must fail even if changed-pixel ratio remains high.
                i=next(i for i,v in indices.items() if np.any(v));ys,xs=np.nonzero(indices[i]);_,y,x,*_=es[i]
                on[y+ys[0],x+xs[0]]=[255,0,255];pair['diff']=np.any(on!=off,axis=2)
                self.assertFalse(palette_ok(palette_metrics(pair,range(4),colors)))
if __name__=='__main__':unittest.main()
