"""Minecraft Day 9 v2 (42s, user script). Reuses drawing engine from render.py."""
import math, random, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance
import render as R
from render import (W, H, FPS, FLOOR, YEL, WHT, RED, font, clamp, ease_out, ease_io, lerp, piecewise, pixel_tex, radial,
                    draw_player, draw_wither, draw_skull, debris, sparks, crit_stars, bloom, explosion, pill, draw_heart,
                    text_img, paste_center, caption, rule, subscribe_img, poly_rect)

DUR = 42.0
import os as _os
STRETCH = float(_os.environ.get('STRETCH', '1'))
BLUE = (120, 200, 255)
NR_PAL = [(110, 38, 38), (125, 46, 44), (95, 32, 34), (140, 56, 52), (82, 26, 30)]
BR_PAL = [(46, 22, 27), (54, 26, 31), (40, 19, 23), (60, 30, 34)]

# ---------------------------------------------------------------- timeline constants
T_BOOM = 4.3            # fortress explosion
DIG0, DIG_STEP, NCOL = 7.25, 0.3, 8
HILL_X1, CELL, ROOF_Y = 650, 65, 830
# skulls in the burrow: (fire, src ('L'/'C'), target, duration, kind)
SHOTS = [(9.55, 'L', (500, 1300), 0.5, 'boom'), (10.15, 'C', (430, 1290), 0.5, 'boom'), (10.8, 'L', (330, 1230), 0.5, 'hit'),
         (15.1, 'L', (350, 1060), 0.5, 'block'), (15.9, 'C', (350, 1080), 0.5, 'block')]
BLUE_FIRE, BLUE_HIT = 16.95, 17.85
BREACH_T = 17.4
VOLLEY = [22.0, 22.35, 22.7, 23.05]
BOUNCES = [23.9, 24.6, 25.3, 26.0, 26.6]
ARMOR_T = 23.3
HITS = [30.3, 30.9, 31.5, 32.1, 32.7]
FINAL = 33.8
LIGHT = 34.8
RUINS_T = 35.6
STAR_LAND = 39.3
FREEZE0, FREEZE1, FREEZE_AT = 19.0, 22.0, 18.98


def build():
    A = R.build_assets()
    A['blue'] = radial(512, (150, 200, 255, 200), (60, 110, 255, 0), 1.0)
    # bridge scene background
    bg = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):
        k = y / 1480
        d.line([(0, y), (W, y)], fill=(int(lerp(18, 130, k ** 1.6)), int(lerp(5, 40, k ** 1.6)), int(lerp(6, 12, k)), 255))
    rnd = random.Random(5)
    for i in range(9):
        x = rnd.randint(-60, W); w = rnd.randint(80, 200); top = rnd.randint(700, 1150)
        d.rectangle([x, top, x + w, 1480], fill=(48, 14, 14))
        d.rectangle([x + w * 0.3, top + 60, x + w * 0.45, top + 110], fill=(160, 70, 20))
    for x in range(-40, W, 260):
        d.rectangle([x, 1100, x + 170, 1130], fill=(55, 16, 16))
    A['bridge_bg'] = bg
    deck = pixel_tex(W, 100, 10, BR_PAL, 11).convert('RGBA')
    dd = ImageDraw.Draw(deck)
    for row, y in enumerate((0, 50)):
        dd.rectangle([0, y, W, y + 5], fill=(24, 11, 14))
        for x in range(-100 + (50 if row else 0), W, 100):
            dd.rectangle([x, y, x + 5, y + 50], fill=(24, 11, 14))
    A['deck'] = deck
    A['bricktex'] = pixel_tex(W, H, 10, BR_PAL, 12).convert('RGBA')
    A['lavasea'] = pixel_tex(W + 200, 460, 20, [(255, 140, 20), (255, 180, 40), (230, 90, 10), (255, 210, 80), (210, 70, 10)], 13, [4, 3, 3, 1, 2]).convert('RGBA')
    # hill texture (netherrack blocks of 65px)
    hill = pixel_tex(W, H, 13, NR_PAL, 21).convert('RGBA')
    hd = ImageDraw.Draw(hill)
    for x in range(0, W, CELL):
        hd.line([(x, 0), (x, H)], fill=(70, 22, 25), width=2)
    for y in range(0, H, CELL):
        hd.line([(0, y), (W, y)], fill=(70, 22, 25), width=2)
    A['hill'] = hill
    A['hill_dark'] = ImageEnhance.Brightness(hill).enhance(0.38)
    return A


# ---------------------------------------------------------------- state
def boss_val(t):
    if t < 3.0:
        return ease_io(t / 3.0)
    v = 1.0
    for h in VOLLEY:
        if t >= h + 0.18: v -= 0.125
    for h in HITS:
        if t >= h: v -= 0.08
    if t >= FINAL: v = 0
    return max(0, v)


def hp_at(t):
    return int(round(piecewise(t, [(0, 20), (T_BOOM, 20), (T_BOOM + 0.05, 16), (11.3, 16), (11.35, 13), (15.0, 7),
                                   (BLUE_HIT, 7), (BLUE_HIT + 0.05, 4), (22.0, 4), (26.8, 1)])))


def black_hearts(t):
    if 11.3 <= t < 26.8:
        return min(10, int((t - 11.3) / 0.38) + 1)
    return 0


