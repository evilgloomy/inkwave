# Builds the Phase 2 review sheets from headless captures in /workspace/scratch/p2 (lab renders, UI shots).
from PIL import Image, ImageDraw, ImageFont
import re, os, glob
S='/workspace/scratch/p2/'; R='/workspace/inkwave/'
OUT=R+'concepts/expansion/build/'
B='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def F(n): return ImageFont.truetype(B,n)
BG=(24,20,32); INK=(255,240,225); MUTED=(170,160,185); ACC=(255,138,20)
def grid(cells,cols,cw,ch,t,sub,lab_h=34,name=None,rowhead=None,rh_w=0):
    rows=(len(cells)+cols-1)//cols; top=120
    W=rh_w+cols*cw+(cols+1)*10+20; H=top+rows*(ch+lab_h+10)+20
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
    d.text((30,22),t,font=F(40),fill=INK); d.text((32,74),sub,font=F(18),fill=MUTED)
    for i,(path,lab) in enumerate(cells):
        r,c=divmod(i,cols); x=rh_w+20+c*(cw+10); y=top+r*(ch+lab_h+10)
        if rowhead and c==0: d.text((20,y+ch//2-12),rowhead[r],font=F(22),fill=ACC)
        bx=Image.new('RGB',(cw,ch),(36,30,48))
        if path and os.path.exists(path):
            s=Image.open(path).convert('RGB'); s.thumbnail((cw,ch)); bx.paste(s,((cw-s.width)//2,(ch-s.height)//2))
        im.paste(bx,(x,y)); d.text((x+4,y+ch+6),lab,font=F(13),fill=INK)
    im.save(OUT+name); print(name,im.size)
src=open(R+'src/game/heroines.js').read()
OUTF={m[0]:re.findall(r"'([^']+)'",m[1]) for m in re.findall(r"id: '(\w+)', name: '\w+'.*?outfits: \[([^\]]*)\]",src)}
H='chloe bluebell dumpling patch mochi honey pip momo'.split()
W=[('pointer','Pointer · L4'),('hose','Hose · L6'),('disc','Disc · L8'),('fetch','Fetch · L10'),('mallet','Mallet · L12'),('wand','Wand · L14')]
grid([(S+'sheet/%s_%s.png'%(w,h),'%s · %s'%(l.split(' ·')[0],h.title())) for w,l in W for h in H],8,220,264,
     'NEW WEAPONS IN HAND — all 8 heroines','Character lab, hero LOD, firing pose, cam q3 · rows = weapon (unlock level)',name='01_weapons_in_hand.png',rowhead=[l for _,l in W],rh_w=150)
cells=[]
for h in H:
    for o in [0]+({'chloe':[2,3]}.get(h,[1,2])):
        nm=OUTF[h][o] if o<len(OUTF.get(h,[])) else str(o)
        cells.append((S+'o/%s_%d.png'%(h,o),'%s · %s'%(h.title(),nm)+('' if o==0 else ' ★NEW')))
grid(cells,6,240,300,'EXPANSION OUTFITS IN ENGINE — 16 new looks','Base outfit + 2 new texture/colourway variants per heroine on the locked meshes (same tris, same face)',name='02_outfits_in_engine.png')
ach=re.findall(r"\{ id: '([a-z_0-9]+)', cat: '([a-z]+)', name: '([^']*)'",open(R+'src/game/achievements.js').read())
grid([(R+'assets/ui/badges/ach_%s.png'%i,'%s (%s)'%(n,c)) for i,c,n in ach],8,150,150,'ACHIEVEMENTS — 40 badges','REWARDS › BADGES · art in assets/ui/badges/ (128 px)',name='03_achievements_badges.png')
grid([(S+'a/rewards_after.png','BADGES tab after a match'),(S+'f/badges.png','BADGES tab (F2P build)')],2,640,360,'ACHIEVEMENTS — in-game screen','REWARDS › BADGES',name='03b_achievements_screen.png')
ui=[('daily_locked','DAILY · locked until 1 match / 5 min play'),('daily_claimed','DAILY · day 1 claimed (7-day + 28-day)'),('daily_day7','DAILY · day-7 pick-one sticker'),('daily_clockguard','DAILY · PC clock rewound → paused'),
    ('challenges','CHALLENGES · 3 daily + 3 weekly, reroll'),('pass_free','PAW PASS · free track, tier 9'),('pass_premium','PAW PASS · premium (test stub) claimed'),('store','STORE · 2 featured outfits + 4 daily'),
    ('store_bought','STORE · after purchases (OWNED)'),('collection','COLLECTION · equip title/frame/sticker'),('main2','MAIN · equipped title + Treats chip'),('toast','Reward toast (top centre)')]
grid([(S+'f/%s.png'%a,b) for a,b in ui],3,560,315,'LOGIN · CHALLENGES · PAW PASS · STORE — UI','REWARDS hub, offline, Treats only (earn-only) · 1280×720 headless captures',name='04_login_store_ui.png')
grid([(p,os.path.basename(p)[:-4].replace('shiba_','').replace('_',' · ')) for p in sorted(glob.glob(S+'s/*.png'))],3,480,270,
     'STAGE SKINS — Lantern Festival (S1) · Snow Day (S2)','Free for everyone · child skins of the Shiba theme',name='05_stage_skins.png')
sheets=sorted(glob.glob(OUT+'0[1-9]*.png'))
grid([(s,os.path.basename(s)) for s in sheets],3,520,380,'SHIBA SPLASH EXPANSION — PHASE 2 CONTACT SHEET','feat/shiba-expansion · review sheets in concepts/expansion/build/',name='00_contact_sheet.png')
