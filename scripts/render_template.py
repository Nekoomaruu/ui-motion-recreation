#!/usr/bin/env python3
"""Template from the ui_motion_recreation skill (v1.0.0).

Working render script from the first recreation: reference seconds 0-7
rebuilt as a dark desktop chat app. Choreography: wide -> zoom to model
pill/popover -> drag effort slider to Ultra -> click fast-mode bolt (1.5x)
-> zoom out to prompt -> fast typing -> send -> user bubble + assistant
output + monochrome tool card.

To reuse: change the constants below (PROMPT, OUTPUT, EFFORTS, model label
in draw_prompt/draw_popover, AVATAR_PATH, output filename in main), adjust
CAM/CURSOR keys to the new reference beat map, render stills first
(--stills), inspect, then render full. See ../SKILL.md and
../references/ for the rules this script embodies, especially the
world-space anti-jitter architecture.
"""
import math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DUR = 1920, 1080, 30, 8.0
WS = 2  # world-space scale: scene is drawn once per frame in fixed world
# coordinates at 2x, then the camera is applied as a smooth affine image
# transform. Text is never re-rasterized at changing sizes, so it cannot
# jitter while the camera pans/zooms (the v3 bubble shake).
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
FONT_M = "/usr/share/fonts/truetype/noto/NotoSans-Medium.ttf"
FONT_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
PROMPT = "Yui, buatkan model POCO F4 di blender, habis itu bongkar layer per layer"
OUTPUT = "Okei Nekomaru, akan ku Kerjakan"
# Screenshot the avatar is cropped from (circle at ~(360,130) r~75 in a
# 720x1280 shot). Point this at the new project's asset, or leave missing
# to get a plain placeholder disc.
AVATAR_PATH = "~/workspace/user/files/avatar-screenshot.jpg"
EFFORTS = ["Ringan", "Sedang", "Tinggi", "Sangat Tinggi", "Max", "Ultra"]
EFFORT_COLORS = [(216,216,220),(122,162,255),(91,140,255),(106,124,255),(139,123,255),(176,123,255)]

_font_cache = {}
def font(path, size):
    size = max(6, int(round(size)))
    k = (path, size)
    if k not in _font_cache:
        _font_cache[k] = ImageFont.truetype(path, size)
    return _font_cache[k]

def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def lerp(a, b, t): return a + (b - a) * t
def smooth(t):
    t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t):
    t = clamp(t); return 1 - (1 - t) ** 3
def seg(t, a, b): return clamp((t - a) / (b - a)) if b > a else (1.0 if t >= b else 0.0)

def keys(t, pts):
    """pts: [(t, v...), ...] smoothstep between keys."""
    if t <= pts[0][0]: return pts[0][1:]
    if t >= pts[-1][0]: return pts[-1][1:]
    for i in range(len(pts) - 1):
        t0, t1 = pts[i][0], pts[i + 1][0]
        if t0 <= t <= t1:
            u = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return tuple(lerp(pts[i][j], pts[i + 1][j], u) for j in range(1, len(pts[i])))
    return pts[-1][1:]

# camera: (t, center_x, center_y, zoom) in world 1920x1080
CAM = [
    (0.00, 960, 540, 1.00), (0.30, 960, 545, 1.02),
    (0.90, 1365, 745, 1.82), (2.30, 1365, 745, 1.84),
    (3.80, 1355, 740, 1.84), (4.35, 1110, 735, 1.34),
    (5.00, 1110, 742, 1.45), (6.15, 1110, 742, 1.45),
    (6.90, 1105, 625, 1.32), (8.00, 1105, 625, 1.32),
]
# cursor world coords
SLIDER_X0, SLIDER_X1, SLIDER_Y = 1095, 1625, 722
PILL = (1215, 902, 1540, 954)          # model pill rect (right edge)
BOLT = (1078, 600)                      # fast-mode bolt in popover
SEND = (1658, 928)
MIC_X_WITH_TEXT = 1590                  # mic slides left when send appears
CURSOR = [
    (0.00, 1160, 872), (0.35, 1385, 928), (0.60, 1240, 830),
    (0.95, SLIDER_X0, SLIDER_Y), (1.25, SLIDER_X0, SLIDER_Y),
    (2.30, SLIDER_X1, SLIDER_Y), (2.95, BOLT[0], BOLT[1]),
    (3.55, BOLT[0], BOLT[1]), (4.20, 610, 862),
    (4.60, 730, 892), (6.10, 870, 902), (6.35, SEND[0], SEND[1]),
    (6.80, 1160, 770), (8.00, 1145, 782),
]
CLICKS = [0.35, 3.28, 6.38]