def kills_at(t):
    return 34 if t >= FINAL + 0.4 else 33


def draw_hud(img, t, A):
    d = ImageDraw.Draw(img)
    pill(d, (50, 140, 390, 250))
    d.text((85, 158), 'KILLS', font=font(64), fill=(215, 215, 215))
    kp = clamp(1 - (t - FINAL - 0.4) / 0.4) if t >= FINAL + 0.4 else 0
    d.text((300, 196), str(kills_at(t)), font=font(90 * (1 + 0.4 * kp)), fill=YEL if kp > 0 else WHT, anchor='mm')
    got = t >= STAR_LAND
    gp = clamp(1 - (t - STAR_LAND) / 0.5) if got else 0
    pill(d, (735, 140, 1030, 250), outline=YEL if got else None)
    img.alpha_composite(A['star_small'], (760, 153))
    d.text((935, 196), '1/1' if got else '0/1', font=font(90 * (1 + 0.35 * gp)), fill=YEL if got else WHT, anchor='mm')
    pill(d, (258, 272, 822, 344), r=36)
    hp, nb = hp_at(t), black_hearts(t)
    shake = hp <= 2 or 11.3 <= t < 26.8
    rnd = random.Random(int(t * 12))
    for i in range(10):
        col = (40, 34, 38) if i < nb else (225, 30, 40)
        if i == nb - 1 and (t - 11.3) % 0.38 < 0.12 and nb < 10:
            col = (255, 255, 255)
        l = col if hp >= i * 2 + 1 else None
        r = col if hp >= i * 2 + 2 else None
        hy = 285 + (rnd.randint(-6, 6) if shake else 0)
        draw_heart(d, 293 + i * 50, hy, l, r)
    if t < RUINS_T:
        v = boss_val(t)
        ghost = boss_val(t - 0.35) if t > 3.3 else v
        armored = ARMOR_T <= t < FINAL
        d.text((540, 395), 'Wither', font=font(50), fill=(235, 235, 235), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        x0, x1, y0, y1 = 90, 990, 430, 464
        d.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], fill=(10, 0, 12, 230))
        d.rectangle([x0, y0, x1, y1], fill=(70, 10, 80))
        if ghost > v:
            d.rectangle([x0, y0, x0 + (x1 - x0) * ghost, y1], fill=(255, 255, 255, 200))
        if v > 0:
            col = BLUE if (armored or t < T_BOOM) else (190, 40, 210)
            hi = (210, 240, 255) if (armored or t < T_BOOM) else (230, 120, 245)
            d.rectangle([x0, y0, x0 + (x1 - x0) * v, y1], fill=col)
            d.rectangle([x0, y0, x0 + (x1 - x0) * v, y0 + 8], fill=hi)
        for sx in range(x0 + 45, x1, 45):
            d.line([(sx, y0), (sx, y1)], fill=(40, 0, 50), width=3)
        if 22.6 <= t < 23.6:  # 50% marker
            a = int(255 * clamp(1 - abs(t - 23.1) / 0.5))
            d.text((540, 505), '50%', font=font(60), fill=(255, 255, 255, a), anchor='mm', stroke_width=5, stroke_fill=(0, 0, 0, a))


# ---------------------------------------------------------------- scenes
def lava_sea(img, A, t, y0=1480):
    off = int((t * 30) % 200)
    img.paste(A['lavasea'].crop((off, 0, off + W, H - y0)), (0, y0))
    d = ImageDraw.Draw(img)
    for x in range(0, W, 40):
        yy = y0 + math.sin(t * 2 + x * 0.02) * 6
        d.rectangle([x, yy - 6, x + 40, yy + 4], fill=(255, 220, 110))
    bloom(img, A, 540, y0 + 30, 700, 0.35, 'soft')


def embers(img, t, n=55, seed=7):
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for i in range(n):
        x0 = rnd.uniform(0, W); sp = rnd.uniform(60, 180); ph = rnd.uniform(0, H)
        y = H - ((t * sp + ph) % (H + 100))
        x = x0 + math.sin(t * rnd.uniform(0.5, 2) + i) * 30
        s = rnd.choice((6, 8, 10, 12))
        d.rectangle([x, y, x + s, y + s], fill=rnd.choice(((255, 150, 40), (255, 190, 80), (230, 100, 30))) + (rnd.randint(140, 230),))


CHUNKS = []
_r = random.Random(31)
for i in range(16):
    x = _r.uniform(560, 1060); y = _r.uniform(1240, 1330)
    CHUNKS.append((x, y, _r.uniform(-500, 500), _r.uniform(-1200, -300), _r.uniform(50, 110), _r.uniform(-400, 400), _r.choice(BR_PAL)))
for i in range(6):
    CHUNKS.append((_r.uniform(410, 510), _r.uniform(880, 1050), _r.uniform(-300, 300), _r.uniform(-900, -300), _r.uniform(50, 90), _r.uniform(-400, 400), _r.choice(BR_PAL)))


