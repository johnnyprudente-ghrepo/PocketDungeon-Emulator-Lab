"""Native 160x144, tile-palette-budgeted design concepts, NOT ROM captures."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import json

OUT=Path(__file__).resolve().parent
# RGB555-aligned colors: the proposal uses seven of the eight available CGB BG palettes.
def c(r,g,b): return tuple(round(v*255/31) for v in (r,g,b))
INK=c(6,3,2); SHADE=c(21,13,6); PARCH=c(30,26,18); HILITE=c(31,29,22)
BACK=c(3,4,5); BACK2=c(5,6,7); RED=c(23,6,5); REDLIGHT=c(31,12,11)
STEEL=c(13,17,19); STEELLIGHT=c(25,28,28); GOLD=c(31,22,5)
GREEN=c(12,17,7); GREENLIGHT=c(23,24,12)
PAL=[(INK,SHADE,PARCH,HILITE),(BACK,BACK2,INK,SHADE),(INK,PARCH,SHADE,GOLD),
     (INK,PARCH,RED,REDLIGHT),(INK,PARCH,STEEL,STEELLIGHT),(INK,PARCH,GREEN,GREENLIGHT),(BACK,INK,SHADE,HILITE)]
FONT={
'A':'01110 10001 10001 11111 10001 10001 10001','B':'11110 10001 10001 11110 10001 10001 11110','C':'01111 10000 10000 10000 10000 10000 01111','D':'11110 10001 10001 10001 10001 10001 11110','E':'11111 10000 10000 11110 10000 10000 11111','F':'11111 10000 10000 11110 10000 10000 10000','G':'01111 10000 10000 10111 10001 10001 01111','H':'10001 10001 10001 11111 10001 10001 10001','I':'111 010 010 010 010 010 111','J':'00111 00010 00010 00010 10010 10010 01100','K':'10001 10010 10100 11000 10100 10010 10001','L':'10000 10000 10000 10000 10000 10000 11111','M':'10001 11011 10101 10101 10001 10001 10001','N':'10001 11001 10101 10011 10001 10001 10001','O':'01110 10001 10001 10001 10001 10001 01110','P':'11110 10001 10001 11110 10000 10000 10000','Q':'01110 10001 10001 10001 10101 10010 01101','R':'11110 10001 10001 11110 10100 10010 10001','S':'01111 10000 10000 01110 00001 00001 11110','T':'11111 00100 00100 00100 00100 00100 00100','U':'10001 10001 10001 10001 10001 10001 01110','V':'10001 10001 10001 10001 10001 01010 00100','W':'10001 10001 10001 10101 10101 11011 10001','X':'10001 10001 01010 00100 01010 10001 10001','Y':'10001 10001 01010 00100 00100 00100 00100','Z':'11111 00001 00010 00100 01000 10000 11111',
'a':'00000 00000 01110 00001 01111 10001 01111','b':'10000 10000 11110 10001 10001 10001 11110','c':'00000 00000 01110 10000 10000 10000 01110','d':'00001 00001 01111 10001 10001 10001 01111','e':'00000 00000 01110 10001 11111 10000 01110','f':'0011 0100 1110 0100 0100 0100 0100','g':'00000 00000 01111 10001 01111 00001 01110','h':'10000 10000 11110 10001 10001 10001 10001','i':'010 000 110 010 010 010 111','j':'001 000 011 001 001 101 010','k':'10000 10000 10010 10100 11000 10100 10010','l':'110 010 010 010 010 010 111','m':'00000 00000 11010 10101 10101 10101 10101','n':'00000 00000 11110 10001 10001 10001 10001','o':'00000 00000 01110 10001 10001 10001 01110','p':'00000 00000 11110 10001 11110 10000 10000','q':'00000 00000 01111 10001 01111 00001 00001','r':'0000 0000 1011 1100 1000 1000 1000','s':'00000 00000 01111 10000 01110 00001 11110','t':'0100 0100 1111 0100 0100 0100 0011','u':'00000 00000 10001 10001 10001 10001 01111','v':'00000 00000 10001 10001 10001 01010 00100','w':'00000 00000 10001 10001 10101 10101 01010','x':'00000 00000 10001 01010 00100 01010 10001','y':'00000 00000 10001 10001 01111 00001 01110','z':'00000 00000 11111 00010 00100 01000 11111',
'0':'01110 10001 10011 10101 11001 10001 01110','1':'010 110 010 010 010 010 111','2':'01110 10001 00001 00110 01000 10000 11111','3':'11110 00001 00001 01110 00001 00001 11110','4':'00010 00110 01010 10010 11111 00010 00010','5':'11111 10000 10000 11110 00001 00001 11110','6':'01110 10000 10000 11110 10001 10001 01110','7':'11111 00001 00010 00100 01000 01000 01000','8':'01110 10001 10001 01110 10001 10001 01110','9':'01110 10001 10001 01111 00001 00001 01110',
':':'0 1 1 0 1 1 0','-':'000 000 000 111 000 000 000','/':'00001 00001 00010 00100 01000 10000 10000','+':'00000 00100 00100 11111 00100 00100 00000',' ':'000 000 000 000 000 000 000','.' :'0 0 0 0 0 0 1'}
def measure(s): return sum(len(FONT[x].split()[0])+1 for x in s)-1
def text(im,x,y,s,fill=INK,center=False):
    if center:x-=measure(s)//2
    d=ImageDraw.Draw(im)
    for ch in s:
        rows=FONT[ch].split()
        for j,row in enumerate(rows):
            for i,val in enumerate(row):
                if val=='1': d.point((x+i,y+j),fill=fill)
        x+=len(rows[0])+1

def title(im,s):
    # Rasterized calligraphic lettering, thresholded for authentic hard-edged tiles.
    font=ImageFont.truetype('/usr/share/fonts/truetype/artifacts/caveat/Caveat_700Bold.ttf', 23*4)
    bbox=font.getbbox(s); m=Image.new('L',(bbox[2]-bbox[0]+8,bbox[3]-bbox[1]+8))
    ImageDraw.Draw(m).text((4-bbox[0],4-bbox[1]),s,font=font,fill=255)
    m=m.resize((m.width//4,m.height//4),Image.Resampling.LANCZOS).point(lambda x:255 if x>=105 else 0)
    im.paste(INK,((160-m.width)//2,12),m)
    d=ImageDraw.Draw(im)
    # Hand-inked small flourishes beneath heading.
    d.line([(37,37),(42,36),(62,36),(72,37)],fill=SHADE)
    d.line([(87,37),(97,36),(117,36),(122,37)],fill=SHADE)
    d.polygon([(78,36),(80,34),(82,36),(80,38)],fill=INK)

def scroll():
    im=Image.new('RGB',(160,144),BACK); d=ImageDraw.Draw(im)
    # Frame is aligned on 8px tiles, with only two outside colors.
    for x in range(0,160,8):
        for y in (0,136):
            if (x//8)%2==0:d.rectangle((x,y,x+7,y+7),fill=BACK2)
    # Scroll body edges: parchment surface, folds, and thin ink outline.
    d.rectangle((8,8,151,135),fill=PARCH)
    d.rectangle((8,8,9,135),fill=INK);d.rectangle((10,8,11,135),fill=SHADE)
    d.rectangle((12,8,13,135),fill=HILITE)
    d.rectangle((146,8,147,135),fill=HILITE);d.rectangle((148,8,149,135),fill=SHADE)
    d.rectangle((150,8,151,135),fill=INK)
    # Rolled ends occupy entire tile rows at top and bottom.
    for y in (0,136):
        d.rectangle((0,y,159,y+7),fill=BACK)
        d.rounded_rectangle((4,y,155,y+7),radius=3,fill=SHADE,outline=INK)
        d.line((10,y+2,149,y+2),fill=INK)
        d.line((10,y+3,149,y+3),fill=HILITE)
        d.line((11,y+5,148,y+5),fill=INK)
        for x in (6,147):
            d.rectangle((x,y+2,x+6,y+5),fill=INK)
            d.line((x+1,y+3,x+5,y+3),fill=SHADE)
    # Page lip and gentle paper patina, scattered in the margins only.
    d.line((14,8,145,8),fill=SHADE);d.line((14,9,145,9),fill=HILITE)
    d.line((14,134,145,134),fill=HILITE);d.line((14,135,145,135),fill=SHADE)
    for (x,y) in [(15,29),(16,30),(143,18),(142,19),(14,72),(144,81),(143,82),(16,115),(142,127)]:
        d.point((x,y),fill=SHADE)
    return im

def coin(im,x,y):
    d=ImageDraw.Draw(im)
    d.ellipse((x,y,x+6,y+6),fill=GOLD,outline=INK)
    d.line((x+3,y+1,x+3,y+5),fill=SHADE)

def icon(im,kind,x,y):
    # icon tiles exactly aligned to tile and palette boundaries, 16x16.
    d=ImageDraw.Draw(im)
    if kind=='potion':
        d.rectangle((x+6,y+1,x+9,y+3),fill=INK)
        d.rectangle((x+7,y+2,x+8,y+3),fill=REDLIGHT)
        d.polygon([(x+6,y+4),(x+9,y+4),(x+9,y+6),(x+12,y+9),(x+12,y+12),(x+10,y+14),(x+5,y+14),(x+3,y+12),(x+3,y+9),(x+6,y+6)],fill=INK)
        d.rectangle((x+5,y+9,x+10,y+12),fill=RED)
        d.line((x+6,y+8,x+6,y+11),fill=REDLIGHT)
        d.point((x+8,y+13),fill=REDLIGHT)
    elif kind=='sword':
        d.polygon([(x+13,y+1),(x+14,y+1),(x+14,y+5),(x+7,y+12),(x+5,y+10),(x+11,y+3)],fill=INK)
        d.line((x+12,y+3,x+6,y+9),fill=STEELLIGHT,width=2)
        d.line((x+10,y+6,x+7,y+9),fill=STEEL)
        d.line((x+3,y+8,x+8,y+13),fill=INK,width=2)
        d.line((x+6,y+11,x+2,y+14),fill=INK,width=3)
        d.point((x+3,y+13),fill=STEEL)
    else:
        d.polygon([(x+3,y+2),(x+12,y+2),(x+13,y+4),(x+12,y+10),(x+8,y+14),(x+4,y+11),(x+2,y+5)],fill=INK)
        d.polygon([(x+4,y+3),(x+11,y+3),(x+11,y+9),(x+8,y+12),(x+5,y+10)],fill=GREEN)
        d.line((x+8,y+4,x+8,y+10),fill=GREENLIGHT)
        d.line((x+5,y+6,x+11,y+6),fill=GREENLIGHT)

def row(im,y,kind,label,detail,selected=False):
    d=ImageDraw.Draw(im)
    # Highlight is restricted to text tiles; icon uses dedicated palette.
    if selected:
        d.rectangle((40,y,143,y+17),fill=HILITE)
        d.line((40,y,143,y),fill=SHADE);d.line((40,y+17,143,y+17),fill=SHADE)
        d.polygon([(41,y+5),(41,y+10),(44,y+8)],fill=INK)
    icon(im,kind,24,y)
    text(im,47,y+1,label)
    text(im,47,y+9,detail,fill=INK)
    if not selected:d.line((40,y+17,139,y+17),fill=SHADE)

def buttonline(im,s):
    d=ImageDraw.Draw(im)
    d.line((20,117,139,117),fill=SHADE)
    text(im,80,124,s,center=True)

def build(which):
    im=scroll(); title(im,'Inventory' if which=='inventory' else 'Merchant')
    coin(im,48,40);text(im,59,40,'128 gold')
    if which=='inventory':
        row(im,48,'potion','Potion x3','Heal 2 hearts',True)
        row(im,72,'sword','Steel sword','Equipped')
        row(im,96,'shield','Chainmail','Equipped')
        buttonline(im,'A Use   B Back')
    else:
        row(im,48,'potion','Health potion','5 gold - x3 owned',True)
        row(im,72,'sword','Weapons','View stock')
        row(im,96,'shield','Armor','View stock')
        buttonline(im,'A Select   B Back')
    return im

def validate(im):
    # Every native tile must be representable using one allowed 4-entry BG palette.
    counts={i:0 for i in range(len(PAL))}
    bad=[]
    for y in range(0,144,8):
        for x in range(0,160,8):
            colors=set(im.crop((x,y,x+8,y+8)).getdata())
            eligible=[i for i,p in enumerate(PAL) if colors<=set(p)]
            if not eligible:bad.append((x,y,len(colors),colors))
            else: counts[eligible[0]]+=1
    if bad: print('tile violations:',bad[:8]); raise ValueError(len(bad))
    return counts
if __name__=='__main__':
    images={}
    report={}
    for which in ('inventory','merchant'):
        im=build(which); report[which]={'size':list(im.size),'palette_tile_counts':validate(im)}
        im.save(OUT/f'PocketDungeon-{which.title()}-Scroll.png');images[which]=im
    # 4x integer enlargement beside each other: no anti-aliasing of game pixels.
    preview=Image.new('RGB',(1304,606),(23,25,30)); d=ImageDraw.Draw(preview)
    for i,(which,im) in enumerate(images.items()):
        x=8+i*648
        preview.paste(im.resize((640,576),Image.Resampling.NEAREST),(x,26))
        d.text((x+2,7),which.upper()+' - 160x144 native concept',fill='white')
    preview.save(OUT/'PocketDungeon-Scroll-Menu-Preview.png')
    (OUT/'palette-preview-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
