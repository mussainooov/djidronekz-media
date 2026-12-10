"""Minecraft Day 9 short: The Wither fight. Renders 1080x1920 @30fps frames to stdout (raw RGB)."""
import math, random, sys, os
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

_orig_draw = ImageDraw.Draw


def _blend_draw(im, mode=None):
    d = _orig_draw(im, mode)
    if im.mode == 'RGBA' and getattr(im, '_blend', False):
        d.draw = Image.core.draw(im.im, 1)
    return d


ImageDraw.Draw = _blend_draw

W, H, FPS = 1080, 1920, 30
DUR = 34.5
FLOOR = 1350
FONT = os.path.join(os.path.dirname(__file__), '..', 'fonts', 'Anton.ttf')

YEL = (255, 214, 0); WHT = (255, 255, 255); RED = (235, 40, 40); GRN = (40, 190, 80)


def font(sz):
    return _font(int(sz))


@lru_cache(None)
def _font(sz):
    return ImageFont.truetype(FONT, sz)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3


def ease_io(x):
    x = clamp(x); return x * x * (3 - 2 * x)


def lerp(a, b, k):
    return a + (b - a) * k


def piecewise(t, pts):
    """pts: list of (time, value); linear interpolation with ease."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return lerp(v0, v1, ease_io((t - t0) / max(1e-6, t1 - t0)))
    return pts[-1][1]


def pixel_tex(w, h, cell, palette, seed, weights=None):
    rnd = random.Random(seed)
    sw, sh = w // cell + 1, h // cell + 1
    im = Image.new('RGB', (sw, sh))
    px = im.load()
    for y in range(sh):
        for x in range(sw):
            px[x, y] = rnd.choices(palette, weights)[0]
    return im.resize((sw * cell, sh * cell), Image.NEAREST).crop((0, 0, w, h))


def radial(size, inner, outer, power=1.6):
    """RGBA radial gradient sprite: color inner at center to outer (with alpha) at edge."""
    im = Image.new('RGBA', (size, size))
    px = im.load(); c = size / 2
    for y in range(size):
        for x in range(size):
            d = clamp(math.hypot(x - c + .5, y - c + .5) / c)
            k = d ** (1 / power)
            px[x, y] = tuple(int(lerp(inner[i], outer[i], k)) for i in range(4))
    return im


# ---------------------------------------------------------------- static assets
def build_assets():
    A = {}
    # back wall: nether bricks
    brick = pixel_tex(W, FLOOR, 8, [(46, 22, 27), (54, 26, 31), (40, 19, 23), (60, 30, 34)], 1)
    d = ImageDraw.Draw(brick)
    for row, y in enumerate(range(0, FLOOR, 64)):
        d.rectangle([0, y, W, y + 6], fill=(24, 11, 14))
        off = 0 if row % 2 else 64
        for x in range(-128 + off, W, 128):
            d.rectangle([x, y, x + 6, y + 64], fill=(24, 11, 14))
    # fortress windows (glowing)
    for x0 in (170, 770):
        d.rectangle([x0, 470, x0 + 150, 720], fill=(230, 110, 20))
        d.rectangle([x0 + 10, 480, x0 + 140, 710], fill=(255, 150, 40))
        for bx in range(x0 + 18, x0 + 150, 32):
            d.rectangle([bx, 470, bx + 10, 720], fill=(40, 18, 20))
    # fence along the back
    for x in range(0, W, 150):
        d.rectangle([x + 40, 1060, x + 70, FLOOR], fill=(42, 18, 22))
    d.rectangle([0, 1110, W, 1132], fill=(42, 18, 22))
    d.rectangle([0, 1210, W, 1232], fill=(42, 18, 22))
    wall = brick.convert('RGBA')
    # warm light from below + darkness above
    shade = Image.new('RGBA', (W, FLOOR))
    sd = shade.load()
    for y in range(FLOOR):
        k = y / FLOOR
        a = int(lerp(200, 0, ease_io(k * 1.3)))
        for x in range(W):
            sd[x, y] = (8, 2, 2, a)
    wall.alpha_composite(shade)
    glow = radial(1400, (255, 120, 30, 120), (255, 80, 10, 0), 1.2)
    wall.alpha_composite(glow, (-160, FLOOR - 820))
    A['wall'] = wall
    # floor: netherrack
    floor = pixel_tex(W, H - FLOOR, 12, [(110, 38, 38), (125, 46, 44), (95, 32, 34), (140, 56, 52), (82, 26, 30)], 2).convert('RGBA')
    fd = ImageDraw.Draw(floor)
    fd.rectangle([0, 0, W, 10], fill=(160, 70, 60))
    fs = Image.new('RGBA', floor.size)
    fsd = fs.load()
    for y in range(floor.size[1]):
        a = int(clamp(y / floor.size[1]) * 190)
        for x in range(W):
            fsd[x, y] = (10, 2, 3, a)
    floor.alpha_composite(fs)
    A['floor'] = floor
    # lava texture (tall, for scrolling falls)
    A['lava'] = pixel_tex(80, FLOOR + 400, 10, [(255, 140, 20), (255, 180, 40), (230, 90, 10), (255, 210, 80), (210, 70, 10)], 3, [4, 3, 3, 1, 2]).convert('RGBA')
    A['bloom'] = radial(512, (255, 255, 230, 255), (255, 120, 20, 0), 0.9)
    A['bloom_w'] = radial(512, (255, 255, 255, 255), (255, 255, 255, 0), 0.8)
    A['soft'] = radial(512, (255, 200, 90, 170), (255, 120, 30, 0), 1.0)
    # vignettes
    v = Image.new('L', (W // 4, H // 4))
    vp = v.load()
    for y in range(H // 4):
        for x in range(W // 4):
            dx = (x - W / 8) / (W / 8); dy = (y - H / 8) / (H / 8)
            vp[x, y] = int(clamp((math.hypot(dx, dy) - 0.55) / 0.75) ** 1.4 * 255)
    v = v.resize((W, H), Image.BILINEAR)
    A['vig_mask'] = v
    A['star_small'] = star_sprite(84)
    A['star_big'] = star_sprite(420)
    return A


def star_sprite(size):
    s = 24
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s / 2 - .5
    def st(r1, r2, rot, fill):
        pts = []
        for i in range(8):
            r = r1 if i % 2 == 0 else r2
            a = rot + i * math.pi / 4
            pts.append((c + r * math.cos(a), c + r * math.sin(a)))
        d.polygon(pts, fill=fill)
    st(11.5, 3.2, -math.pi / 2, (90, 90, 80, 255))
    st(10.5, 2.6, -math.pi / 2, (245, 245, 225, 255))
    st(6.5, 2.4, -math.pi / 4, (220, 220, 190, 255))
    d.rectangle([c - 2, c - 2, c + 2, c + 2], fill=(255, 255, 255, 255))
    d.point([(c - 1, c - 3), (c + 3, c)], fill=(170, 240, 255, 255))
    return im.resize((size, size), Image.NEAREST)


# ---------------------------------------------------------------- drawing helpers
def tint(c, k, to=(255, 40, 40)):
    if k <= 0:
        return c
    return tuple(int(lerp(c[i], to[i], k)) for i in range(3)) + tuple(c[3:])


def limb(d, px, py, ang, length, width, segs, flip=1, outline=None):
    """Rect hanging from pivot. ang in degrees: 0 = down, 90 = forward (facing dir). segs: list of (frac_end, color)."""
    a = math.radians(ang)
    dx, dy = math.sin(a) * flip, math.cos(a)
    nx, ny = -dy, dx
    hw = width / 2
    start = 0.0
    for frac, col in segs:
        s0, s1 = start * length, frac * length
        p = [(px + dx * s0 + nx * hw, py + dy * s0 + ny * hw), (px + dx * s1 + nx * hw, py + dy * s1 + ny * hw),
             (px + dx * s1 - nx * hw, py + dy * s1 - ny * hw), (px + dx * s0 - nx * hw, py + dy * s0 - ny * hw)]
        d.polygon(p, fill=col, outline=outline)
        start = frac
    return px + dx * length, py + dy * length, dx, dy


def poly_rect(d, cx, cy, w, h, ang, fill, outline=None, width=0):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = sx * w / 2, sy * h / 2
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    d.polygon(pts, fill=fill, outline=outline, width=width)


def draw_sword(d, hx, hy, dx, dy, k=0):
    # blade along direction (dx,dy) from hand
    nx, ny = -dy, dx
    L, Wd = 190, 30
    def q(a, b, w, col):
        d.polygon([(hx + dx * a + nx * w, hy + dy * a + ny * w), (hx + dx * b + nx * w, hy + dy * b + ny * w),
                   (hx + dx * b - nx * w, hy + dy * b - ny * w), (hx + dx * a - nx * w, hy + dy * a - ny * w)], fill=col)
    q(-35, 10, 9, tint((100, 62, 30), k))
    q(8, 22, 26, tint((30, 120, 120), k))
    q(22, L, Wd / 2 + 3, tint((25, 95, 105), k))
    q(22, L, Wd / 2 - 2, tint((95, 228, 222), k))
    for s in range(40, L - 10, 34):
        q(s, s + 12, Wd / 2 - 2, tint((50, 180, 180), k))
    q(L - 4, L + 22, 7, tint((95, 228, 222), k))


def draw_shield(d, x, y, f, k=0):
    poly_rect(d, x, y, 100, 190, -6 * f, tint((150, 150, 155), k))
    poly_rect(d, x, y, 82, 172, -6 * f, tint((132, 92, 52), k))
    for o in (-22, 0, 22):
        poly_rect(d, x + o * math.cos(math.radians(-6 * f)), y + o * math.sin(math.radians(-6 * f)), 4, 172, -6 * f, tint((95, 64, 36), k))
    poly_rect(d, x, y, 36, 36, -6 * f, tint((235, 120, 30), k))


def draw_item(d, kind, hx, hy, dx, dy, t, k=0, A=None, img=None):
    if kind == 'sword':
        a = math.atan2(dx, dy) + math.radians(75) * (1 if dx >= 0 or dy > 0 else 1)
        f = 1 if A is None else 1
        draw_sword(d, hx, hy, math.sin(a), math.cos(a), k)
    elif kind == 'pick':
        a = math.atan2(dx, dy) + math.radians(75)
        ux, uy = math.sin(a), math.cos(a)
        nx, ny = -uy, ux
        def q(a0, b0, w, col):
            d.polygon([(hx + ux * a0 + nx * w, hy + uy * a0 + ny * w), (hx + ux * b0 + nx * w, hy + uy * b0 + ny * w),
                       (hx + ux * b0 - nx * w, hy + uy * b0 - ny * w), (hx + ux * a0 - nx * w, hy + uy * a0 - ny * w)], fill=col)
        q(-30, 170, 9, tint((110, 70, 35), k))
        tx, ty = hx + ux * 160, hy + uy * 160
        for sgn in (1, -1):
            d.polygon([(tx + nx * 10 * sgn - ux * 14, ty + ny * 10 * sgn - uy * 14), (tx + nx * 95 * sgn - ux * 40, ty + ny * 95 * sgn - uy * 40),
                       (tx + nx * 85 * sgn - ux * 60, ty + ny * 85 * sgn - uy * 60), (tx - ux * 28, ty - uy * 28)], fill=tint((25, 95, 105), k))
            d.polygon([(tx + nx * 10 * sgn - ux * 18, ty + ny * 10 * sgn - uy * 18), (tx + nx * 85 * sgn - ux * 42, ty + ny * 85 * sgn - uy * 42),
                       (tx - ux * 28, ty - uy * 28)], fill=tint((95, 228, 222), k))
    elif kind == 'milk':
        cx, cy = hx + dx * 30, hy + dy * 30
        d.polygon([(cx - 45, cy - 40), (cx + 45, cy - 40), (cx + 35, cy + 40), (cx - 35, cy + 40)], fill=(150, 150, 160))
        d.polygon([(cx - 40, cy - 36), (cx + 40, cy - 36), (cx + 30, cy + 34), (cx - 30, cy + 34)], fill=(190, 190, 200))
        d.rectangle([cx - 40, cy - 44, cx + 40, cy - 28], fill=(250, 250, 250))
        d.line([(cx - 45, cy - 40), (cx, cy - 70), (cx + 45, cy - 40)], fill=(120, 120, 130), width=6)
    elif kind == 'apple':
        cx, cy = hx + dx * 30, hy + dy * 30
        for (ox, oy, w, h, col) in ((-36, -30, 72, 66, (200, 150, 20)), (-30, -26, 60, 58, (250, 205, 40)), (-18, -18, 16, 16, (255, 245, 170)),
                                    (-4, -48, 8, 20, (110, 70, 30)), (4, -50, 22, 12, (70, 160, 50))):
            d.rectangle([cx + ox, cy + oy, cx + ox + w, cy + oy + h], fill=col)
    elif kind == 'bow':
        cx, cy = hx + dx * 10, hy + dy * 10
        d.arc([cx - 40, cy - 110, cx + 60, cy + 110], -80, 80, fill=(120, 75, 35), width=16)
        d.line([(cx + 14, cy - 108), (cx + 14, cy + 108)], fill=(220, 220, 220), width=3)
    elif kind == 'star' and img is not None:
        s = A['star_small'].resize((130, 130), Image.NEAREST)
        g = A['soft'].resize((380, 380))
        cx, cy = int(hx + dx * 30), int(hy + dy * 30 - 40)
        img.alpha_composite(g, (cx - 190, cy - 190))
        img.alpha_composite(s, (cx - 65, cy - 65))


def draw_player(img, x, F, f=1, walk=0.0, back_arm=10, front_arm=20, item='sword', shield=False, hurt=0.0, t=0, A=None, crouch=0):
    d = ImageDraw.Draw(img)
    k = hurt
    skin, hair = tint((205, 145, 105), k), tint((85, 56, 36), k)
    shirt, shirt_d = tint((240, 122, 32), k), tint((200, 95, 22), k)
    pants, pants_d = tint((42, 62, 150), k), tint((30, 46, 115), k)
    shoe = tint((55, 55, 62), k)
    hip = F - 180 + crouch
    sw = math.sin(walk) * 32
    # shadow
    d.ellipse([x - 90, F - 12, x + 90, F + 14], fill=(20, 6, 6, 150))
    limb(d, x - 4 * f, hip, -sw, 180, 58, [(0.85, pants_d), (1, shoe)], f)
    limb(d, x - 8 * f, F - 345 + crouch, back_arm, 165, 48, [(0.3, shirt_d), (1, tint((180, 125, 90), k))], f)
    if item == 'bow':
        hx, hy, dx, dy = limb(d, x - 8 * f, F - 345 + crouch, back_arm, 165, 48, [(0.3, shirt_d), (1, tint((180, 125, 90), k))], f)
    # body
    d.rectangle([x - 36, F - 362 + crouch, x + 36, hip], fill=shirt)
    d.rectangle([x - 36 if f > 0 else x + 22, F - 362 + crouch, x - 22 if f > 0 else x + 36, hip], fill=shirt_d)
    d.rectangle([x - 40, F - 366 + crouch, x + 40, F - 346 + crouch], fill=tint((225, 105, 25), k))
    limb(d, x + 4 * f, hip, sw, 180, 58, [(0.85, pants), (1, shoe)], f)
    # head
    hy0 = F - 482 + crouch
    d.rectangle([x - 60, hy0, x + 60, hy0 + 120], fill=skin)
    d.rectangle([x - 60, hy0, x + 60, hy0 + 30], fill=hair)
    if f > 0:
        d.rectangle([x - 60, hy0, x - 18, hy0 + 75], fill=hair)
        d.rectangle([x + 18, hy0 + 48, x + 48, hy0 + 66], fill=(245, 245, 245))
        d.rectangle([x + 18, hy0 + 48, x + 32, hy0 + 66], fill=(40, 60, 190))
        d.rectangle([x + 22, hy0 + 92, x + 56, hy0 + 100], fill=tint((150, 92, 70), k))
    else:
        d.rectangle([x + 18, hy0, x + 60, hy0 + 75], fill=hair)
        d.rectangle([x - 48, hy0 + 48, x - 18, hy0 + 66], fill=(245, 245, 245))
        d.rectangle([x - 32, hy0 + 48, x - 18, hy0 + 66], fill=(40, 60, 190))
        d.rectangle([x - 56, hy0 + 92, x - 22, hy0 + 100], fill=tint((150, 92, 70), k))
    if shield:
        draw_shield(d, x + 52 * f, F - 255 + crouch, f, k)
    if item == 'bow':
        draw_item(d, 'bow', hx, hy, dx, dy, t, k)
        hx, hy, dx, dy = limb(d, x + 6 * f, F - 345 + crouch, front_arm, 150, 48, [(0.3, shirt), (1, skin)], f)
        return (hx, hy)
    hx, hy, dx, dy = limb(d, x + 6 * f, F - 345 + crouch, front_arm, 165, 48, [(0.3, shirt), (1, skin)], f)
    if item:
        draw_item(d, item, hx, hy, dx, dy, t, k, A, img)
    return (hx, hy)


def wither_rects(cx, cy, t, tail_amp=1.0):
    R = []  # (x0,y0,x1,y1,role)
    R.append((cx - 270, cy - 38, cx + 270, cy + 8, 'bone'))
    R.append((cx - 22, cy + 8, cx + 22, cy + 270, 'bone'))
    for i, yy in enumerate((cy + 55, cy + 105, cy + 155)):
        w = 120 - i * 8
        R.append((cx - w, yy, cx + w, yy + 26, 'bone'))
    for hx, hy, s in ((cx - 215, cy - 95, 118), (cx + 215, cy - 95, 118), (cx, cy - 130, 160)):
        R.append((hx - s / 2, hy - s / 2, hx + s / 2, hy + s / 2, 'head'))
    return R


def draw_wither(img, cx, cy, t, flash=0.0, white=0.0, armor=0.0, scale=1.0, A=None, blue=0.0):
    # tail polygon chain
    d = ImageDraw.Draw(img)
    def col(c):
        c = tint(c, blue, (70, 110, 230))
        c = tint(c, flash, (255, 60, 60))
        return tint(c, white, (255, 255, 255))
    if armor > 0:
        x0, y0 = int(cx - 380), int(cy - 300)
        layer = Image.new('RGBA', (760, 800), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        pulse = 0.75 + 0.25 * math.sin(t * 9)
        a = int(200 * armor * pulse)
        for (a0, b0, a1, b1, role) in wither_rects(cx, cy, t):
            g = 22
            ld.rectangle([a0 - x0 - g, b0 - y0 - g, a1 - x0 + g, b1 - y0 + g], fill=(120, 210, 255, a))
        ld.rectangle([cx - 60 - x0, cy + 240 - y0, cx + 60 - x0, cy + 480 - y0], fill=(120, 210, 255, a))
        layer = layer.filter(ImageFilter.GaussianBlur(14))
        img.alpha_composite(layer, (x0, y0))
        d = ImageDraw.Draw(img)
    # tail
    px, py = cx, cy + 250
    ang = 0
    for i in range(4):
        ang += math.sin(t * 3 + i * 0.9) * 14 + 8
        px2, py2, _, _ = limb(d, px, py, ang, 70, 40 - i * 6, [(1, col((52, 52, 60)))], 1)
        px, py = px2 - math.sin(math.radians(ang)) * 6, py2 - 6
    for (a0, b0, a1, b1, role) in wither_rects(cx, cy, t):
        if role == 'bone':
            d.rectangle([a0, b0, a1, b1], fill=col((50, 50, 58)))
            d.rectangle([a0, b0, a1, b0 + 8], fill=col((72, 72, 82)))
        else:
            s = a1 - a0
            d.rectangle([a0 - 6, b0 - 6, a1 + 6, b1 + 6], fill=col((14, 14, 18)))
            d.rectangle([a0, b0, a1, b1], fill=col((34, 34, 40)))
            d.rectangle([a0, b0, a1, b0 + s * 0.12], fill=col((46, 46, 54)))
            e = s * 0.2
            for ex in (a0 + s * 0.18, a1 - s * 0.18 - e):
                ec = (255, 255, 255) if armor < 0.5 else (200, 240, 255)
                d.rectangle([ex, b0 + s * 0.36, ex + e, b0 + s * 0.36 + e], fill=col(ec))
            d.rectangle([a0 + s * 0.3, b0 + s * 0.72, a1 - s * 0.3, b0 + s * 0.8], fill=col((14, 14, 18)))


def draw_skull(d, x, y, sz=60, k=0):
    d.rectangle([x - sz / 2, y - sz / 2, x + sz / 2, y + sz / 2], fill=tint((26, 26, 30), k, (120, 210, 255)))
    e = sz * 0.2
    d.rectangle([x - sz * 0.3, y - sz * 0.1, x - sz * 0.3 + e, y - sz * 0.1 + e], fill=(150, 150, 150))
    d.rectangle([x + sz * 0.1, y - sz * 0.1, x + sz * 0.1 + e, y - sz * 0.1 + e], fill=(150, 150, 150))


def debris(img, t, t0, x, y, n=18, seed=0, pal=((110, 38, 38), (140, 56, 52), (82, 26, 30), (60, 30, 34)), spd=1.0):
    dt = t - t0
    if dt < 0 or dt > 1.6:
        return
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.uniform(-math.pi * 0.95, -math.pi * 0.05)
        v = rnd.uniform(600, 1500) * spd
        sz = rnd.uniform(18, 46)
        px = x + math.cos(a) * v * dt
        py = y + math.sin(a) * v * dt + 1900 * dt * dt
        if py > FLOOR + 40 and dt > 0.2:
            continue
        rot = rnd.uniform(0, 360) + dt * rnd.uniform(-500, 500)
        poly_rect(d, px, py, sz, sz, rot, rnd.choice(pal))


def sparks(img, t, t0, x, y, n=14, seed=0, col=(255, 230, 120), life=0.45, spd=900):
    dt = t - t0
    if dt < 0 or dt > life:
        return
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    k = 1 - dt / life
    for i in range(n):
        a = rnd.uniform(0, math.tau)
        v = rnd.uniform(0.4, 1) * spd
        r = dt * v
        x1, y1 = x + math.cos(a) * r, y + math.sin(a) * r
        x0, y0 = x + math.cos(a) * r * 0.6, y + math.sin(a) * r * 0.6
        d.line([(x0, y0), (x1, y1)], fill=col + (int(255 * k),), width=7)


def crit_stars(img, t, t0, x, y, n=16, seed=0, life=0.7):
    dt = t - t0
    if dt < 0 or dt > life:
        return
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.uniform(0, math.tau); v = rnd.uniform(300, 800)
        px = x + math.cos(a) * v * dt; py = y + math.sin(a) * v * dt + 400 * dt * dt
        s = 16 * (1 - dt / life) + 4
        d.rectangle([px - s / 2, py - s / 6, px + s / 2, py + s / 6], fill=(255, 245, 200))
        d.rectangle([px - s / 6, py - s / 2, px + s / 6, py + s / 2], fill=(255, 245, 200))


def bloom(img, A, x, y, r, alpha=1.0, key='bloom'):
    if r < 4 or alpha <= 0:
        return
    s = A[key].resize((int(r * 2), int(r * 2)), Image.BILINEAR)
    if alpha < 1:
        a = s.getchannel('A').point(lambda v: int(v * alpha))
        s.putalpha(a)
    img.alpha_composite(s, (int(x - r), int(y - r)))


def explosion(img, A, t, t0, x, y, size=1.0, seed=0):
    dt = t - t0
    if dt < 0 or dt > 1.6:
        return
    if dt < 0.5:
        r = (120 + 380 * ease_out(dt / 0.25)) * size
        bloom(img, A, x, y, r, 1 - dt / 0.5)
    # smoke puffs
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed + 99)
    if dt < 1.2:
        for i in range(10):
            a = rnd.uniform(0, math.tau); v = rnd.uniform(150, 380) * size
            px = x + math.cos(a) * v * dt; py = y + math.sin(a) * v * dt - 120 * dt
            s = (50 + 70 * dt) * min(size, 1.3) * rnd.uniform(0.7, 1.2)
            al = int(120 * (1 - dt / 1.2))
            g = rnd.randint(40, 70)
            d.rectangle([px - s / 2, py - s / 2, px + s / 2, py + s / 2], fill=(g, g - 10, g - 10, al))
    debris(img, t, t0, x, y, int(16 * size), seed)


# ---------------------------------------------------------------- HUD + text
def pill(d, box, alpha=160, r=55, outline=None):
    d.rounded_rectangle(box, r, fill=(14, 8, 8, alpha), outline=outline, width=4 if outline else 0)


HEART = [".XX...XX.",
         "XRRX.XRRX",
         "XRWRXRRRX",
         "XRRRRRRRX",
         "XRRRRRRRX",
         ".XRRRRRX.",
         "..XRRRX..",
         "...XRX...",
         "....X...."]


def draw_heart(d, x, y, fill_l, fill_r, s=5):
    # fill: color tuple or None (empty)
    empty = (70, 22, 26)
    for j, row in enumerate(HEART):
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            if ch == 'X':
                c = (20, 6, 8)
            else:
                f = fill_l if i <= 4 else fill_r
                c = f if f else empty
                if ch == 'W' and f:
                    c = (255, 235, 235)
            d.rectangle([x + i * s, y + j * s, x + i * s + s - 1, y + j * s + s - 1], fill=c)


def draw_hud(img, st, A, t):
    d = ImageDraw.Draw(img)
    pill(d, (50, 140, 390, 250))
    d.text((85, 158), 'KILLS', font=font(64), fill=(215, 215, 215))
    kp = st['kill_pop']
    ks = 90 * (1 + 0.4 * kp)
    d.text((300, 196), str(st['kills']), font=font(ks), fill=YEL if kp > 0 else WHT, anchor='mm', stroke_width=int(4 * kp), stroke_fill=(0, 0, 0))
    gp = st['star_pop']
    pill(d, (735, 140, 1030, 250), outline=(255, 214, 0) if gp > 0 else None)
    img.alpha_composite(A['star_small'], (760, 153))
    d.text((935, 196), st['stars'], font=font(90 * (1 + 0.35 * gp)), fill=YEL if st['stars'] == '1/1' else WHT, anchor='mm')
    # hearts
    pill(d, (258, 272, 822, 344), r=36)
    hp, wfx, absorb, shake = st['hp'], st['wither_fx'], st['absorb'], st['heart_shake']
    red = (225, 30, 40) if not wfx else (40, 34, 38)
    gold = (255, 200, 30)
    rnd = random.Random(int(t * 12))
    for i in range(10):
        hx = 293 + i * 50
        hy = 285 + (rnd.randint(-6, 6) if shake else 0)
        l = r = None
        if hp >= i * 2 + 1: l = red
        if hp >= i * 2 + 2: r = red
        if l is None and hp + absorb >= i * 2 + 1: l = gold
        if r is None and hp + absorb >= i * 2 + 2: r = gold
        draw_heart(d, hx, hy, l, r)
    # boss bar
    if st['boss'] is not None:
        ba = st['boss_alpha']
        d.text((540, 395), 'Wither', font=font(50), fill=(235, 235, 235, int(255 * ba)), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0, int(255 * ba)))
        x0, x1, y0, y1 = 90, 990, 430, 464
        d.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], fill=(10, 0, 12, int(230 * ba)))
        d.rectangle([x0, y0, x1, y1], fill=(70, 10, 80, int(255 * ba)))
        fill_w = (x1 - x0) * st['boss']
        if st['boss_ghost'] > st['boss']:
            d.rectangle([x0, y0, x0 + (x1 - x0) * st['boss_ghost'], y1], fill=(255, 255, 255, int(200 * ba)))
        col = (190, 40, 210) if not st['armored'] else (120, 200, 255)
        if fill_w > 0:
            d.rectangle([x0, y0, x0 + fill_w, y1], fill=col + (int(255 * ba),))
            d.rectangle([x0, y0, x0 + fill_w, y0 + 8], fill=(230, 120, 245, int(255 * ba)) if not st['armored'] else (200, 240, 255, int(255 * ba)))
        for sx in range(x0 + 45, x1, 45):
            d.line([(sx, y0), (sx, y1)], fill=(40, 0, 50, int(255 * ba)), width=3)


@lru_cache(64)
def text_img(words, size, max_w=1000):
    """words: tuple of (text, color) with '\n' as a line break token. Returns RGBA image."""
    lines = [[]]
    for w, c in words:
        if w == '\n':
            lines.append([]); continue
        lines[-1].append((w, c))
    sz = size
    while True:
        f = font(sz)
        gl = lambda w: sz * 0.8 if w == '→' else f.getlength(w)
        widths = [sum(gl(w) for w, _ in ln) + f.getlength(' ') * (len(ln) - 1) for ln in lines]
        if max(widths) <= max_w or sz < 40:
            break
        sz -= 6
    f = font(sz)
    lh = int(sz * 1.12)
    pad = 30
    im = Image.new('RGBA', (int(max(widths)) + pad * 2, lh * len(lines) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for li, ln in enumerate(lines):
        x = (im.width - widths[li]) / 2
        y = pad + li * lh
        for w, c in ln:
            if w == '→':
                cy0 = y + sz * 0.62; L = sz * 0.75; th = sz * 0.11
                pts = [(x, cy0 - th), (x + L * 0.6, cy0 - th), (x + L * 0.6, cy0 - th * 2.6), (x + L, cy0),
                       (x + L * 0.6, cy0 + th * 2.6), (x + L * 0.6, cy0 + th), (x, cy0 + th)]
                d.polygon([(a + 7, b + 9) for a, b in pts], fill=(0, 0, 0, 170))
                d.polygon(pts, fill=c, outline=(0, 0, 0), width=10)
                d.polygon(pts, fill=c)
                x += sz * 0.8 + f.getlength(' ')
                continue
            d.text((x + 7, y + 9), w, font=f, fill=(0, 0, 0, 170), stroke_width=12, stroke_fill=(0, 0, 0, 170))
            d.text((x, y), w, font=f, fill=c, stroke_width=11, stroke_fill=(0, 0, 0))
            x += f.getlength(w) + f.getlength(' ')
    return im


def paste_center(img, im, cx, cy, scale=1.0, alpha=1.0, rot=0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.getchannel('A').point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def caption(img, t, t0, t1, words, cy=1560, size=150):
    if not (t0 <= t < t1):
        return
    im = text_img(tuple(words), size)
    p = (t - t0) / 0.14
    sc = 1 + 0.35 * (1 - ease_out(p))
    al = clamp(p * 1.5)
    if t > t1 - 0.06:
        al *= clamp((t1 - t) / 0.06)
    paste_center(img, im, 540, cy, sc, al)


@lru_cache(8)
def rule_img(title, sub):
    f1, f2 = font(120), font(50)
    w = int(max(f1.getlength(title), f2.getlength(sub))) + 90
    h = 230
    im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 20 + w, 20 + h], fill=(255, 255, 255))
    d.rectangle([28, 28, 12 + w, 12 + h], fill=(220, 30, 40))
    d.text((20 + w / 2, 95), title, font=f1, fill=WHT, anchor='mm')
    d.text((20 + w / 2, 198), sub, font=f2, fill=WHT, anchor='mm')
    return im


def rule(img, t, t0, t1, title, sub, cx=540, cy=1760):
    if not (t0 <= t < t1):
        return
    p = (t - t0) / 0.18
    sc = 1 + 0.6 * (1 - ease_out(p))
    al = clamp(p * 2) * (clamp((t1 - t) / 0.1) if t > t1 - 0.1 else 1)
    paste_center(img, rule_img(title, sub), cx, cy, sc, al, rot=4)


# ---------------------------------------------------------------- timeline
SKULL_SHOTS = [  # (fire time, from head (dx,dy rel wither), target x)
    (3.3, (-215, -95), 260), (3.75, (215, -95), 520), (4.15, (0, -130), 330), (4.55, (-215, -95), 640),
]
HITS1 = [9.75, 10.2, 10.65, 11.35, 11.95]
HITS2 = [20.55, 20.95, 21.35, 21.75, 22.2, 22.6]
FINAL = 24.3


def boss_hp(t):
    v = 1.0
    for i, h in enumerate(HITS1):
        if t >= h: v -= 0.1 if i != 3 else 0.12
    v = max(v, 0.5) if t < 20 else v
    if t >= 13.0: v = min(v, 0.5)
    for h in HITS2:
        if t >= h: v -= 0.07
    if t >= FINAL: v = 0
    return max(0.0, v)


def player_hp(t):
    hp = piecewise(t, [(0, 20), (4.25, 20), (4.3, 14), (4.7, 14), (4.75, 11), (5.0, 11), (7.6, 7), (16.4, 7), (16.45, 1), (18.6, 1), (19.6, 12)])
    return int(round(hp))


def state(t):
    st = {}
    st['hp'] = player_hp(t)
    st['wither_fx'] = 4.75 <= t < 8.3
    st['absorb'] = 4 if t >= 19.2 else 0
    st['heart_shake'] = st['hp'] <= 2 or (4.75 <= t < 8.3)
    st['kills'] = 34 if t >= FINAL + 2.3 else 33
    st['kill_pop'] = clamp(1 - (t - (FINAL + 2.3)) / 0.4) if t >= FINAL + 2.3 else 0
    st['stars'] = '1/1' if t >= 26.6 else '0/1'
    st['star_pop'] = clamp(1 - (t - 26.6) / 0.5) if t >= 26.6 else 0
    if t < 26.4:
        st['boss'] = boss_hp(t)
        prev = boss_hp(t - 0.35)
        st['boss_ghost'] = prev
        st['boss_alpha'] = 1.0 if t < 26.0 else clamp((26.4 - t) / 0.4)
    else:
        st['boss'] = None
    st['armored'] = 13.0 <= t < FINAL
    return st


def shake_amount(t):
    s = 0
    s += 22 * clamp(1 - t / 1.4) * (1 if t < 1.4 else 0)  # roar
    for tt, _, _ in SKULL_SHOTS:
        it = tt + 0.45
        if 0 <= t - it < 0.35: s += 26 * (1 - (t - it) / 0.35)
    for h in HITS1 + HITS2:
        if 0 <= t - h < 0.15: s += 14 * (1 - (t - h) / 0.15)
    if 0 <= t - 16.4 < 0.6: s += 45 * (1 - (t - 16.4) / 0.6)
    if 15.8 <= t < 16.4: s += 8 * (t - 15.8) / 0.6
    if 0 <= t - FINAL < 0.4: s += 36 * (1 - (t - FINAL) / 0.4)
    if FINAL + 0.3 <= t < 26.0: s += 6 + 20 * (t - FINAL - 0.3) / 1.4
    if 0 <= t - 26.0 < 0.6: s += 50 * (1 - (t - 26.0) / 0.6)
    return s


def zoom_at(t):
    z = 1.0
    z += 0.10 * clamp(1 - t / 1.2)
    if 22.8 <= t < FINAL: z += 0.18 * ease_io((t - 22.8) / 1.4)
    if FINAL <= t < FINAL + 0.5: z += 0.18 * (1 - ease_out((t - FINAL) / 0.5))
    for h in HITS1 + HITS2:
        if 0 <= t - h < 0.12: z += 0.03
    if 16.4 <= t < 16.8: z += 0.06 * (1 - (t - 16.4) / 0.4)
    return z


def swing_angle(t, hits, rest=35):
    """front arm angle: wind up before each hit then slash."""
    for h in hits:
        if h - 0.18 <= t < h:
            return lerp(rest, 175, ease_out((t - (h - 0.18)) / 0.18))
        if h <= t < h + 0.12:
            return lerp(175, 50, ease_out((t - h) / 0.08))
    return rest


def render_world(t, A):
    img = Image.new('RGBA', (W, H)); img._blend = True
    img.paste(A['wall'], (0, 0))
    img.paste(A['floor'], (0, FLOOR))
    # lava falls
    off = int((t * 420) % 400)
    lava = A['lava'].crop((0, 400 - off, 80, 400 - off + FLOOR))
    img.paste(lava, (30, 0)); img.paste(lava, (970, 0))
    d = ImageDraw.Draw(img)
    for lx in (30, 970):
        d.rectangle([lx - 6, 0, lx, FLOOR], fill=(60, 18, 10))
        d.rectangle([lx + 80, 0, lx + 86, FLOOR], fill=(60, 18, 10))
    # ambient embers
    rnd = random.Random(7)
    for i in range(55):
        x0 = rnd.uniform(0, W); sp = rnd.uniform(60, 180); ph = rnd.uniform(0, H)
        y = H - ((t * sp + ph) % (H + 100))
        x = x0 + math.sin(t * rnd.uniform(0.5, 2) + i) * 30
        s = rnd.choice((6, 8, 10, 12))
        c = rnd.choice(((255, 150, 40), (255, 190, 80), (230, 100, 30)))
        d.rectangle([x, y, x + s, y + s], fill=c + (rnd.randint(140, 230),))
    return img


def frame(i, A):
    t = i / FPS
    st = state(t)
    star_scene = 26.5 <= t < 29.5
    if star_scene:
        img = render_star_scene(t, A)
    else:
        img = render_world(t, A)
        draw_action(img, t, A, st)
        # camera
        z = zoom_at(t); s = shake_amount(t)
        if z > 1.001 or s > 0.5:
            rnd = random.Random(i)
            ox, oy = rnd.uniform(-s, s), rnd.uniform(-s, s)
            fx, fy = (420, 1000) if not (22.8 <= t < FINAL + 0.5) else (520, 900)
            cw, ch = W / z, H / z
            x0 = clamp(fx - cw * fx / W + ox, -60, W - cw + 60)
            y0 = clamp(fy - ch * fy / H + oy, -60, H - ch + 60)
            img = img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR)
        post_fx(img, t, A, st)
    draw_hud(img, st, A, t)
    draw_text_layer(img, t, A, st)
    # white flashes on top
    fl = 0
    if 26.0 <= t < 26.8: fl = 1 - ease_io((t - 26.5) / 0.3) if t > 26.5 else ease_out((t - 26.0) / 0.12)
    if FINAL <= t < FINAL + 0.15: fl = max(fl, 0.75 * (1 - (t - FINAL) / 0.15))
    if 16.4 <= t < 16.55: fl = max(fl, 0.6 * (1 - (t - 16.4) / 0.15))
    if fl > 0:
        img.alpha_composite(Image.new('RGBA', (W, H), (255, 255, 250, int(255 * clamp(fl)))))
    # fade in from Day 8's end (dark) and out at end
    if t < 0.25:
        img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(255 * (1 - t / 0.25)))))
    return img.convert('RGB')


def post_fx(img, t, A, st):
    red = 0
    if st['hp'] <= 2 and 16.45 <= t < 19.4:
        red = 0.55 + 0.35 * math.sin(t * 9)
    if 4.3 <= t < 4.5: red = max(red, 0.6)
    if 4.75 <= t < 8.3: red = max(red, 0.0)
    dark = 0
    if 22.8 <= t < FINAL: dark = 0.75 * ease_io((t - 22.8) / 0.5)
    if 4.75 <= t < 8.3:
        dark = max(dark, 0.45 + 0.15 * math.sin(t * 6))
    if red > 0:
        layer = Image.new('RGBA', (W, H), (200, 0, 0, 0))
        layer.putalpha(A['vig_mask'].point(lambda v: int(v * red)))
        img.alpha_composite(layer)
    if dark > 0:
        col = (0, 0, 0) if not (4.75 <= t < 8.3) else (25, 0, 30)
        layer = Image.new('RGBA', (W, H), col + (0,))
        layer.putalpha(A['vig_mask'].point(lambda v: int(min(255, v * 1.3) * dark)))
        img.alpha_composite(layer)


def wither_pos(t):
    cx = piecewise(t, [(0, 540), (2.6, 540), (3.2, 700), (8.8, 700), (9.4, 640), (12.6, 640), (13.4, 700), (15.8, 720),
                       (16.15, 760), (16.4, 300), (16.9, 700), (19.6, 700), (20.2, 650), (24.3, 650)])
    cy = piecewise(t, [(0, 820), (2.6, 820), (3.2, 700), (8.8, 700), (9.4, 880), (12.6, 880), (13.4, 700), (15.8, 690),
                       (16.15, 640), (16.4, 1050), (16.9, 700), (19.6, 700), (20.2, 880), (24.3, 880)])
    if not (16.0 <= t < 16.6):
        cy += math.sin(t * 2.2) * 16
    return cx, cy


def player_state(t):
    """returns dict for draw_player + x position."""
    p = dict(x=250, f=1, walk=0, back_arm=-15, front_arm=35, item='sword', shield=True, hurt=0, crouch=0, F=FLOOR + 10)
    bob = math.sin(t * 4) * 3
    p['back_arm'] += bob
    if t < 3.2:
        p['front_arm'] = 40 + bob
    elif t < 4.9:  # dodging skulls
        p['x'] = piecewise(t, [(3.2, 250), (3.7, 400), (4.1, 470), (4.3, 470), (4.45, 380), (4.9, 380)])
        p['walk'] = t * 16 if t < 4.25 else 0
        p['front_arm'] = 60
        if 4.25 <= t < 4.5 or 4.7 <= t < 4.9: p['hurt'] = 0.7
    elif t < 7.5:
        p['x'] = 380
        tick = (t - 4.9) % 0.8
        if tick < 0.12: p['hurt'] = 0.6
        p['shield'] = False
    elif t < 8.6:  # drink milk
        p['x'] = 380; p['shield'] = False; p['item'] = 'milk'
        p['front_arm'] = 150 + math.sin(t * 20) * 6
        p['back_arm'] = -10
    elif t < 12.6:
        p['x'] = piecewise(t, [(8.6, 380), (9.5, 420)])
        p['walk'] = t * 14 if t < 9.5 else 0
        p['shield'] = False
        p['front_arm'] = swing_angle(t, HITS1)
    elif t < 14.2:
        p['x'] = piecewise(t, [(12.6, 420), (13.4, 300)])
        p['walk'] = -t * 14 if t < 13.4 else 0
        p['shield'] = True
    elif t < 15.8:  # bow
        p['x'] = 300; p['shield'] = False; p['item'] = 'bow'
        p['back_arm'] = 95; p['front_arm'] = piecewise(t, [(14.2, 60), (14.6, 92), (14.9, 92), (15.0, 75)])
    elif t < 16.45:
        p['x'] = 300; p['shield'] = True
        p['front_arm'] = 40
    elif t < 18.2:
        p['x'] = piecewise(t, [(16.45, 300), (16.8, 170)])
        p['hurt'] = 0.8 if t < 16.8 else 0
        p['shield'] = False
        p['crouch'] = 40 if t < 17.6 else piecewise(t, [(17.6, 40), (18.0, 0)])
        p['front_arm'] = 20
    elif t < 20.0:  # golden apple
        p['x'] = 170; p['shield'] = False; p['item'] = 'apple'
        p['front_arm'] = 150 + math.sin(t * 22) * 8
        if t >= 19.6: p['item'] = 'sword'; p['front_arm'] = 40
    elif t < 22.8:
        p['x'] = piecewise(t, [(20.0, 170), (20.45, 420)])
        p['walk'] = t * 18 if t < 20.45 else 0
        p['shield'] = False
        p['front_arm'] = swing_angle(t, HITS2)
    elif t < FINAL + 0.2:  # slow-mo jump crit
        p['x'] = 420; p['shield'] = False
        k = clamp((t - 22.8) / (FINAL - 22.8))
        p['F'] = FLOOR + 10 - math.sin(k * math.pi * 0.85) * 260
        p['front_arm'] = lerp(60, 185, ease_io(k)) if t < FINAL else lerp(185, 40, (t - FINAL) / 0.2)
    elif t < 26.5:
        p['x'] = piecewise(t, [(FINAL + 0.2, 420), (25.2, 260)])
        p['F'] = piecewise(t, [(FINAL + 0.2, FLOOR - 60), (FINAL + 0.4, FLOOR + 10)])
        p['shield'] = True; p['front_arm'] = 35
    else:  # with the star
        p['x'] = 540; p['shield'] = False; p['item'] = 'star'
        p['front_arm'] = 165 + math.sin(t * 3) * 4
        p['back_arm'] = -10
    return p


def draw_action(img, t, A, st):
    d = ImageDraw.Draw(img)
    cx, cy = wither_pos(t)
    p = player_state(t)
    # wither
    if t < 26.05:
        flash = 0
        for h in HITS1 + HITS2 + [FINAL]:
            if 0 <= t - h < 0.12: flash = 0.8
        white = 0
        if FINAL + 0.2 <= t < 26.05:
            white = 0.5 + 0.5 * math.sin((t - FINAL) * (14 + (t - FINAL) * 12))
        armor = clamp((t - 13.0) / 0.5) if 13.0 <= t < FINAL else 0
        if 15.8 <= t < 16.4:
            flash = max(flash, 0.35 + 0.3 * math.sin(t * 40))
        draw_wither(img, cx, cy, t, flash, white, armor, A=A)
        if 13.0 <= t < 13.5:
            sparks(img, t, 13.0, cx, cy - 60, 24, 5, (170, 230, 255), 0.5, 1300)
    # skull projectiles + explosions
    dd = ImageDraw.Draw(img)
    for n, (tt, (hx, hy), tx) in enumerate(SKULL_SHOTS):
        wx, wy = wither_pos(tt)
        sx, sy = wx + hx, wy + hy
        ex, ey = tx, FLOOR - 10
        k = (t - tt) / 0.45
        if 0 <= k < 1:
            x, y = lerp(sx, ex, k), lerp(sy, ey, k)
            for j in range(6):
                kk = k - j * 0.04
                if kk < 0: break
                xx, yy = lerp(sx, ex, kk), lerp(sy, ey, kk)
                s = 34 - j * 4
                dd.rectangle([xx - s / 2, yy - s / 2, xx + s / 2, yy + s / 2], fill=(50, 45, 50, 160 - j * 22))
            draw_skull(dd, x, y, 64)
        explosion(img, A, t, tt + 0.45, ex, ey, 1.0, n * 11)
    # wither dash explosion
    explosion(img, A, t, 16.4, 300, FLOOR - 60, 1.9, 77)
    # arrow bounce
    if 14.9 <= t < 15.7:
        dd = ImageDraw.Draw(img)
        if t < 15.08:
            k = (t - 14.9) / 0.18
            x, y = lerp(420, cx - 120, k), lerp(FLOOR - 340, cy + 40, k)
            dd.line([(x - 70, y + 10), (x, y)], fill=(130, 90, 50), width=7)
            dd.polygon([(x, y - 8), (x + 22, y - 3), (x, y + 8)], fill=(180, 180, 190))
        else:
            k = t - 15.08
            x = cx - 120 - 500 * k; y = cy + 40 - 700 * k + 1600 * k * k
            ang = k * 18
            dx, dy = math.cos(ang) * 40, math.sin(ang) * 40
            dd.line([(x - dx, y - dy), (x + dx, y + dy)], fill=(130, 90, 50), width=7)
        sparks(img, t, 15.08, cx - 120, cy + 40, 16, 9, (180, 235, 255), 0.4, 800)
    # player
    if not (26.0 <= t < 26.5):
        draw_player(img, p['x'], p['F'], p['f'], p['walk'], p['back_arm'], p['front_arm'], p['item'], p['shield'], p['hurt'], t, A, p['crouch'])
    # hit fx
    for n, h in enumerate(HITS1 + HITS2):
        hx, hy = wither_pos(h)
        sparks(img, t, h, hx - 150, hy + 60, 12, n, (255, 255, 255), 0.25, 900)
        debris(img, t, h, hx - 150, hy + 60, 6, n + 300, ((60, 60, 66), (40, 40, 46), (90, 90, 96)), 0.6)
    crit_stars(img, t, HITS1[3], wither_pos(HITS1[3])[0] - 140, wither_pos(HITS1[3])[1] + 40, 18, 4)
    crit_stars(img, t, FINAL, cx - 120, cy, 30, 6, 0.9)
    sparks(img, t, FINAL, cx - 120, cy, 30, 41, (255, 255, 255), 0.4, 1500)
    # milk particles
    if 7.6 <= t < 8.6:
        rnd = random.Random(int(t * 15))
        dd = ImageDraw.Draw(img)
        for i in range(6):
            x = p['x'] + rnd.uniform(-90, 90); y = FLOOR - 480 + rnd.uniform(-60, 200)
            dd.rectangle([x, y, x + 12, y + 12], fill=(250, 250, 250, 220))
    if 8.3 <= t < 8.8:
        sparks(img, t, 8.3, p['x'], FLOOR - 300, 20, 13, (255, 120, 120), 0.5, 700)
    # apple crumbs + gold glow
    if 18.3 <= t < 19.6:
        rnd = random.Random(int(t * 15))
        dd = ImageDraw.Draw(img)
        for i in range(5):
            x = p['x'] + 60 + rnd.uniform(-40, 70); y = FLOOR - 420 + rnd.uniform(0, 150)
            dd.rectangle([x, y, x + 12, y + 12], fill=(255, 210, 60, 230))
    if 19.2 <= t < 19.9:
        bloom(img, A, p['x'], FLOOR - 250, 330, 0.7 * (1 - (t - 19.2) / 0.7), 'soft')
    # wither death: growing bloom
    if FINAL + 0.4 <= t < 26.1:
        k = (t - FINAL - 0.4) / 1.3
        bloom(img, A, cx, cy, 200 + 500 * k, 0.3 + 0.5 * k, 'bloom_w')
    explosion(img, A, t, 26.0, cx, cy, 2.6, 123)


def render_star_scene(t, A):
    img = Image.new('RGBA', (W, H), (14, 10, 4, 255))
    d = ImageDraw.Draw(img)
    cx, cy = 540, 980
    rot = t * 0.4
    for i in range(16):
        a0 = rot + i * math.tau / 16
        a1 = a0 + math.tau / 32
        R = 1800
        d.polygon([(cx, cy), (cx + math.cos(a0) * R, cy + math.sin(a0) * R), (cx + math.cos(a1) * R, cy + math.sin(a1) * R)],
                  fill=(120, 95, 15) if i % 2 == 0 else (70, 55, 10))
    layer = Image.new('RGBA', (W, H), (10, 6, 2, 0))
    layer.putalpha(A['vig_mask'].point(lambda v: int(min(255, 60 + v * 1.5))))
    img.alpha_composite(layer)
    k = (t - 26.5)
    sc = ease_out(k / 0.45) * (1 + 0.05 * math.sin(t * 5))
    bloom(img, A, cx, cy, 420 * sc + 1, 0.9, 'soft')
    if sc > 0.02:
        s = A['star_big']
        w = int(420 * sc * (0.75 + 0.25 * abs(math.cos(t * 2.5))))
        h = int(420 * sc)
        paste_center(img, s.resize((max(1, w), max(1, h)), Image.NEAREST), cx, cy)
    # twinkles
    rnd = random.Random(3)
    for i in range(14):
        a = rnd.uniform(0, math.tau); r = rnd.uniform(260, 420)
        ph = rnd.uniform(0, 3)
        b = max(0, math.sin(t * 4 + ph))
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        s = 26 * b
        d.rectangle([x - s / 2, y - s / 8, x + s / 2, y + s / 8], fill=(255, 250, 210))
        d.rectangle([x - s / 8, y - s / 2, x + s / 8, y + s / 2], fill=(255, 250, 210))
    return img


def draw_text_layer(img, t, A, st):
    C = caption
    C(img, t, 0.2, 1.6, [('DAY 9:', YEL), ('THE', WHT), ('WITHER', RED)])
    C(img, t, 1.6, 3.2, [('300', YEL), ('HP.', WHT), ('NO', WHT), ('ESCAPE.', RED)])
    C(img, t, 3.2, 4.75, [('IT', WHT), ('SHOOTS', WHT), ('SKULLS', RED)])
    C(img, t, 4.75, 6.3, [('MY', WHT), ('HEARTS', WHT), ('\n', None), ('TURNED', WHT), ('BLACK', RED)])
    rule(img, t, 6.3, 8.6, 'RULE #3', 'WITHER EFFECT? DRINK MILK')
    C(img, t, 7.6, 8.6, [('MILK.', WHT)], cy=1450)
    C(img, t, 8.6, 9.6, [('MY', WHT), ('TURN', YEL)])
    C(img, t, 9.6, 11.3, [('COMBO!', YEL)])
    C(img, t, 11.3, 12.6, [('CRIT!', YEL)])
    C(img, t, 12.6, 14.2, [('HALF', WHT), ('HP', RED), ('=', WHT), ('ARMOR', (120, 210, 255))])
    C(img, t, 14.2, 15.8, [('ARROWS', WHT), ('BOUNCE', RED)], cy=1480)
    rule(img, t, 14.5, 16.0, 'RULE #4', 'HALF HP – SWORD ONLY')
    C(img, t, 15.8, 16.45, [("IT'S", WHT), ('CHARGING-', RED)])
    C(img, t, 16.7, 18.2, [('HALF', RED), ('A', WHT), ('HEART', RED)])
    C(img, t, 18.2, 20.0, [('GOLDEN', YEL), ('APPLE', YEL)])
    C(img, t, 20.0, 22.8, [('NO', WHT), ('MORE', WHT), ('SHIELD.', RED)])
    C(img, t, 22.8, FINAL, [('ONE', WHT), ('MORE...', RED)])
    C(img, t, FINAL, 25.4, [('CRITICAL', YEL), ('HIT', WHT)])
    C(img, t, 25.4, 26.05, [("IT'S", WHT), ('GONNA', WHT), ('BLOW', RED)])
    if 26.5 <= t < 29.5:
        k = t - 26.5
        if k > 0.35:
            paste_center(img, text_img((('KILL #34', WHT),), 80), 540, 1360, 1, clamp((k - 0.35) / 0.15))
        if k > 0.6:
            p = (k - 0.6) / 0.15
            paste_center(img, text_img((('NETHER', YEL), ('STAR', YEL)), 170), 540, 1520, 1 + 0.4 * (1 - ease_out(p)), clamp(p * 2))
    C(img, t, 29.6, 31.5, [('NEXT:', WHT), ('BEACON', YEL)])
    if t >= 31.5:
        k = t - 31.5
        p = k / 0.15
        paste_center(img, text_img((('DAY 10', YEL), ('→', WHT)), 170), 540, 1530, 1 + 0.4 * (1 - ease_out(p)), clamp(p * 2))
        if k > 0.35:
            q = (k - 0.35) / 0.18
            sc = (1 + 0.5 * (1 - ease_out(q))) * (1 + 0.04 * math.sin(t * 8))
            paste_center(img, subscribe_img(), 540, 1730, sc, clamp(q * 2))


@lru_cache(1)
def subscribe_img():
    f = font(110)
    w = int(f.getlength('SUBSCRIBE')) + 120
    im = Image.new('RGBA', (w + 20, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 14, w + 10, 180], 26, fill=(110, 0, 0))
    d.rounded_rectangle([10, 6, w + 10, 168], 26, fill=(228, 18, 24))
    d.text((10 + w / 2, 88), 'SUBSCRIBE', font=f, fill=WHT, anchor='mm')
    return im


_A = None


def worker(i):
    global _A
    if _A is None:
        _A = build_assets()
    return frame(i, _A).tobytes()


if __name__ == '__main__':
    import multiprocessing as mp
    n = int(DUR * FPS)
    if len(sys.argv) > 1 and sys.argv[1] == 'still':
        A = build_assets()
        for ts in sys.argv[2:]:
            frame(int(float(ts) * FPS), A).save(f'still_{ts}.png')
        sys.exit()
    out = sys.stdout.buffer
    with mp.Pool(4) as pool:
        for b in pool.imap(worker, range(n), chunksize=4):
            out.write(b)