def bridge_scene(img, t, A, ruined):
    img.paste(A['bridge_bg'], (0, 0))
    lava_sea(img, A, t)
    d = ImageDraw.Draw(img)
    deck_right = W if not ruined else 560
    # pillars
    for px in (120, 540, 900):
        if ruined and px > 600:
            continue
        top = 1340
        img.paste(A['bricktex'].crop((px, top, px + 120, 1500)), (px, top))
        d.rectangle([px, top, px + 6, 1500], fill=(24, 11, 14))
    # fence
    for x in range(20, deck_right - 20, 130):
        d.rectangle([x, 1110, x + 22, 1240], fill=(40, 16, 20))
    d.rectangle([0, 1140, deck_right, 1158], fill=(40, 16, 20))
    # deck
    img.paste(A['deck'].crop((0, 0, deck_right, 100)), (0, 1240))
    if ruined:
        rnd = random.Random(4)
        for yy in range(1240, 1340, 25):
            d.rectangle([deck_right, yy, deck_right + rnd.randint(5, 50), yy + 25], fill=rnd.choice(BR_PAL))
    # the wall the hero hides behind
    wall_top = 860 if not ruined else 1060
    img.paste(A['bricktex'].crop((400, wall_top, 520, 1240)), (400, wall_top))
    d.rectangle([396, wall_top, 524, wall_top + 18], fill=(70, 34, 38))
    if ruined:
        for k in range(4):
            d.rectangle([400 + k * 30, wall_top - (k % 2) * 25 - 10, 430 + k * 30, wall_top], fill=(54, 26, 31))
        # floating debris on lava
        rnd = random.Random(9)
        for i in range(7):
            x = rnd.uniform(600, 1040); s = rnd.uniform(40, 80)
            y = 1500 + math.sin(t * 1.5 + i) * 5
            poly_rect(d, x, y, s, s * 0.6, rnd.uniform(-20, 20), rnd.choice(BR_PAL))
    embers(img, t)


def falling_chunks(img, t):
    dt = t - T_BOOM
    if not (0 <= dt < 3.0):
        return
    d = ImageDraw.Draw(img)
    for i, (x, y, vx, vy, s, rv, col) in enumerate(CHUNKS):
        px = x + vx * dt; py = y + vy * dt + 1300 * dt * dt
        if py > 1520:
            # splash
            ts = (1520 - y - vy * 0) and None
            continue
        poly_rect(d, px, py, s, s, rv * dt, col)
        d.rectangle([px - s / 2, py - s / 2, px + s / 2, py - s / 2 + 6], fill=(80, 40, 44))
    # splashes: approximate time when chunk hits lava
    for i, (x, y, vx, vy, s, rv, col) in enumerate(CHUNKS):
        a, b, c = 1300, vy, y - 1520
        tl = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
        sd = dt - tl
        if 0 <= sd < 0.5:
            sparks(img, t, T_BOOM + tl, x + vx * tl, 1500, 10, i + 50, (255, 170, 40), 0.5, 600)


def hill_layers(t):
    """returns mask of the full hill shape and mask of solid (non-dug) blocks."""
    full = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(full)
    tops = [640, 640, 640, 575, 575, 640, 640, 700, 700, 700]
    for i, tp in enumerate(tops):
        d.rectangle([i * CELL, tp, (i + 1) * CELL - 1, FLOOR + 5], fill=255)
    solid = full.copy()
    sd = ImageDraw.Draw(solid)
    for c in range(NCOL):
        if t >= DIG0 + c * DIG_STEP:
            x1 = HILL_X1 - c * CELL
            sd.rectangle([x1 - CELL, ROOF_Y, x1 - 1, FLOOR + 5], fill=0)
    if t >= BREACH_T:
        for (x, y) in ((585, 700), (585, 765), (520, 765), (520, 700)):
            sd.rectangle([x, y, x + CELL - 1, y + CELL - 1], fill=0)
            d.rectangle([x, y, x + CELL - 1, y + CELL - 1], fill=0)
    return full, solid


def wither_pos2(t):
    if t < 3.0:
        cx, cy = 540, 760
    elif t < 7.0:
        cx, cy = 790, 640
    else:
        cx = piecewise(t, [(7, 900), (16.4, 900), (16.9, 820), (17.6, 820), (18.2, 900), (27, 880), (29, 900)])
        cy = piecewise(t, [(7, 900), (16.4, 900), (16.9, 380), (17.6, 380), (18.2, 880), (27, 860), (29, 940)])
    if not (16.4 <= t < 18.2):
        cy += math.sin(t * 2.2) * 14
    return cx, cy


def head_pos(t, which):
    cx, cy = wither_pos2(t)
    return (cx - 215, cy - 95) if which == 'L' else (cx, cy - 130)