# avatar crop from the supplied screenshot, with a placeholder fallback
if os.path.exists(os.path.expanduser(AVATAR_PATH)):
    _src = Image.open(os.path.expanduser(AVATAR_PATH)).convert("RGB")
    _av = np.array(_src.crop((285, 55, 435, 205))).astype(int)
else:
    _av = np.full((150, 150, 3), 42, dtype=int)
# remove the grey name-pill overlapping the avatar's bottom edge
_grey = (np.abs(_av[:,:,0]-_av[:,:,1]) < 14) & (np.abs(_av[:,:,1]-_av[:,:,2]) < 14) & (_av[:,:,0] > 34) & (_av[:,:,0] < 96)
_grey[:112, :] = False
_av[_grey] = (5, 5, 6)
_white_text = (_av.min(axis=2) > 165) & ((_av.max(axis=2) - _av.min(axis=2)) < 36)
_white_text[:118, :] = False
_av[_white_text] = (5, 5, 6)
_av[132:, :] = (5, 5, 6)
AVATAR = Image.fromarray(_av.astype(np.uint8)).resize((512, 512), Image.LANCZOS)
_av_cache = {}
def avatar_img(d):
    d = max(8, int(round(d)))
    if d not in _av_cache:
        im = AVATAR.resize((d, d), Image.LANCZOS).convert("RGBA")
        mask = Image.new("L", (d, d), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, d - 1, d - 1], fill=255)
        im.putalpha(mask)
        _av_cache[d] = im
    return _av_cache[d]

# deterministic stars for slider fill
_rng = np.random.default_rng(7)
STARS = [(float(_rng.random()), float(_rng.random()), float(_rng.uniform(1, 2.6))) for _ in range(90)]

class Ctx:
    def __init__(self, t):
        self.t = t
        self.cx, self.cy, self.z = keys(t, CAM)
        self.img = Image.new("RGB", (W * WS, H * WS), (10, 10, 12))
        self.d = ImageDraw.Draw(self.img, "RGBA")
    def X(self, x): return x * WS
    def Y(self, y): return y * WS
    def S(self, s): return s * WS
    def pt(self, x, y): return (self.X(x), self.Y(y))
    def rect(self, box): return [self.X(box[0]), self.Y(box[1]), self.X(box[2]), self.Y(box[3])]
    def rrect(self, box, r, fill=None, outline=None, width=1):
        self.d.rounded_rectangle(self.rect(box), radius=self.S(r), fill=fill,
                                 outline=outline, width=max(1, int(self.S(width))))
    def ellipse(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self.rect(box), fill=fill, outline=outline, width=max(1, int(self.S(width))))
    def line(self, pts, fill, width=2):
        self.d.line([self.pt(x, y) for x, y in pts], fill=fill, width=max(1, int(self.S(width))), joint="curve")
    def text(self, x, y, s, size=28, color=(240,240,242), bold=False, medium=False, anchor="la"):
        f = font(FONT_B if bold else FONT_M if medium else FONT_R, self.S(size))
        self.d.text(self.pt(x, y), s, font=f, fill=color, anchor=anchor)
        return self.text_w(s, size, bold, medium)
    def text_w(self, s, size=28, bold=False, medium=False):
        # fixed world-space metrics, independent of camera zoom, so layout
        # (bubble widths, caret, pills) never shifts while the camera moves
        f = font(FONT_B if bold else FONT_M if medium else FONT_R, size * 4)
        return f.getlength(s) / 4
    def paste_avatar(self, cx, cy, d, alpha=255):
        im = avatar_img(self.S(d))
        if alpha < 255:
            im = im.copy(); im.putalpha(im.getchannel("A").point(lambda a: a * alpha // 255))
        self.img.paste(im, (int(self.X(cx) - im.width / 2), int(self.Y(cy) - im.height / 2)), im)

def mix(c1, c2, t): return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))
def fade(c, bg, a): return mix(bg, c, a)

