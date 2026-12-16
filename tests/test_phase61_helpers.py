"""Unit checks independent of PyBoy (synthetic inputs, not emulator results)."""
import unittest
from pathlib import Path
from phase61_visual import hero_parts,actor_mask,compare_mask,active
ROOT=Path(__file__).resolve().parents[1]
class Memory:
    def __init__(self,tiles):self.tiles=tiles
    def __getitem__(self,k):
        bank,sl=k;assert bank==1
        return self.tiles[sl.start-0x8000:sl.stop-0x8000]

class Helpers(unittest.TestCase):
    def parts(self,dir,t,flip):
        flags=8|(32 if flip else 0)
        return {'oam':{'entries':[[i,60+dy,68+dx,t+(i^1 if flip else i),flags] for i,(dy,dx) in enumerate(((0,0),(0,8),(8,0),(8,8)))]}}
    def test_exact_actor_quadrants_and_direction(self):
        for dir,t,f in [('down',4,False),('up',56,False),('right',104,False),('left',104,True)]:
            s=self.parts(dir,t,f)
            self.assertEqual(hero_parts(s,dir)['tile'],t)
            s['oam']['entries'][2][3]+=1
            self.assertIsNone(hero_parts(s,dir))
    def test_missing_or_wrong_actor(self):
        s=self.parts('right',100,False);self.assertIsNone(hero_parts(s,'up'))
        s['oam']['entries'].pop();self.assertIsNone(hero_parts(s,'right'))
    def test_active_rejects_terminal_and_disabled_obj(self):
        s={'game_over':0,'victory':0,'player_hp':3,'lcd':0x93}
        self.assertTrue(active(s))
        for field,val in [('game_over',1),('victory',1),('player_hp',0),('lcd',0x91)]:
            self.assertFalse(active({**s,field:val}))
    def test_actual_rom_color_zero_mask_and_mirror(self):
        rom=(ROOT/'roms/PocketDungeon-Test012.4d.gbc').read_bytes()
        mem=Memory(rom[0x380d:0x3b4d]+rom[0x1900:0x1f00])
        right=hero_parts(self.parts('right',100,False),'right')
        left=hero_parts(self.parts('left',100,True),'left')
        a=actor_mask(mem,right);b=actor_mask(mem,left)
        self.assertEqual([row[::-1] for row in a],b)
        self.assertGreater(sum(map(sum,a)),0);self.assertLess(sum(map(sum,a)),256)
        class Picture:
            def __init__(self,on):self.on=on
            def getpixel(self,coord):
                x,y=coord;v=bool(self.on and a[y-60][x-68]);return (255,255,255) if v else (30,30,30)
        counts=compare_mask(Picture(True),Picture(False),right,a)
        self.assertEqual(counts['transparent'],counts['transparent_preserved'])
        self.assertEqual(counts['opaque'],counts['opaque_changed'])
if __name__=='__main__':unittest.main()