def hero_burrow(t):
    p = dict(x=760, F=FLOOR + 10, f=-1, walk=0, back_arm=-10, front_arm=40, item='pick', shield=False, hurt=0, crouch=0)
    if t < DIG0:
        p['x'] = piecewise(t, [(7.0, 800), (DIG0, 740)]); p['walk'] = t * 16
    elif t < 9.75:
        n = min(NCOL, int((t - DIG0) / DIG_STEP) + 1)
        edge = HILL_X1 - n * CELL
        p['x'] = max(230, edge + 100 + 40 * (1 - clamp(((t - DIG0) % DIG_STEP) / 0.15)))
        p['front_arm'] = 70 + 90 * abs(math.sin((t - DIG0) / DIG_STEP * math.pi))
        p['walk'] = t * 10
    elif t < 22.0:
        p.update(f=1, x=250, item='sword', front_arm=40)
        if 10.9 <= t < 11.7: p['hurt'] = 0.75 if (t * 20) % 2 < 1 else 0.3
        if 11.3 <= t < 15.0 and (t - 11.3) % 0.38 < 0.08: p['hurt'] = 0.5
        if 14.8 <= t: p['shield'] = True
        if 15.0 <= t < 18.5:
            p['x'] = 300
        if BLUE_HIT <= t < BLUE_HIT + 0.4:
            p['hurt'] = 0.8; p['x'] = piecewise(t, [(BLUE_HIT, 300), (BLUE_HIT + 0.3, 210)])
        if t >= BLUE_HIT + 0.3: p['x'] = 210
        if t >= 18.4: p['crouch'] = 30
    elif t < 27.0:
        p.update(f=1, item='bow', back_arm=95, x=piecewise(t, [(22.0, 210), (22.0, 520)]))
        cyc = [h for h in VOLLEY + BOUNCES if h - 0.3 <= t < h + 0.05]
        p['front_arm'] = 92 if cyc else 70
    elif t < FINAL - 0.8:
        p.update(f=1, item='sword', x=piecewise(t, [(27.0, 520), (30.0, 660)]), walk=t * 6 if t < 30 else 0)
        p['front_arm'] = R.swing_angle(t, HITS)
        p['back_arm'] = -10
    elif t < FINAL + 0.25:
        k = clamp((t - (FINAL - 0.8)) / 0.8)
        p.update(f=1, item='sword', x=lerp(660, 700, k))
        p['F'] = FLOOR + 10 - math.sin(k * math.pi * 0.85) * 300
        p['front_arm'] = lerp(60, 185, ease_io(k)) if t < FINAL else lerp(185, 40, (t - FINAL) / 0.25)
    else:
        p.update(f=1, item='sword', x=piecewise(t, [(FINAL + 0.25, 700), (34.6, 560)]), shield=True)
        p['F'] = piecewise(t, [(FINAL + 0.25, FLOOR - 60), (FINAL + 0.45, FLOOR + 10)])
    return p


def skull_path(t, shot):
    t0, src, tgt, dur, kind = shot
    sx, sy = head_pos(t0, src)
    k = (t - t0) / dur
    return sx, sy, tgt, k