def bolt_icon(c, cx, cy, s, color):
    pts = [(0.12,-0.5),(-0.28,0.08),(-0.02,0.08),(-0.12,0.5),(0.28,-0.08),(0.02,-0.08)]
    c.d.polygon([c.pt(cx + px * s, cy + py * s) for px, py in pts], fill=color)

def draw_sidebar(c):
    c.rrect((-40, -40, 302, 1120), 0, fill=(19,19,22))
    c.line([(302, 0), (302, 1080)], (38,38,44), 1.5)
    c.paste_avatar(58, 56, 52)
    c.text(96, 34, "Yui Hirasawa", 25, (245,245,247), bold=True)
    c.text(96, 66, "Muse", 19, (150,150,158))
    # new chat
    c.rrect((26, 112, 276, 164), 26, fill=(42,42,48))
    c.text(58, 124, "+", 30, (235,235,238), anchor="ma")
    c.text(151, 125, "Chat baru", 23, (235,235,238), medium=True, anchor="ma")
    chats = [("video generated", True), ("Ide video TikTok", False),
             ("Catatan proyek", False), ("Playlist coding", False), ("Obrolan kemarin", False)]
    y = 196
    for name, sel in chats:
        if sel: c.rrect((18, y - 8, 284, y + 44), 16, fill=(44,44,52))
        # chat bubble glyph
        c.rrect((38, y + 4, 62, y + 24), 7, outline=(190,190,198) if sel else (130,130,140), width=2)
        c.line([(46, y + 24), (46, y + 32), (54, y + 24)], (190,190,198) if sel else (130,130,140), 2)
        c.text(76, y, name, 22, (242,242,245) if sel else (165,165,175), medium=sel)
        y += 62
    # bottom nav glyphs (like mobile bottom bar)
    labels = ["Chat", "Feed", "Ide", "Goal", "Profil"]
    for i, lab in enumerate(labels):
        x = 52 + i * 52
        col = (240,240,244) if i == 0 else (125,125,135)
        if i == 0: c.rrect((x-11, 986, x+11, 1004), 6, outline=col, width=2.2)
        elif i == 1: c.rrect((x-10, 984, x+10, 1006), 3, outline=col, width=2.2)
        elif i == 2:
            c.ellipse((x-9, 983, x+9, 1001), outline=col, width=2.2)
            c.line([(x-4, 1006), (x+4, 1006)], col, 2.2)
        elif i == 3:
            c.rrect((x-10, 984, x+10, 1006), 3, outline=col, width=2.2)
            c.line([(x-5, 995), (x-1, 999), (x+6, 990)], col, 2.2)
        else: c.ellipse((x-10, 984, x+10, 1006), outline=col, width=2.2)

def draw_topbar(c):
    c.text(348, 34, "video generated", 27, (242,242,245), bold=True)
    # call + menu pill like mobile screenshot
    c.rrect((1560, 22, 1792, 88), 33, fill=(36,36,41))
    # phone glyph
    c.d.arc(c.rect((1602, 38, 1636, 72)), start=100, end=340, fill=(240,240,244), width=max(2,int(c.S(3.4))))
    c.ellipse((1600, 40, 1612, 54), fill=(240,240,244))
    c.ellipse((1622, 60, 1636, 72), fill=(240,240,244))
    for i in range(3):
        c.ellipse((1696 + i*26, 49, 1708 + i*26, 61), fill=(240,240,244))

