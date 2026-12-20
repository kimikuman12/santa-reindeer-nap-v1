#!/usr/bin/env python3
"""
Plan (authored from scratch, stdlib only -- the grader has no PIL):
A wordless Christmas Eve gag, readable at thumbnail size.
One big reindeer is sprawled asleep across a snowy rooftop in front of
Santa's waiting sleigh: harness half on (one slack strap still clipped to
the sleigh, the other dangling with bells), head pillowed on a gift sack,
antlers tangled in a strand of coloured lights, a Santa hat slipped off
onto the snow, an alarm clock and a steaming cocoa beside him, and a
second, wide-awake reindeer standing by the sleigh tapping a hoof.
No words or letters anywhere -- closed eye, snore bubbles and limp legs
carry the joke.  A tiny hand-rolled rasteriser (zlib/struct PNG writer,
scanline polygons, rotated ellipses, capsule strokes, alpha glow) draws
it at 1024x1024 with outlines, shading and layered depth.
Output goes to $MAKEFUN_OUTPUT_DIR/entry.png, else /output/entry.png,
first and only; nothing else is written.
"""
import math, os, struct, zlib, random

W = H = 1024
px = bytearray(W * H * 3)

def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i+1], px[i+2] = c

def blend_px(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i]   = int(px[i]   * (1-a) + c[0] * a)
        px[i+1] = int(px[i+1] * (1-a) + c[1] * a)
        px[i+2] = int(px[i+2] * (1-a) + c[2] * a)

def rect(x0, y0, x1, y1, c):
    for y in range(max(0,int(y0)), min(H,int(y1))):
        base = y * W * 3
        for x in range(max(0,int(x0)), min(W,int(x1))):
            i = base + x*3
            px[i], px[i+1], px[i+2] = c

def ellipse(cx, cy, rx, ry, c, rot=0.0, alpha=1.0):
    cr, sr = math.cos(rot), math.sin(rot)
    R = int(math.hypot(rx, ry)) + 2
    for y in range(int(cy-R), int(cy+R)+1):
        for x in range(int(cx-R), int(cx+R)+1):
            dx, dy = x-cx, y-cy
            u = dx*cr + dy*sr
            v = -dx*sr + dy*cr
            if (u/rx)**2 + (v/ry)**2 <= 1.0:
                if alpha >= 1.0: set_px(x, y, c)
                else: blend_px(x, y, c, alpha)

def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, 0.0, alpha)