def burrow_scene(img, t, A):
    img.paste(R.render_world(t, A), (0, 0))
    cx, cy = wither_pos2(t)
    flash = 0.0
    for h in VOLLEY + HITS + [FINAL]:
        if 0 <= t - h - (0.18 if h in VOLLEY else 0) < 0.12: flash = 0.8
    white = 0.5 + 0.5 * math.sin((t - FINAL) * (14 + (t - FINAL) * 12)) if FINAL + 0.2 <= t < LIGHT + 0.1 else 0
    armor = clamp((t - ARMOR_T) / 0.4) if ARMOR_T <= t < FINAL else 0
    if t < LIGHT + 0.1:
        draw_wither(img, cx, cy, t, flash, white, armor, A=A)
    if ARMOR_T <= t < ARMOR_T + 0.5:
        sparks(img, t, ARMOR_T, cx, cy - 60, 24, 5, BLUE, 0.5, 1300)
    # hill: dark interior + solid blocks
    full, solid = hill_layers(t)
    img.paste(A['hill_dark'], (0, 0), full)
    if t >= DIG0 + NCOL * DIG_STEP:  # torch inside
        d = ImageDraw.Draw(img)
        d.rectangle([150, 1010, 162, 1080], fill=(110, 70, 35))
        fl = 4 * math.sin(t * 25)
        d.rectangle([146, 990 + fl, 166, 1012], fill=(255, 200, 60))
        bloom(img, A, 156, 1000, 160, 0.5, 'soft')
    img.paste(A['hill'], (0, 0), solid)
    # dig particles
    for c in range(NCOL):
        tc = DIG0 + c * DIG_STEP
        x1 = HILL_X1 - c * CELL
        debris(img, t, tc, x1 - CELL / 2, 1150, 10, 200 + c, tuple(NR_PAL), 0.5)
    # hero
    p = hero_burrow(t)
    if not (LIGHT <= t):
        draw_player(img, p['x'], p['F'], p['f'], p['walk'], p['back_arm'], p['front_arm'], p['item'], p['shield'], p['hurt'], t, A, p['crouch'])
    d = ImageDraw.Draw(img)
    # normal skulls
    for n, sh in enumerate(SHOTS):
        sx, sy, (tx, ty), k = skull_path(t, sh)
        if 0 <= k < 1:
            for j in range(6):
                kk = k - j * 0.05
                if kk < 0: break
                xx, yy = lerp(sx, tx, kk), lerp(sy, ty, kk)
                s = 34 - j * 4
                d.rectangle([xx - s / 2, yy - s / 2, xx + s / 2, yy + s / 2], fill=(50, 45, 50, 150 - j * 22))
            draw_skull(d, lerp(sx, tx, k), lerp(sy, ty, k), 62)
        te = sh[0] + sh[3]
        if sh[4] == 'block':
            sparks(img, t, te, tx, ty, 18, n + 70, (255, 240, 170), 0.35, 1000)
            if 0 <= t - te < 0.5:  # deflected skull
                k2 = t - te
                draw_skull(d, tx + 500 * k2, ty - 600 * k2 + 1500 * k2 * k2, 50)
        else:
            explosion(img, A, t, te, tx, ty, 0.9, n * 13)
    # blue skull through the roof
    sx, sy = head_pos(BLUE_FIRE, 'C')
    tx, ty = 330, 1180
    k = (t - BLUE_FIRE) / (BLUE_HIT - BLUE_FIRE)
    if BLUE_FIRE - 0.5 <= t < BLUE_FIRE:
        bloom(img, A, sx, sy, 140 * (1 - (BLUE_FIRE - t) / 0.5) + 20, 0.9, 'blue')
    if 0 <= k < 1:
        for j in range(8):
            kk = k - j * 0.035
            if kk < 0: break
            xx, yy = lerp(sx, tx, kk), lerp(sy, ty, kk)
            s = 50 - j * 5
            d.rectangle([xx - s / 2, yy - s / 2, xx + s / 2, yy + s / 2], fill=(120, 200, 255, 170 - j * 20))
        x, y = lerp(sx, tx, k), lerp(sy, ty, k)
        bloom(img, A, x, y, 120, 0.8, 'blue')
        draw_skull(d, x, y, 74, 0.85)
    debris(img, t, BREACH_T, 585, 765, 22, 555, tuple(NR_PAL), 0.9)
    sparks(img, t, BREACH_T, 585, 765, 18, 556, BLUE, 0.4, 900)
    explosion(img, A, t, BLUE_HIT, tx, ty, 1.3, 77)
    # arrows
    for i, h in enumerate(VOLLEY + BOUNCES):
        t0 = h - 0.0
        fx, fy = 640, FLOOR - 330
        ex, ey = cx - 130, cy + 30
        bounce = h in BOUNCES
        if t0 <= t < t0 + 0.18:
            k = (t - t0) / 0.18
            x, y = lerp(fx, ex, k), lerp(fy, ey, k)
            ang = math.atan2(ey - fy, ex - fx)
            d.line([(x - 70 * math.cos(ang), y - 70 * math.sin(ang)), (x, y)], fill=(130, 90, 50), width=7)
            d.polygon([(x + 20 * math.cos(ang), y + 20 * math.sin(ang)), (x - 6 * math.sin(ang), y + 6 * math.cos(ang)),
                       (x + 6 * math.sin(ang), y - 6 * math.cos(ang))], fill=(190, 190, 200))
        th = t0 + 0.18
        if bounce:
            if th <= t < th + 0.8:
                k = t - th
                x = ex - 450 * k; y = ey - 650 * k + 1600 * k * k
                a = k * 18
                d.line([(x - 40 * math.cos(a), y - 40 * math.sin(a)), (x + 40 * math.cos(a), y + 40 * math.sin(a))], fill=(130, 90, 50), width=7)
            sparks(img, t, th, ex, ey, 20, 90 + i, (200, 240, 255), 0.4, 900)
            sparks(img, t, th, ex, ey, 10, 190 + i, (255, 230, 120), 0.3, 600)
        else:
            sparks(img, t, th, ex, ey, 8, 300 + i, (255, 120, 120), 0.25, 500)
    # sword hits
    for n, h in enumerate(HITS):
        hx, hy = wither_pos2(h)
        sparks(img, t, h, hx - 150, hy + 60, 14, n, BLUE, 0.3, 900)
        debris(img, t, h, hx - 150, hy + 60, 6, n + 300, ((60, 60, 66), (40, 40, 46), (90, 90, 96)), 0.6)
    crit_stars(img, t, FINAL, cx - 120, cy, 34, 6, 0.9)
    sparks(img, t, FINAL, cx - 120, cy, 30, 41, (255, 255, 255), 0.4, 1500)
    if FINAL + 0.3 <= t < LIGHT + 0.2:
        k = (t - FINAL - 0.3) / (LIGHT - FINAL - 0.1)
        bloom(img, A, cx, cy, 200 + 600 * k, 0.3 + 0.6 * k, 'bloom_w')


def ruins_scene(img, t, A):
    bridge_scene(img, t, A, True)
    hx, F = 270, 1250
    # star falling
    k = clamp((t - 36.3) / (STAR_LAND - 36.3))
    hand_y = F - 345 - 165 + 20
    sy = lerp(-150, hand_y - 40, ease_io(k) * 0.3 + k * 0.7 if k < 1 else 1)
    sx = hx + 25 + math.sin(t * 2.2) * 50 * (1 - k)
    arm = piecewise(t, [(36.0, 30), (37.8, 30), (38.6, 168)])
    if t < STAR_LAND:
        draw_player(img, hx, F, 1, 0, -10, arm, None, False, 0, t, A)
        if t >= 36.3:
            # trail
            d = ImageDraw.Draw(img)
            for j in range(10):
                yy = sy - j * 28
                s = 18 - j * 1.5
                d.rectangle([sx - s / 2, yy - s / 2, sx + s / 2, yy + s / 2], fill=(255, 250, 200, 200 - j * 18))
            bloom(img, A, sx, sy, 230, 0.9, 'soft')
            s = A['star_small'].resize((120, 120), R.Image.NEAREST)
            sc = abs(math.cos(t * 2.0)) * 0.6 + 0.4
            paste_center(img, s.resize((max(1, int(120 * sc)), 120), R.Image.NEAREST), sx, sy)
    else:
        draw_player(img, hx, F, 1, 0, -10, 165 + math.sin(t * 3) * 3, 'star', False, 0, t, A)
        sparks(img, t, STAR_LAND, hx + 25, hand_y - 60, 24, 61, (255, 250, 200), 0.6, 700)