def draw_empty_state(c, alpha):
    if alpha <= 0.01: return
    bg = (10,10,12)
    c.paste_avatar(1110, 318, 168, alpha=int(255 * alpha))
    # name pill
    w = c.text_w("Yui Hirasawa", 34, bold=True) + 64
    c.rrect((1110 - w/2, 420, 1110 + w/2, 486), 33, fill=fade((52,52,58), bg, alpha))
    c.text(1110, 434, "Yui Hirasawa", 34, fade((250,250,252), bg, alpha), bold=True, anchor="ma")
    c.text(1110, 522, "Mau bikin apa hari ini, Nekomaru?", 27, fade((158,158,168), bg, alpha), anchor="ma")

def effort_state(t):
    """returns value 0..1 following cursor drag 1.25-2.30"""
    if t < 1.25: return 0.0
    if t > 2.30: return 1.0
    cx, _ = keys(t, CURSOR)
    return clamp((cx - SLIDER_X0) / (SLIDER_X1 - SLIDER_X0))

def draw_prompt(c, t, typed, sent):
    box = (520, 806, 1700, 978)
    # shadow
    c.rrect((box[0], box[1] + 10, box[2], box[3] + 10), 38, fill=(0,0,0,90))
    c.rrect(box, 38, fill=(33,33,38), outline=(56,56,64), width=1.5)
    if typed:
        c.text(562, 838, typed, 29, (243,243,246))
        if t < 6.3 and int(t * 2) % 2 == 0:
            x = 562 + c.text_w(typed, 29) + 3
            c.line([(x, 842), (x, 874)], (240,240,244), 2.4)
    else:
        c.text(562, 838, "Pesan di video generated", 29, (140,140,150))
        if 4.2 < t < 4.5 and int(t * 2) % 2 == 0:
            c.line([(560, 842), (560, 874)], (240,240,244), 2.4)
    # plus
    c.ellipse((548, 904, 596, 952), fill=(44,44,50))
    c.line([(572, 916), (572, 940)], (235,235,240), 3)
    c.line([(560, 928), (584, 928)], (235,235,240), 3)
    # small tools label
    c.text(618, 915, "Alat", 22, (150,150,160), medium=True)
    # model pill
    val = effort_state(t)
    idx = int(round(val * 5))
    fast = t >= 3.28
    content_w = (34 if fast else 0) + c.text_w("Yui Spark 6.4", 24, medium=True) + 12 + c.text_w(EFFORTS[idx], 24, medium=True)
    pill = (PILL[2] - content_w - 52, PILL[1], PILL[2], PILL[3])
    c.rrect(pill, 26, fill=(46,46,53))
    x = pill[0] + 26
    if fast:
        bolt_icon(c, x + 8, 928, 30, (176,123,255)); x += 34
    x += c.text(x, 914, "Yui Spark 6.4", 24, (238,238,242), medium=True) + 12
    c.text(x, 914, EFFORTS[idx], 24, EFFORT_COLORS[idx], medium=True)
    # send button only exists while there is text; otherwise mic alone at right.
    # It pops in as typing starts and shrinks away after sending, while the
    # mic slides left/right to make room, with clear space between them.
    send_a = ease_out(seg(t, 4.46, 4.70)) * (1 - ease_out(seg(t, 6.44, 6.66)))
    mx = lerp(SEND[0], MIC_X_WITH_TEXT, send_a)
    c.rrect((mx - 7, 908, mx + 7, 936), 7, outline=(220,220,226), width=2.6)
    c.d.arc(c.rect((mx - 14, 918, mx + 14, 946)), start=0, end=180, fill=(220,220,226), width=max(2,int(c.S(2.6))))
    c.line([(mx, 946), (mx, 954)], (220,220,226), 2.6)
    if send_a > 0.01:
        r = 26 * send_a
        c.ellipse((SEND[0]-r, SEND[1]-r, SEND[0]+r, SEND[1]+r), fill=(245,245,248))
        s = send_a
        c.line([(SEND[0], SEND[1]+13*s), (SEND[0], SEND[1]-13*s)], (18,18,22), 4*s)
        c.line([(SEND[0]-10*s, SEND[1]-3*s), (SEND[0], SEND[1]-14*s), (SEND[0]+10*s, SEND[1]-3*s)], (18,18,22), 4*s)

