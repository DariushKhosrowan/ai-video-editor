from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import sys
SRC='../english-convey-video1/img/'
B=ImageFont.truetype('/tmp/f/M900.ttf',118); S=ImageFont.truetype('/tmp/f/M600.ttf',34)
GOLD=(245,183,0); RED=(239,68,68); WHITE=(248,250,252); BG=(9,13,22)
def make(out, src, lines, tag, flip=False):
    im=Image.open(SRC+src).convert('RGB').resize((1280,720))
    if flip: im=im.transpose(Image.FLIP_LEFT_RIGHT)
    im=ImageEnhance.Contrast(im).enhance(1.15)
    # left-to-right dark gradient for text side
    g=Image.new('L',(1280,720)); d=ImageDraw.Draw(g)
    for x in range(1280): d.line([(x,0),(x,720)],fill=int(max(0,235-x*0.33)))
    im=Image.composite(Image.new('RGB',(1280,720),BG),im,g)
    d=ImageDraw.Draw(im); y=150
    for words in lines:
        x=60
        for w,c in words:
            for dx,dy in [(5,5)]: d.text((x+dx,y+dy),w,font=B,fill=(0,0,0))
            d.text((x,y),w,font=B,fill=c,stroke_width=3,stroke_fill=(0,0,0)); x+=d.textlength(w+' ',font=B)
        y+=132
    tw=d.textlength(tag,font=S)+40
    d.rounded_rectangle([60,y+18,60+tw,y+78],12,fill=RED); d.text((80,y+28),tag,font=S,fill=WHITE)
    d.text((60,660),'ENGLISH CONVEY',font=S,fill=GOLD)
    im.save(out,quality=92)
make('thumbnails/draft-A-before-you-say-yes.jpg','ill-unwanted-yes.jpg',[[('BEFORE',WHITE)],[('YOU',WHITE),('SAY',WHITE)],[('"YES"',GOLD)]],'ADDICTION + MARRIAGE')
make('thumbnails/draft-B-love-isnt-enough.jpg','ill-cafe-freeze.jpg',[[('LOVE',WHITE)],[("ISN'T",WHITE)],[('ENOUGH',RED)]],'THE RISK NO ONE NAMES')
make('thumbnails/draft-C-ill-quit-i-promise.jpg','ill-ava-im-good.jpg',[[('"I\'LL QUIT.',WHITE)],[('I',WHITE),('PROMISE."',GOLD)]],'BEFORE THE WEDDING')