def boom_hook(img, t, A):
    """0–3s: Day 8's BAM, blue charging wither, filling bar, countdown."""
    img.paste(R.render_world(t, A), (0, 0))
    cx, cy = wither_pos2(t)
    pulse = 0.6 + 0.4 * math.sin(t * 10)
    bloom(img, A, cx, cy - 40, 420 + 60 * pulse + 80 * t, 0.85, 'blue')
    draw_wither(img, cx, cy, t, white=0.0, A=A, blue=0.55 + 0.25 * pulse)
    draw_player(img, 210, FLOOR + 10, 1, 0, -10, 40, 'sword', True, 0, t, A)
    debris(img, t, 0.0, cx, cy, 26, 1, ((110, 38, 38), (140, 56, 52), (80, 70, 50), (60, 30, 34)), 1.2)
    if t < 0.5:
        bloom(img, A, cx, cy, 300 + 900 * t, 1 - t / 0.5, 'bloom')


def fortress_scene(img, t, A):
    ruined = t >= T_BOOM
    bridge_scene(img, t, A, ruined)
    cx, cy = wither_pos2(t)
    if t < T_BOOM:
        k = (t - 3.0) / (T_BOOM - 3.0)
        bloom(img, A, cx, cy - 40, 380 + 500 * k, 0.9, 'blue')
        draw_wither(img, cx, cy, t, white=clamp((k - 0.6) * 2) * (0.5 + 0.5 * math.sin(t * 40)), A=A, blue=0.8)
    else:
        draw_wither(img, cx, cy, t, A=A)
    # hero runs behind the wall
    x = piecewise(t, [(3.0, 760), (3.9, 300)])
    walk = t * 22 if t < 3.9 else 0
    crouch = 40 if 3.9 <= t < 5.6 else 0
    hurt = 0.7 if T_BOOM <= t < T_BOOM + 0.25 else 0
    f = -1 if t < 3.9 else 1
    draw_player(img, x, 1250, f, walk, -10 if f > 0 else 30, 40 if f > 0 else 80, 'sword', t >= 3.9, hurt, t, A, crouch)
    falling_chunks(img, t)
    explosion(img, A, t, T_BOOM, cx, cy + 100, 3.0, 9)


def scene(t, A):
    img = Image.new('RGBA', (W, H))
    img._blend = True
    if t < 3.0:
        boom_hook(img, t, A)
    elif t < 7.0:
        fortress_scene(img, t, A)
    elif t < RUINS_T:
        burrow_scene(img, t, A)
    else:
        ruins_scene(img, t, A)
    return img


# ---------------------------------------------------------------- camera / post
def shake(t):
    s = 40 * clamp(1 - t / 0.6) + (6 + 6 * t if t < 3.0 else 0)
    if 3.0 <= t < T_BOOM: s += 10 + 14 * (t - 3.0)
    if T_BOOM <= t < T_BOOM + 1.2: s += 60 * (1 - (t - T_BOOM) / 1.2)
    for sh in SHOTS:
        te = sh[0] + sh[3]
        if 0 <= t - te < 0.3: s += (24 if sh[4] != 'block' else 10) * (1 - (t - te) / 0.3)
    if 0 <= t - BLUE_HIT < 0.5: s += 40 * (1 - (t - BLUE_HIT) / 0.5)
    if 0 <= t - BREACH_T < 0.3: s += 18
    for h in HITS:
        if 0 <= t - h < 0.15: s += 16
    if 0 <= t - FINAL < 0.4: s += 36 * (1 - (t - FINAL) / 0.4)
    if FINAL + 0.3 <= t < LIGHT: s += 8 + 20 * (t - FINAL - 0.3)
    if 0 <= t - LIGHT < 0.6: s += 40 * (1 - (t - LIGHT) / 0.6)
    return s


def zoom(t):
    z = 1.0 + 0.12 * clamp(1 - t / 0.5)
    if 27.0 <= t < FINAL: z += 0.12 * ease_io((t - 27.0) / 3.0)
    if FINAL <= t < FINAL + 0.5: z += 0.12 + 0.1 * (1 - ease_out((t - FINAL) / 0.5))
    elif FINAL + 0.5 <= t < LIGHT + 0.6: z += 0.12
    for h in HITS:
        if 0 <= t - h < 0.12: z += 0.03
    if 36.0 <= t < 40.0: z += 0.06 * ease_io((t - 36.0) / 4.0)
    return z


def focus(t):
    if 27.0 <= t < LIGHT + 0.6: return (700, 1000)
    if t >= 36.0: return (300, 1000)
    return (540, 1000)