def draw_popover(c, t):
    a_in = ease_out(seg(t, 0.42, 0.82))
    a_out = 1 - ease_out(seg(t, 3.72, 4.02))
    a = min(a_in, a_out)
    if a <= 0.01: return
    scale = lerp(0.86, 1.0, a_in) * lerp(1.0, 0.94, 1 - a_out)
    # anchor bottom-center of popover
    ax, ay = 1360, 798
    def tr(x, y): return (ax + (x - ax) * scale, ay + (y - ay) * scale)
    bg = (10,10,12)
    box = (1018, 548, 1702, 798)
    b = [tr(box[0], box[1]), tr(box[2], box[3])]
    c.rrect((b[0][0], b[0][1] + 12, b[1][0], b[1][1] + 12), 34 * scale, fill=(0,0,0,int(110*a)))
    c.rrect((b[0][0], b[0][1], b[1][0], b[1][1]), 34 * scale,
            fill=fade((30,30,35), bg, a), outline=fade((62,62,72), bg, a), width=1.5)
    val = effort_state(t); idx = int(round(val * 5))
    fast = t >= 3.28
    # bolt button
    bx, by = tr(*BOLT)
    if fast:
        bb = [tr(BOLT[0]-30, BOLT[1]-30), tr(BOLT[0]+30, BOLT[1]+30)]
        c.rrect((bb[0][0], bb[0][1], bb[1][0], bb[1][1]), 16*scale, fill=fade((74,52,120), bg, a))
    bolt_icon(c, bx, by, 44 * scale, fade((190,140,255) if fast else (205,205,212), bg, a))
    # reset icon
    rx, ry = tr(1642, 600)
    c.d.arc(c.rect((rx-16*scale, ry-16*scale, rx+16*scale, ry+16*scale)), start=40, end=330,
            fill=fade((200,200,208), bg, a), width=max(2,int(c.S(3*scale))))
    c.d.polygon([c.pt(rx+10*scale, ry-20*scale), c.pt(rx+22*scale, ry-8*scale), c.pt(rx+4*scale, ry-6*scale)],
                fill=fade((200,200,208), bg, a))
    # effort label + model row
    lx, ly = tr(1360, 566)
    c.text(lx, ly, EFFORTS[idx], 42 * scale, fade(EFFORT_COLORS[idx], bg, a), bold=True, anchor="ma")
    mx, my = tr(1360, 626)
    c.text(mx, my, "Yui Spark 6.4  ›", 27 * scale, fade((175,175,185), bg, a), medium=True, anchor="ma")
    # slider track
    tx0, ty = tr(SLIDER_X0 - 34, SLIDER_Y)
    tx1, _ = tr(SLIDER_X1 + 34, SLIDER_Y)
    hh = 46 * scale
    c.rrect((tx0, ty - hh/2, tx1, ty + hh/2), hh/2, fill=fade((52,52,60), bg, a))
    knob_x = lerp(SLIDER_X0, SLIDER_X1, val)
    kx, _ = tr(knob_x, SLIDER_Y)
    if val > 0.005:
        # gradient fill blue -> purple with stars, clipped to rounded track
        fw = max(2, int(c.X(kx) - c.X(tx0))); fh = max(2, int(c.S(hh)))
        grad = np.zeros((fh, fw, 3), dtype=np.uint8)
        for i in range(fw):
            u = i / max(1, fw - 1)
            col = mix((52,84,255), (168,85,247), u)
            grad[:, i] = fade(col, bg, a)
        gim = Image.fromarray(grad, "RGB").convert("RGBA")
        mask = Image.new("L", (fw, fh), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, fw-1, fh-1], radius=fh//2, fill=255)
        gim.putalpha(mask)
        c.img.paste(gim, (int(c.X(tx0)), int(c.Y(ty - hh/2))), gim)
        c.d = ImageDraw.Draw(c.img, "RGBA")
        for sx, sy, sr in STARS:
            px = tx0 + sx * (kx - tx0); py = ty - hh/2 + 6 + sy * (hh - 12)
            if px < kx - 6:
                c.ellipse((px-sr, py-sr, px+sr, py+sr), fill=(255,255,255,int(200*a)))
    # stop dots
    for i in range(6):
        dx, _ = tr(lerp(SLIDER_X0, SLIDER_X1, i/5), SLIDER_Y)
        if i/5 > val + 0.02:
            c.ellipse((dx-4, ty-4, dx+4, ty+4), fill=fade((120,120,132), bg, a))
    # knob
    grab = 1.12 if 1.2 < t < 2.35 else 1.0
    kr = 31 * scale * grab
    c.ellipse((kx-kr, ty-kr+3, kx+kr, ty+kr+3), fill=(0,0,0,int(90*a)))
    c.ellipse((kx-kr, ty-kr, kx+kr, ty+kr), fill=fade((250,250,252), bg, a))
    # fast-mode tooltip
    ta = ease_out(seg(t, 2.88, 3.08)) * (1 - ease_out(seg(t, 3.72, 3.95)))
    if ta > 0.01:
        txx, tyy = tr(1092, 492)
        c.rrect((txx-118, tyy-26, txx+118, tyy+26), 14, fill=fade((44,44,52), bg, ta))
        c.text(txx-100, tyy-15, "Mode cepat", 23, fade((235,235,240), bg, ta), medium=True)
        bw = 62
        c.rrect((txx+42, tyy-17, txx+42+bw, tyy+17), 9,
                fill=fade((124,58,237) if fast else (70,70,80), bg, ta))
        c.text(txx+42+bw/2, tyy-14, "1.5×", 22, fade((255,255,255), bg, ta), bold=True, anchor="ma")

