"""Generate original approved-scroll derived templates with fixed 8px dynamic glyphs.
Requires Pillow. Exact approved PNGs are supplied. No font installation needed.
"""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'assets'))
from make_scroll_preview import scroll, icon, FONT, INK, SHADE, PARCH, HILITE, BACK, BACK2, RED, REDLIGHT, STEEL, STEELLIGHT, GOLD, GREEN, GREENLIGHT
PAL=[(INK,SHADE,PARCH,HILITE),(BACK,BACK2,INK,SHADE),(INK,PARCH,SHADE,GOLD),(INK,PARCH,RED,REDLIGHT),(INK,PARCH,STEEL,STEELLIGHT),(INK,PARCH,GREEN,GREENLIGHT),(INK,SHADE,HILITE,PARCH),(BACK,INK,SHADE,HILITE)]
# Each glyph starts in bank0, signed tile IDs 0..127. Font uses palette0, 6.
def graphics():
    tiles=[];lookup={}
    def register(tile):
        tile=bytes(tile)
        if tile not in lookup:lookup[tile]=len(tiles);tiles.append(tile)
        return lookup[tile]
    glyph={}
    chars=' '+''.join(x for x in FONT if x!=' ')+'>' 
    for ch in chars:
        rows=FONT.get(ch,'10000 01000 00100 00010 00100 01000 10000').split()
        vals=[[2]*8 for _ in range(8)]
        for j,row in enumerate(rows):
            for i,v in enumerate(row):
                if v=='1':vals[j][i+1]=0
        raw=bytes(sum(((v>>plane)&1)<<(7-i) for i,v in enumerate(row)) for row in vals for plane in (0,1))
        glyph[ch]=register(raw)
    assert max(glyph.values())<128
    maps=[]
    for page in range(4):
        im=scroll();d=ImageDraw.Draw(im)
        title=Image.open(ROOT/'assets'/('PocketDungeon-Inventory-Scroll.png' if page==0 else 'PocketDungeon-Merchant-Scroll.png'))
        im.paste(title.crop((0,0,160,40)),(0,0))
        for y,kind in zip((48,72,96), (('potion','sword','shield') if page<2 else ('sword',)*3 if page==2 else ('shield',)*3)):
            icon(im,kind,24,y)
        # subtle lines, do not cross dynamic text tiles
        for y in (65,89,113):
            d.line((40,y,143,y),fill=SHADE)
        # notice row 14 overwrites separator; omit below third row to preserve it
        d.rectangle((40,112,143,119),fill=PARCH)
        idx=[];attrs=[]
        for y in range(0,144,8):
            for x in range(0,160,8):
                colors=list(im.crop((x,y,x+8,y+8)).getdata())
                pidx=next(i for i,p in enumerate(PAL) if set(colors)<=set(p))
                vals=[PAL[pidx].index(v) for v in colors]
                raw=bytes(sum(((vals[j*8+i]>>plane)&1)<<(7-i) for i in range(8)) for j in range(8) for plane in (0,1))
                n=register(raw);assert n<256
                idx.append(n&127);attrs.append(pidx|((n//128)<<3))
        maps.append(bytes(idx+attrs))
    def val(rgb):return sum(round(v*31/255)<<(5*i) for i,v in enumerate(rgb))
    palette=b''.join(val(v).to_bytes(2,'little') for p in PAL for v in p)
    assert len(palette)==64 and len(tiles)<=256
    return b''.join(tiles),maps,palette,glyph
if __name__=='__main__':
    tiles,maps,pal,glyph=graphics()
    print(len(tiles)//16, 'unique tiles',len(maps))
    out=ROOT/'assets'/'runtime-scroll.json';out.write_text(json.dumps(dict(tiles=tiles.hex(),maps=[x.hex() for x in maps],palettes=pal.hex(),glyph=glyph),indent=2)+'\n')