def post(img, t, A):
    dark, red, colr = 0, 0, (0, 0, 0)
    if 11.3 <= t < 22.0:
        dark = clamp((t - 11.3) / 3.5) * 0.85
        colr = (20, 0, 25)
    if 22.0 <= t < 27.0:
        dark = 0.5
        colr = (20, 0, 25)
    if 27.0 <= t < LIGHT:
        dark = 0.8
        red = 0.35 + 0.25 * math.sin(t * 8)
    if 36.0 <= t:
        dark = 0.4
    if red > 0:
        layer = Image.new('RGBA', (W, H), (200, 0, 0, 0))
        layer.putalpha(A['vig_mask'].point(lambda v: int(v * red)))
        img.alpha_composite(layer)
    if dark > 0:
        layer = Image.new('RGBA', (W, H), colr + (0,))
        layer.putalpha(A['vig_mask'].point(lambda v: int(min(255, v * 1.4) * dark)))
        img.alpha_composite(layer)


def world_frame(t, A, i):
    img = scene(t, A)
    z, s = zoom(t), shake(t)
    if z > 1.001 or s > 0.5:
        rnd = random.Random(i)
        ox, oy = rnd.uniform(-s, s), rnd.uniform(-s, s)
        fx, fy = focus(t)
        cw, ch = W / z, H / z
        x0 = clamp(fx - cw * fx / W + ox, -70, W - cw + 70)
        y0 = clamp(fy - ch * fy / H + oy, -70, H - ch + 70)
        img = img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR)
    img._blend = True
    post(img, t, A)
    return img


# ---------------------------------------------------------------- text / UI
def countdown(img, t):
    seq = [(0.0, '10'), (1.0, '9'), (2.0, '8')]
    seq += [(3.0 + i * 0.185, str(7 - i)) for i in range(7)]
    cur = None
    for ts, s in seq:
        if t >= ts: cur = (ts, s)
    if cur is None or t >= T_BOOM:
        return
    ts, s = cur
    big = t < 3.0
    size = 520 if big else 300
    p = (t - ts) / 0.15
    im = text_img(((s, WHT if big else RED),), size)
    paste_center(img, im, 540, 960 if big else 760, 1 + 0.5 * (1 - ease_out(p)), clamp(p * 2) * (0.9 if big else 1))


@lru_cache(1)
def subscribed_img():
    f = font(100)
    w = int(f.getlength('SUBSCRIBED')) + 120
    im = Image.new('RGBA', (w + 20, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 14, w + 10, 180], 26, fill=(40, 40, 40))
    d.rounded_rectangle([10, 6, w + 10, 168], 26, fill=(95, 95, 95))
    d.text((10 + w / 2, 88), 'SUBSCRIBED', font=f, fill=(235, 235, 235), anchor='mm')
    return im


@lru_cache(1)
def bell_img():
    s = 24
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pat = ["....XX....", "...XWWX...", "..XWWWWX..", "..XWWWWX..", "..XWWWWX..", ".XWWWWWWX.", ".XWWWWWWX.", "XWWWWWWWWX", "XXXXXXXXXX", "....XX...."]
    for j, row in enumerate(pat):
        for i, ch in enumerate(row):
            if ch != '.':
                d.point((i + 7, j + 7), fill=(20, 20, 20, 255) if ch == 'X' else (255, 214, 0, 255))
    return im.resize((150, 150), Image.NEAREST)


@lru_cache(1)
def cursor_img():
    im = Image.new('RGBA', (16, 22), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(1, 1), (1, 17), (5, 13), (8, 20), (11, 19), (8, 12), (13, 12)]
    d.polygon(pts, fill=(255, 255, 255), outline=(0, 0, 0))
    return im.resize((96, 132), Image.NEAREST)


def subscribe_ui(img, t):
    k = t - FREEZE0
    bx, by = 540, 1000
    clicked = k >= 1.35
    p = clamp(k / 0.2)
    squash = 0.9 if 1.3 <= k < 1.45 else 1.0
    btn = subscribed_img() if clicked else subscribe_img()
    paste_center(img, btn, bx, by, (1 + 0.5 * (1 - ease_out(p))) * squash, clamp(p * 2))
    if clicked:
        bk = k - 1.45
        rot = math.sin(bk * 22) * 25 * math.exp(-bk * 1.5) if bk > 0 else 0
        paste_center(img, bell_img(), bx + 360, by - 10, 1 + 0.4 * clamp(1 - bk / 0.15), clamp(bk / 0.1 + 1), rot)
        if bk > 0:
            d = ImageDraw.Draw(img)
            for j in range(2):
                r = 90 + j * 30 + (bk * 80) % 40
                a = int(255 * clamp(1 - bk / 1.2))
                d.arc([bx + 360 - r, by - 10 - r, bx + 360 + r, by - 10 + r], -60, 60, fill=(255, 214, 0, a), width=8)
                d.arc([bx + 360 - r, by - 10 - r, bx + 360 + r, by - 10 + r], 120, 240, fill=(255, 214, 0, a), width=8)
    # cursor
    cx = piecewise(k, [(0.25, 930), (1.15, bx + 40), (2.2, bx + 40), (2.8, 980)])
    cy = piecewise(k, [(0.25, 1520), (1.15, by + 20), (2.2, by + 20), (2.8, 1500)])
    sc = 0.85 if 1.25 <= k < 1.4 else 1.0
    if k >= 0.25:
        paste_center(img, cursor_img(), cx + 40, cy + 60, sc)
        if 1.25 <= k < 1.6:
            d = ImageDraw.Draw(img)
            r = 30 + (k - 1.25) * 300
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, int(255 * (1 - (k - 1.25) / 0.35))), width=6)