def wrap2(c, s, size, maxw):
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if c.text_w(trial, size) <= maxw or not cur: cur = trial
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def draw_messages(c, t):
    a = ease_out(seg(t, 6.42, 6.72))
    if a <= 0.01: return
    rise = (1 - a) * 26
    lines = wrap2(c, PROMPT, 29, 760)
    bw = max(c.text_w(l, 29) for l in lines) + 52
    bh = len(lines) * 42 + 34
    x1, y1 = 1700, 452 + rise
    x0, y0 = x1 - bw, y1 - bh
    bg = (10,10,12)
    c.rrect((x0, y0, x1, y1), 30, fill=fade((47,74,103), bg, a))
    for i, l in enumerate(lines):
        c.text(x0 + 26, y0 + 18 + i * 42, l, 29, fade((245,248,252), bg, a))
    # Yui output, streamed
    oa = ease_out(seg(t, 6.78, 6.95))
    if oa > 0.01:
        c.paste_avatar(564, 524, 44, alpha=int(255*oa))
        n = int(round(seg(t, 6.85, 7.30) * len(OUTPUT)))
        c.text(600, 510, OUTPUT[:n], 27, fade((245,245,248), bg, oa), medium=True)
    # Membuka blender: serious monochrome tool card, dark-mode native.
    # No brand colors here; color stays reserved for the effort slider.
    ba = ease_out(seg(t, 7.32, 7.60))
    if ba > 0.01:
        bx0, by0 = 600, 562 + (1 - ba) * 10
        bw2, bh2 = 448, 92
        c.rrect((bx0, by0 + 8, bx0 + bw2, by0 + bh2 + 8), 18, fill=(0, 0, 0, int(90 * ba)))
        c.rrect((bx0, by0, bx0 + bw2, by0 + bh2), 18, fill=fade((23,23,27), bg, ba),
                outline=fade((52,52,60), bg, ba), width=1.4)
        # icon tile with a plain 3D-cube outline
        ix, iy = bx0 + 18, by0 + 16
        c.rrect((ix, iy, ix + 46, iy + 46), 12, fill=fade((34,34,40), bg, ba),
                outline=fade((58,58,66), bg, ba), width=1.2)
        cx, cy, s = ix + 23, iy + 23, 13
        top = [(cx, cy - s), (cx + s, cy - s/2), (cx, cy), (cx - s, cy - s/2)]
        left = [(cx - s, cy - s/2), (cx, cy), (cx, cy + s), (cx - s, cy + s/2)]
        right = [(cx, cy), (cx + s, cy - s/2), (cx + s, cy + s/2), (cx, cy + s)]
        for poly in (top, left, right):
            c.d.polygon([c.pt(px, py) for px, py in poly],
                        outline=fade((205,205,214), bg, ba), width=max(2, int(c.S(2.0))))
        c.text(bx0 + 82, by0 + 16, "Membuka blender", 25,
               fade((240,240,244), bg, ba), medium=True)
        c.text(bx0 + 82, by0 + 48, "Menyiapkan workspace 3D", 18,
               fade((145,145,155), bg, ba))
        # quiet grey spinner
        sx, sy = bx0 + bw2 - 38, by0 + 39
        start = (t * 240) % 360
        c.d.arc(c.rect((sx - 12, sy - 12, sx + 12, sy + 12)), start=start, end=start + 250,
                fill=fade((175,175,186), bg, ba), width=max(2, int(c.S(3.0))))
        # thin monochrome progress line along the card's bottom edge
        prog = ease_out(seg(t, 7.40, 8.00)) * 0.68
        px0, px1, py = bx0 + 18, bx0 + bw2 - 18, by0 + bh2 - 10
        c.line([(px0, py), (px1, py)], fade((44,44,52), bg, ba), 3)
        if prog > 0.01:
            c.line([(px0, py), (px0 + (px1 - px0) * prog, py)],
                   fade((200,200,210), bg, ba), 3)