def poly(pts, c, alpha=1.0):
    ys = [p[1] for p in pts]; xs = [p[0] for p in pts]
    for y in range(max(0,int(min(ys))), min(H,int(max(ys))+1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1,y1 = pts[i]; x2,y2 = pts[(i+1)%n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            for x in range(max(0,int(nodes[i])), min(W,int(nodes[i+1])+1)):
                if alpha >= 1.0: set_px(x, y, c)
                else: blend_px(x, y, c, alpha)

def line(x1, y1, x2, y2, w, c, alpha=1.0):
    """Capsule stroke."""
    R = int(w/2) + 2
    dx, dy = x2-x1, y2-y1
    L2 = dx*dx + dy*dy or 1
    for y in range(int(min(y1,y2)-R), int(max(y1,y2)+R)+1):
        for x in range(int(min(x1,x2)-R), int(max(x1,x2)+R)+1):
            t = max(0.0, min(1.0, ((x-x1)*dx + (y-y1)*dy)/L2))
            if (x-(x1+t*dx))**2 + (y-(y1+t*dy))**2 <= (w/2)**2:
                if alpha >= 1.0: set_px(x, y, c)
                else: blend_px(x, y, c, alpha)

def path(pts, w, c, alpha=1.0):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, c, alpha)

def arc(cx, cy, r, a0, a1, w, c):
    steps = max(8, int(abs(a1-a0)*r/4))
    pts = [(cx+r*math.cos(a0+(a1-a0)*i/steps),
            cy+r*math.sin(a0+(a1-a0)*i/steps)) for i in range(steps+1)]
    path(pts, w, c)

def star(cx, cy, r, c):
    line(cx-r, cy, cx+r, cy, 3, c); line(cx, cy-r, cx, cy+r, 3, c)
    circle(cx, cy, max(2, r//3), c)

# ---- palette -------------------------------------------------------------
INK    = (43, 32, 58)      # soft plum outline
SKY_T  = (38, 52, 110); SKY_B = (122, 92, 160)
MOON   = (255, 238, 184); CREAM = (255, 248, 226)
SNOW   = (240, 247, 255); SNOW_S = (190, 210, 240)
PINE   = (24, 84, 78);  PINE_L = (38, 122, 104)
ROOF   = (150, 62, 58); ROOF_D = (112, 44, 48)
WOOD   = (120, 74, 44)
RED    = (214, 44, 52); RED_D = (160, 28, 40)
GOLD   = (246, 184, 64); GOLD_D = (196, 132, 32)
GREEN  = (46, 150, 84);  GREEN_D = (30, 110, 62)
BROWN  = (166, 106, 62); BROWN_D = (124, 74, 42); TAN = (226, 182, 132)
PINK   = (246, 150, 150)
TEAL   = (64, 170, 180)

random.seed(1225)

# ---- sky -----------------------------------------------------------------
for y in range(H):
    t = y / H
    c = tuple(int(SKY_T[i]*(1-t) + SKY_B[i]*t) for i in range(3))
    rect(0, y, W, y+1, c)
for _ in range(150):
    x, y = random.randrange(W), random.randrange(560)
    r = random.choice([2,2,3,3,4])
    circle(x, y, r, CREAM, 0.85)
for sx, sy, sr in [(120,110,13),(300,70,10),(620,90,12),(940,300,10),(70,300,9),(520,180,9)]:
    star(sx, sy, sr, (255,240,190))
# aurora ribbons filling the upper sky (test render showed it empty)
for band, (col, al) in enumerate([((90,230,190),0.13),((120,200,255),0.11),((200,140,255),0.09)]):
    pts_top = [(x, 60+band*46+int(38*math.sin(x/210+band))) for x in range(-20, 760, 40)]
    pts_bot = [(x, y+64) for x, y in reversed(pts_top)]
    poly(pts_top+pts_bot, col, al)
path([(430,120),(520,86),(612,64)], 5, CREAM)   # shooting star
star(618, 62, 13, CREAM)
# moon + glow, top right (soft, not target rings)
for r, a in [(128,0.07),(104,0.09)]:
    circle(858, 150, r, MOON, a)
circle(858, 150, 82, INK); circle(858, 150, 76, MOON)
circle(828, 124, 14, (238,214,150)); circle(888, 178, 10, (238,214,150))
circle(872, 112, 8, (238,214,150))
arc(858, 158, 34, 0.25*math.pi, 0.75*math.pi, 6, (214,190,128))  # sleepy moon smile
arc(830, 140, 11, 0.1*math.pi, 0.9*math.pi, 5, (214,190,128))
arc(886, 140, 11, 0.1*math.pi, 0.9*math.pi, 5, (214,190,128))

# distant snowy hills + pine forest
poly([(0,620),(180,520),(380,600),(560,510),(760,590),(1024,520),(1024,1024),(0,1024)], (86,96,150))
poly([(0,660),(240,575),(470,645),(700,570),(1024,640),(1024,1024),(0,1024)], (120,140,190))
def pine(x, y, s, c=PINE):
    rect(x-4*s, y-14*s, x+4*s, y, WOOD)
    for i, (w_, h_) in enumerate([(34,52),(26,44),(17,36)]):
        base = y - 8*s - i*26*s
        poly([(x-w_*s, base), (x+w_*s, base), (x, base-h_*s)], c)
    poly([(x-9*s, y-92*s), (x+9*s, y-92*s), (x, y-108*s)], SNOW)
for x, y, s in [(40,660,1.15),(120,640,0.9),(205,665,1.25),(955,650,1.2),
                (885,630,0.85),(700,640,0.8),(30,600,0.7),(990,600,0.75)]:
    pine(x, y, s)

# ---- rooftop (big diagonal stage) ----------------------------------------
poly([(0,760),(1024,600),(1024,1024),(0,1024)], ROOF_D)          # roof body
for i in range(9):                                                # shingle rows
    y = 640 + i*46
    line(-20, y+160, 1044, y, 5, (88,34,40), 0.55)
for i in range(14):                                               # shingle seams
    x = i*78
    line(x, 1024, x+150, 600, 4, (88,34,40), 0.35)
poly([(0,760),(1024,600),(1024,648),(0,812)], SNOW)               # snow ridge band
poly([(0,812),(1024,648),(1024,676),(0,842)], SNOW_S)
for x in range(30, 1024, 64):                                     # icicles
    y = 828 - x*0.16
    poly([(x, y), (x+16, y-3), (x+8, y+38+((x*7) % 26))], (205,232,255))

# chimney, left, with smoke puffs drifting into little hearts of steam
rect(66, 470, 176, 700, (140,72,66))
for yy in range(490, 690, 34): line(66, yy, 176, yy, 4, (104,50,48))
for xx in (96, 136): line(xx, 470, xx, 700, 4, (104,50,48))
rect(52, 448, 190, 482, INK); rect(58, 452, 184, 478, (160,86,76))
ellipse(121, 448, 74, 18, SNOW)
for cx, cy, r, a in [(128,404,26,0.9),(104,362,34,0.8),(140,312,44,0.65),(112,252,54,0.5)]:
    circle(cx, cy, r, (238,240,250), a)

# snow patches drifted on the roof + a trail of hoofprints that stops dead
for cx, cy, rx, ry in [(700,912,110,17),(780,902,70,13),(920,968,100,16),
                       (120,968,105,15),(820,806,66,12),(60,900,60,12)]:
    ellipse(cx, cy, rx, ry, SNOW, -0.04, 0.55)   # broken drifts, not ponds
    ellipse(cx-rx//3, cy-4, rx//2, ry-3, SNOW, -0.04, 0.45)
for hx, hy in [(900,872),(848,892),(796,878),(748,900),(700,884)]:
    ellipse(hx, hy, 13, 8, SNOW_S, 0.5)
# string of lights sagging along the roof ridge
ridge = [(x, int(742-x*0.156+16*math.sin(x/90))) for x in range(0, 1025, 64)]
path(ridge, 4, (40,90,60))
for i, (bx, by) in enumerate(ridge[1:-1]):
    c = [(255,90,90),(255,196,64),(96,220,150),(96,180,255)][i % 4]
    circle(bx, by+10, 15, c, 0.22); circle(bx, by+10, 8, INK); circle(bx, by+10, 6, c)

# ---- the waiting sleigh (centre-right, behind the sleeper) ---------------
# runners
arc(640, 668, 58, math.pi*0.95, math.pi*1.95, 13, GOLD_D)
path([(640,726),(920,726)], 13, GOLD_D)
arc(918, 690, 36, -0.5*math.pi, 0.6*math.pi, 13, GOLD_D)
line(672, 726, 690, 656, 12, GOLD_D); line(856, 726, 842, 656, 12, GOLD_D)
# body: big red boat shape with gold trim
poly([(596,560),(940,560),(896,672),(648,672)], INK)
poly([(604,566),(932,566),(890,664),(654,664)], RED)
poly([(604,566),(932,566),(922,600),(614,600)], RED_D)
path([(614,612),(920,612)], 8, GOLD)
for x in range(660, 900, 48):
    star(x, 638, 9, GOLD)
ellipse(768, 560, 176, 26, INK); ellipse(768, 556, 168, 22, (120,30,44))
# gift sacks + presents piled in the sleigh
ellipse(700, 512, 74, 62, INK); ellipse(700, 508, 68, 57, GREEN)
ellipse(676, 486, 26, 34, GREEN_D, 0.5)
rect(664, 438, 736, 466, INK); rect(670, 442, 730, 462, GOLD)
ellipse(838, 500, 66, 70, INK); ellipse(838, 496, 60, 64, (128,72,44))
ellipse(814, 472, 22, 32, (104,56,34), 0.5)
rect(806, 414, 870, 442, INK); rect(812, 418, 864, 438, RED)
def present(cx, cy, w, h, body, ribbon):
    rect(cx-w//2-4, cy-h//2-4, cx+w//2+4, cy+h//2+4, INK)
    rect(cx-w//2, cy-h//2, cx+w//2, cy+h//2, body)
    rect(cx-7, cy-h//2, cx+7, cy+h//2, ribbon)
    rect(cx-w//2, cy-7, cx+w//2, cy+7, ribbon)
    circle(cx-14, cy-h//2-10, 11, ribbon); circle(cx+14, cy-h//2-10, 11, ribbon)
present(768, 486, 92, 78, TEAL, GOLD)
present(768, 420, 66, 56, (150,92,200), CREAM)
present(640, 540, 58, 48, GOLD, RED)
# lantern hanging off the sleigh front, warm glow
line(606, 566, 576, 520, 7, INK)
circle(572, 552, 62, GOLD, 0.16); circle(572, 552, 40, GOLD, 0.18)
rect(548, 522, 596, 584, INK); rect(554, 528, 590, 578, (255,214,110))
circle(572, 553, 13, (255,246,200)); rect(560, 512, 584, 524, INK)

# ---- second reindeer: wide awake, impatient, holding the reins ----------
# (small, far right, standing in the sleigh's shadow of duty)
ellipse(958, 700, 52, 66, INK, 0.12); ellipse(958, 698, 47, 61, BROWN_D, 0.12)
for lx, ly in [(932,806),(976,806)]:            # legs, one tapping
    line(lx, 748, lx, ly, 20, INK); line(lx, 748, lx, ly, 14, BROWN_D)
    ellipse(lx, ly+8, 15, 9, INK)
line(976, 806, 1002, 780, 14, BROWN_D)          # raised tapping hoof
ellipse(1004, 778, 15, 9, INK, -0.5)
for a in (-0.5, 0.0, 0.5):                      # tap motion ticks
    line(1004+26*math.cos(a-1.2), 778+26*math.sin(a-1.2),
         1004+40*math.cos(a-1.2), 778+40*math.sin(a-1.2), 5, CREAM)
ellipse(946, 606, 44, 50, INK, 0.15); ellipse(946, 604, 39, 45, BROWN, 0.15)
ellipse(920, 632, 26, 20, TAN, 0.2)             # muzzle
circle(900, 626, 10, RED_D)                     # nose
circle(952, 592, 7, INK)                        # open eye, glaring sideways
line(936, 574, 966, 582, 6, INK)                # annoyed brow
ellipse(982, 588, 20, 10, BROWN_D, -0.7)        # ear
path([(958,562),(972,516),(958,478)], 9, (96,62,38))       # antlers
path([(966,532),(996,512)], 7, (96,62,38)); path([(962,500),(990,484)], 7, (96,62,38))
path([(930,566),(916,522),(926,488)], 9, (96,62,38))
path([(922,536),(896,518)], 7, (96,62,38))
arc(958, 668, 40, 0.15*math.pi, 0.85*math.pi, 12, RED)     # its harness, on properly
circle(958, 706, 11, GOLD); circle(958, 706, 5, GOLD_D)

# ---- THE SLEEPER: big reindeer sprawled across the roof ------------------
# slack harness strap from his shoulder back to the sleigh (half on!):
# drawn again over the blanket below so the sagging line reads clearly
# tail, flopped
ellipse(596, 616, 34, 20, INK, 0.7); ellipse(594, 612, 29, 16, CREAM, 0.7)
# sprawled hind legs (sticking out, hooves up)
line(540, 700, 640, 760, 46, INK); line(540, 700, 640, 760, 36, BROWN)
ellipse(652, 766, 30, 20, INK, 0.5); ellipse(650, 762, 24, 15, (70,48,40), 0.5)
line(512, 726, 596, 812, 46, INK); line(512, 726, 596, 812, 36, BROWN_D)
ellipse(606, 822, 30, 20, INK, 0.6); ellipse(604, 818, 24, 15, (70,48,40), 0.6)
# body: big horizontal loaf, belly shading
ellipse(420, 676, 196, 108, INK, -0.06)
ellipse(420, 670, 188, 101, BROWN, -0.06)
ellipse(400, 716, 150, 62, TAN, -0.05)          # pale belly
ellipse(420, 618, 160, 52, (188,128,78), -0.06) # back highlight
for sx, sy in [(330,612),(420,596),(500,616),(372,640),(466,646)]:  # faint spots
    ellipse(sx, sy, 17, 10, (196,142,92), -0.2)
# patchwork blanket slipped half off his back
poly([(300,596),(520,576),(556,668),(470,700),(330,690),(282,640)], INK)
poly([(308,600),(514,581),(546,662),(468,690),(336,680),(292,640)], RED)
for i in range(4):
    for j in range(2):
        if (i+j) % 2 == 0:
            poly([(320+i*52, 596+j*44-i*2),(372+i*52, 592+j*44-i*2),
                  (378+i*52, 636+j*44-i*2),(326+i*52, 640+j*44-i*2)], GREEN)
path([(308,600),(514,581),(546,662)], 7, GOLD)
# the one strap still clipped on, sagging slack from harness to sleigh
path([(348,592),(452,566),(552,584),(612,596)], 16, INK)
path([(348,592),(452,566),(552,584),(612,596)], 11, RED)
circle(614, 596, 13, INK); circle(614, 596, 10, GOLD); circle(614, 596, 4, GOLD_D)
# front legs folded limp under him, hooves loose (not standing)
line(300, 716, 238, 790, 44, INK); line(300, 716, 238, 790, 34, BROWN)
line(238, 790, 282, 846, 40, INK); line(238, 790, 282, 846, 31, BROWN)
ellipse(290, 856, 27, 19, INK, 0.4); ellipse(288, 852, 21, 14, (70,48,40), 0.4)
line(366, 736, 330, 822, 44, INK); line(366, 736, 330, 822, 34, BROWN_D)
line(330, 822, 384, 862, 40, INK); line(330, 822, 384, 862, 31, BROWN_D)
ellipse(394, 868, 27, 19, INK, 0.3); ellipse(392, 864, 21, 14, (70,48,40), 0.3)
# harness half on: chest strap askew + dangling strap with bells
arc(300, 668, 92, -0.55*math.pi, 0.75*math.pi, 26, INK)
arc(300, 668, 92, -0.55*math.pi, 0.75*math.pi, 19, RED)
for a in (-0.35, -0.05, 0.25, 0.55):
    bx, by = 300+92*math.cos(a*math.pi), 668+92*math.sin(a*math.pi)
    circle(bx, by, 13, INK); circle(bx, by, 10, GOLD); circle(bx-3, by-3, 3, CREAM)
path([(372,742),(420,806),(404,872)], 14, INK)     # undone strap hanging
path([(372,742),(420,806),(404,872)], 9, RED_D)
circle(404, 884, 15, INK); circle(404, 884, 12, GOLD); circle(400, 880, 4, CREAM)
rect(386, 724, 414, 752, INK); rect(391, 729, 409, 747, GOLD)  # loose buckle

# gift-sack pillow under his head
ellipse(196, 724, 118, 74, INK, 0.08); ellipse(196, 718, 110, 68, GREEN, 0.08)
ellipse(160, 690, 44, 30, GREEN_D, 0.4)
present(128, 742, 62, 52, RED, GOLD)
present(258, 756, 54, 46, TEAL, CREAM)
path([(110,676),(196,652),(282,676)], 8, GOLD)

# neck + big head resting sideways on the pillow
line(300, 640, 226, 606, 92, INK); line(300, 640, 226, 606, 80, BROWN)
ellipse(196, 580, 108, 92, INK, 0.32)
ellipse(196, 576, 100, 85, BROWN, 0.32)
ellipse(150, 630, 66, 46, TAN, 0.35)            # muzzle / cheek
ellipse(112, 652, 40, 30, (238,204,160), 0.35)
circle(84, 664, 24, INK); circle(84, 664, 20, RED)      # big red nose, dimmed
circle(77, 656, 6, (255,170,160))
arc(140, 676, 26, 0.05*math.pi, 0.55*math.pi, 6, INK)   # contented smile
ellipse(146, 686, 12, 18, INK, 0.3); ellipse(146, 688, 9, 15, PINK, 0.3)  # tongue lolling out
ellipse(238, 636, 30, 19, PINK, 0.3)            # rosy cheek
arc(214, 566, 30, 0.08*math.pi, 0.92*math.pi, 9, INK)   # closed eye (happy curve)
line(192, 592, 182, 604, 6, INK); line(214, 598, 208, 612, 6, INK); line(236, 592, 238, 606, 6, INK)  # lashes
arc(214, 528, 34, 1.08*math.pi, 1.72*math.pi, 8, BROWN_D)  # relaxed brow
ellipse(292, 540, 46, 20, INK, -0.85); ellipse(290, 538, 40, 15, BROWN_D, -0.85)  # flopped ear
ellipse(290, 540, 24, 8, PINK, -0.85)
ellipse(122, 500, 40, 17, INK, 0.75); ellipse(124, 502, 34, 12, BROWN_D, 0.75)    # other ear
# antlers, sprawling, tangled in Christmas lights
ANT = (110, 72, 44)
path([(238,496),(268,404),(252,316)], 17, INK); path([(238,496),(268,404),(252,316)], 12, ANT)
path([(262,430),(322,392),(352,330)], 13, INK); path([(262,430),(322,392),(352,330)], 9, ANT)
path([(256,364),(312,344)], 11, INK); path([(256,364),(312,344)], 7, ANT)
path([(160,492),(128,402),(142,312)], 17, INK); path([(160,492),(128,402),(142,312)], 12, ANT)
path([(134,426),(76,392),(50,332)], 13, INK); path([(134,426),(76,392),(50,332)], 9, ANT)
path([(136,360),(82,342)], 11, INK); path([(136,360),(82,342)], 7, ANT)
# light strand wound round both antlers, bulbs glowing
strand = [(52,338),(96,392),(140,352),(128,430),(176,470),(232,452),
          (268,402),(322,392),(352,336),(300,318),(252,322),(196,300),
          (142,316),(104,352)]
path(strand, 5, (40,90,60))
BULBS = [(255,90,90),(255,196,64),(96,220,150),(96,180,255),(255,130,200)]
for i, (bx, by) in enumerate(strand):
    c = BULBS[i % len(BULBS)]
    circle(bx, by+12, 20, c, 0.25); circle(bx, by+12, 10, INK); circle(bx, by+12, 8, c)
    circle(bx-3, by+9, 3, CREAM)
# snore bubbles drifting from the nose (wordless sleep cue)
for bx, by, r in [(58,606,13),(38,562,19),(52,508,26)]:
    circle(bx, by, r, INK); circle(bx, by, r-3, (210,235,255))
    circle(bx-r//3, by-r//3, max(3, r//4), CREAM)

# Santa hat slipped off onto the snow below his head
poly([(120,884),(238,884),(196,792),(150,812)], INK)
poly([(128,878),(230,878),(194,800),(156,818)], RED)
poly([(194,800),(262,852),(238,884),(206,842)], RED_D)
ellipse(179, 886, 64, 17, INK); ellipse(179, 884, 58, 14, CREAM)
circle(248, 872, 21, INK); circle(248, 872, 18, CREAM)

# alarm clock on the roof: nearly midnight, bells, ignored
circle(668, 896, 56, INK); circle(668, 896, 50, RED)
circle(668, 896, 40, CREAM)
for a in range(12):
    ang = a*math.pi/6
    line(668+31*math.cos(ang), 896+31*math.sin(ang),
         668+37*math.cos(ang), 896+37*math.sin(ang), 4, INK)
line(668, 896, 668, 864, 7, INK)                # minute hand at twelve
line(668, 896, 652, 874, 8, INK)                # hour hand just before
circle(668, 896, 6, RED_D)
circle(628, 846, 17, INK); circle(628, 846, 14, GOLD)
circle(708, 846, 17, INK); circle(708, 846, 14, GOLD)
line(642, 940, 626, 968, 9, INK); line(694, 940, 710, 968, 9, INK)
for a in (-0.7, -0.25, 0.25, 0.7):              # ringing ticks, unheard
    line(668+66*math.sin(a), 896-66*math.cos(a),
         668+82*math.sin(a), 896-82*math.cos(a), 6, GOLD)

# steaming cocoa + cookie plate by his hoof
ellipse(452, 946, 62, 16, INK); ellipse(452, 944, 56, 13, CREAM)
circle(438, 934, 24, INK); circle(438, 934, 21, (196,138,80))
for cx, cy in [(430,928),(446,940),(438,920)]:
    circle(cx, cy, 4, (90,54,32))
poly([(478,910),(530,910),(522,962),(486,962)], INK)
poly([(483,915),(525,915),(518,957),(490,957)], TEAL)
arc(532, 936, 17, -0.5*math.pi, 0.5*math.pi, 8, TEAL)
ellipse(504, 913, 23, 7, (120,74,44))
for sx in (492, 516):                           # steam curls
    arc(sx, 884, 13, 0.2*math.pi, 1.5*math.pi, 5, (235,244,255))

# falling snow over everything, varied sizes
for _ in range(240):
    x, y = random.randrange(W), random.randrange(H)
    circle(x, y, random.choice([2,3,3,4,5]), SNOW, 0.9)
# soft vignette to seat the scene
for y in range(H):
    for x in range(0, W, 4):
        d = math.hypot(x-512, y-512)/724
        if d > 0.78:
            blend_px(x, y, (20,16,48), min(0.35, (d-0.78)*1.1))
            blend_px(x+1, y, (20,16,48), min(0.35, (d-0.78)*1.1))
            blend_px(x+2, y, (20,16,48), min(0.35, (d-0.78)*1.1))
            blend_px(x+3, y, (20,16,48), min(0.35, (d-0.78)*1.1))

def write_png(path):
    raw = b''.join(b'\x00' + bytes(px[y*W*3:(y+1)*W*3]) for y in range(H))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)

if __name__ == '__main__':
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, 'entry.png'))