def texts(img, t):
    C = caption
    C(img, t, 0.1, 3.0, [('DAY 9:', YEL), ("IT'S", WHT), ('CHARGING', RED)])
    C(img, t, 3.0, T_BOOM, [('RUN!', RED)], size=190)
    C(img, t, T_BOOM + 0.3, 5.8, [('THE', WHT), ('FORTRESS...', WHT)])
    C(img, t, 5.8, 7.0, [('GONE.', RED)], size=190)
    rule(img, t, 7.1, 9.5, 'RULE #1', 'NEVER FIGHT IT IN THE OPEN')
    C(img, t, 7.0, 9.5, [('DIG.', WHT), ('FAST.', YEL)])
    C(img, t, 9.5, 10.9, [('SKULLS', RED), ('INCOMING', WHT)])
    C(img, t, 11.3, 13.0, [('DIRECT', WHT), ('HIT', RED)])
    C(img, t, 13.0, 15.0, [('MY', WHT), ('HEARTS', WHT), ('\n', None), ('GOING', WHT), ('BLACK', RED)])
    C(img, t, 15.6, 16.4, [('BLOCKED!', YEL), ('1', WHT)])
    C(img, t, 16.4, 17.2, [('BLOCKED!', YEL), ('2', WHT)])
    C(img, t, 17.2, BLUE_HIT, [('BLUE', (120, 200, 255)), ('SKULL?!', WHT)])
    C(img, t, BLUE_HIT, FREEZE0, [('THROUGH', WHT), ('THE', WHT), ('WALL', RED)])
    C(img, t, FREEZE0, FREEZE1, [('BEFORE', WHT), ('I', WHT), ('DIE...', RED)], cy=1600)
    C(img, t, 22.0, ARMOR_T, [('50%', YEL)], size=190)
    C(img, t, ARMOR_T, 24.3, [('ARMOR', BLUE), ('UP', WHT)])
    C(img, t, 24.3, 27.0, [('ARROWS', WHT), ('BOUNCE', RED)], cy=1480)
    rule(img, t, 24.3, 27.0, 'RULE #2', 'HALF HP – SWORD ONLY')
    C(img, t, 27.0, 29.0, [('HALF', RED), ('A', WHT), ('HEART', RED)])
    C(img, t, 29.0, 30.3, [('SWORD', WHT), ('OUT.', YEL)])
    C(img, t, 30.3, FINAL - 0.8, [('ALL', WHT), ('IN.', RED)], size=190)
    C(img, t, FINAL - 0.8, FINAL, [('ONE', WHT), ('MORE...', RED)])
    C(img, t, FINAL, LIGHT, [('CRITICAL', YEL), ('HIT', WHT)])
    C(img, t, 36.6, 38.5, [('NETHER', YEL), ('STAR', YEL)])
    C(img, t, 38.5, 40.0, [('NO', WHT), ('PORTAL.', RED), ('\n', None), ('NO', WHT), ('WAY', WHT), ('HOME.', RED)])
    if t >= 40.0:
        p = (t - 40.0) / 0.15
        paste_center(img, text_img((('DAY 10', YEL),), 330), 540, 1000, 1 + 0.5 * (1 - ease_out(p)), clamp(p * 2))


def frame(i, A):
    t = i / FPS / STRETCH
    if FREEZE0 <= t < FREEZE1:
        img = world_frame(FREEZE_AT, A, int(FREEZE_AT * FPS)).convert('RGB')
        img = ImageEnhance.Color(img).enhance(0.35).convert('RGBA')
        img._blend = True
        img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, 110)))
        draw_hud(img, FREEZE_AT, A)
        subscribe_ui(img, t)
        texts(img, t)
        # freeze 'pause' bars top-right flash
        if (t - FREEZE0) < 0.12:
            img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 255, int(160 * (1 - (t - FREEZE0) / 0.12)))))
        return img.convert('RGB')
    img = world_frame(t, A, i)
    draw_hud(img, t, A)
    countdown(img, t)
    texts(img, t)
    fl = 0
    if t < 0.25: fl = 1 - t / 0.25
    if T_BOOM <= t < T_BOOM + 0.6: fl = max(fl, 1 - (t - T_BOOM) / 0.6)
    if 0 <= t - BLUE_HIT < 0.12: fl = max(fl, 0.5)
    if FINAL <= t < FINAL + 0.15: fl = max(fl, 0.75 * (1 - (t - FINAL) / 0.15))
    if LIGHT <= t < RUINS_T: fl = max(fl, ease_out((t - LIGHT) / 0.15))
    if RUINS_T <= t < 36.4: fl = max(fl, 1 - ease_io((t - RUINS_T) / 0.8))
    if fl > 0:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 250, int(255 * clamp(fl)))))
    return img.convert('RGB')


_A = None


def worker(i):
    global _A
    if _A is None:
        _A = build()
    return frame(i, _A).tobytes()


if __name__ == '__main__':
    import multiprocessing as mp
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        A = build()
        for ts in sys.argv[2:]:
            frame(int(round(float(ts) * FPS)), A).save(f'v2_{ts}.png')
        sys.exit()
    n = int(round(DUR * STRETCH * FPS))
    with mp.Pool(4) as pool:
        for b in pool.imap(worker, range(n), chunksize=4):
            sys.stdout.buffer.write(b)