def draw_cursor(c, t):
    x, y = keys(t, CURSOR)
    # tiny hand tremor while idle/dragging
    x += math.sin(t * 3.1) * 0.5; y += math.cos(t * 2.7) * 0.4
    for ct in CLICKS:
        u = seg(t, ct, ct + 0.38)
        if 0 < u < 1:
            r = lerp(8, 44, ease_out(u))
            c.ellipse((x-r, y-r, x+r, y+r), outline=(255,255,255,int(150*(1-u))), width=2.4)
    press = 0.88 if any(0 <= t - ct < 0.12 for ct in CLICKS) else 1.0
    s = 34 * press
    pts = [(0,0),(0,0.92),(0.26,0.70),(0.42,1.02),(0.58,0.95),(0.42,0.64),(0.72,0.64)]
    poly = [c.pt(x + px*s, y + py*s) for px, py in pts]
    shadow = [(px + c.S(3), py + c.S(4)) for px, py in poly]
    c.d.polygon(shadow, fill=(0,0,0,120))
    c.d.polygon(poly, fill=(252,252,254), outline=(15,15,18), width=max(2,int(c.S(2.2))))

# typing with per-char weights (comma pause, spaces fast)
def typed_text(t):
    if t < 4.45: return ""
    if t >= 6.15: return PROMPT
    weights = []
    for ch in PROMPT:
        weights.append(2.6 if ch == "," else 0.55 if ch == " " else 1.0)
    total = sum(weights); target = seg(t, 4.45, 6.15) * total
    acc, n = 0.0, 0
    for w in weights:
        acc += w
        if acc <= target: n += 1
        else: break
    return PROMPT[:n]

