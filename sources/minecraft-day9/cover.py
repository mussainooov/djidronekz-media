"""Cover for Day 9 (1080x1920; key content inside the 4:5 center crop y 285..1635)."""
import math
from PIL import Image, ImageDraw
import render as R
import render2 as V
from render import W, H, FLOOR, YEL, WHT, RED, text_img, paste_center, draw_heart, draw_wither, draw_player, bloom, sparks, crit_stars

A = V.build()
t = 33.55
img = R.render_world(t, A)
img._blend = True
# big armored wither, right
bloom(img, A, 700, 880, 560, 0.8, 'blue')
draw_wither(img, 700, 900, 1.3, armor=1.0, A=A)
# hero mid-jump crit, sword raised
draw_player(img, 330, FLOOR - 110, 1, 0, -20, 175, 'sword', False, 0, t, A)
crit_stars(img, 0.25, 0.0, 520, 880, 30, 6, 0.9)
sparks(img, 0.12, 0.0, 520, 880, 26, 41, (255, 255, 255), 0.4, 1500)
# vignette
layer = Image.new('RGBA', (W, H), (10, 0, 15, 0))
layer.putalpha(A['vig_mask'].point(lambda v: int(min(255, v * 1.5) * 0.85)))
img.alpha_composite(layer)
# top: DAY 9
paste_center(img, text_img((('DAY', WHT), ('9', YEL)), 270), 540, 450, rot=-3)
# half-heart pill (hook)
d = ImageDraw.Draw(img)
d.rounded_rectangle((330, 1270, 750, 1360), 40, fill=(14, 8, 8, 220), outline=(235, 40, 40), width=6)
for i in range(4):
    draw_heart(d, 375 + i * 90, 1280, (225, 30, 40) if i == 0 else None, None, s=8)
# bottom hook text
paste_center(img, text_img((('HALF', RED), ('A', WHT), ('HEART', RED), ('\n', None), ('VS', WHT), ('THE', WHT), ('WITHER', (190, 60, 220))), 120), 540, 1490, rot=0)
img.convert('RGB').save('cover.png')
img.convert('RGB').crop((0, 285, 1080, 1635)).save('cover_4x5.png')