def frame(t):
    c = Ctx(t)
    # subtle vertical gradient bg
    grad = np.linspace(16, 8, H * WS, dtype=np.uint8)
    bgimg = np.repeat(grad[:, None, None], W * WS, axis=1).repeat(3, axis=2)
    c.img = Image.fromarray(bgimg, "RGB"); c.d = ImageDraw.Draw(c.img, "RGBA")
    draw_sidebar(c)
    draw_topbar(c)
    sent = t >= 6.42
    empty_a = 1 - ease_out(seg(t, 6.35, 6.65))
    draw_empty_state(c, empty_a)
    draw_messages(c, t)
    draw_prompt(c, t, "" if sent else typed_text(t), sent)
    draw_popover(c, t)
    draw_cursor(c, t)
    # camera as one smooth affine transform of the fixed world render
    a = WS / c.z
    coeffs = (a, 0, WS * (c.cx - (W / 2) / c.z),
              0, a, WS * (c.cy - (H / 2) / c.z))
    return c.img.transform((W, H), Image.AFFINE, coeffs, resample=Image.BICUBIC)

def make_audio(path):
    sr = 48000; n = int(DUR * sr)
    audio = np.zeros(n, dtype=np.float64)
    tt = np.arange(n) / sr
    # soft original pad: Am - F - C - G, low volume
    chords = [(220,261.63,329.63),(174.61,220,261.63),(130.81,196,261.63),(196,246.94,293.66)]
    for i, chord in enumerate(chords):
        a, b = i * 2.0, min(DUR, (i + 1) * 2.0)
        m = (tt >= a) & (tt < b)
        env = np.sin(np.pi * (tt[m] - a) / (b - a)) ** 1.5
        for f in chord:
            audio[m] += 0.028 * env * np.sin(2*np.pi*f*tt[m])
            audio[m] += 0.010 * env * np.sin(2*np.pi*f*2*tt[m])
    def blip(at, freq, dur=0.07, vol=0.16):
        i0 = int(at * sr); m = int(dur * sr)
        if i0 + m > n: m = n - i0
        env = np.exp(-np.arange(m) / (sr * 0.018))
        audio[i0:i0+m] += vol * env * np.sin(2*np.pi*freq*np.arange(m)/sr)
    for ct in CLICKS: blip(ct, 1150, 0.06, 0.13)
    # typing ticks
    rng = np.random.default_rng(3)
    tcur = 4.45
    while tcur < 6.15:
        blip(tcur, float(rng.uniform(1500, 2100)), 0.035, 0.045)
        tcur += float(rng.uniform(0.045, 0.085))
    blip(6.42, 880, 0.12, 0.12); blip(6.54, 1320, 0.14, 0.10)   # send pop
    blip(7.36, 660, 0.16, 0.12); blip(7.48, 990, 0.20, 0.10)    # bubble pop
    # slider sweep shimmer
    m = (tt >= 1.25) & (tt <= 2.30)
    audio[m] += 0.012 * np.sin(2*np.pi*(500 + 900*(tt[m]-1.25)/1.05)*tt[m]) * np.sin(np.pi*(tt[m]-1.25)/1.05)
    audio = np.clip(audio, -0.92, 0.92)
    pcm = (audio * 32767).astype(np.int16)
    stereo = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())

def main():
    if "--stills" in sys.argv:
        os.makedirs(os.path.join(OUT_DIR, "stills"), exist_ok=True)
        for t in [0.0, 0.7, 1.6, 2.3, 3.4, 4.8, 5.6, 6.6, 7.7]:
            frame(t).save(os.path.join(OUT_DIR, "stills", f"t{t:.1f}.png"))
        print("stills done"); return
    wav = os.path.join(OUT_DIR, "audio.wav"); make_audio(wav)
    out = os.path.join(OUT_DIR, "ui-motion-recreation.mp4")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    for i in range(total):
        proc.stdin.write(frame(i / FPS).tobytes())
        if i % 30 == 0: print(f"frame {i}/{total}", flush=True)
    proc.stdin.close(); proc.wait()
    print("done", out, proc.returncode)

if __name__ == "__main__":
    main()
