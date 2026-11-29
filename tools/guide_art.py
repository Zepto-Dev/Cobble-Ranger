"""Draws the Ranger Guide's page illustrations, one per page, at a higher resolution than their 96x56 GUI footprint.

Every picture is laid out in 96x56 "GUI units" and rendered by a Pen in one of these styles:
  pixel    crisp pixel art at 2x (192x112), cel shading with dithered bands, 1 px outlines
  cartoon  smooth anti-aliased cartoon at 4x (384x224), gradients, bold outlines, glows
  soft     smooth painted look at 4x (384x224), gradients, thin edges, soft shadows

Run from the repository root:
  python3 tools/guide_art.py               writes the CHOSEN style to textures/gui/guide/<page>.png
  python3 tools/guide_art.py previews DIR  renders every style plus comparison sheets into DIR
The screen (client/RangerBrowserScreen) reads the texture size from ART_SCALE there; keep it equal to the
chosen style's scale.
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

OUT = "src/main/resources/assets/cobblemonranger/textures/gui/guide"
W, H = 96, 56
STYLES = {"pixel": 2, "cartoon": 4, "soft": 4}
CHOSEN = "pixel"
BOLD_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def rgb(value, a=255):
    return ((value >> 16) & 255, (value >> 8) & 255, value & 255, a)


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(4))


def darker(c, f=0.6):
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f), c[3])


NAVY, CELL, CELL_HI, INSET = rgb(0x101820), rgb(0x1C2A36), rgb(0x29404F), rgb(0x0B1118)
ACCENT, ACCENT_LIGHT, ACCENT_DARK = rgb(0x5BC0EB), rgb(0xA8F0FF), rgb(0x2F7FA3)
GOLD, GOLD_LIGHT, GOLD_DARK = rgb(0xFFC94A), rgb(0xFFE89A), rgb(0xC98A1E)
WHITE, DIM = rgb(0xF2F6F8), rgb(0x6A7C8C)
RED, RED_LIGHT, RED_DARK = rgb(0xE03A30), rgb(0xFF7B63), rgb(0x8E2229)
OUTLINE = rgb(0x1A1C2C)
FIRE, FIRE_LIGHT, FIRE_CORE = rgb(0xF08030), rgb(0xFFD23F), rgb(0xFFF6C8)
PINK = rgb(0xFF7FA8)
SKIN, SKIN_DARK = rgb(0xF0C29A), rgb(0xC8906A)

# Ramps run light -> dark.
YELLOW_R = [rgb(0xFFF0A0), rgb(0xF7D25A), rgb(0xE9AE3A), rgb(0xB97A26)]
PURPLE_R = [rgb(0xD2BCFF), rgb(0xA684EE), rgb(0x7D5BCF), rgb(0x553A9C)]
GREEN_R = [rgb(0xC8F59A), rgb(0x8ED566), rgb(0x5FA846), rgb(0x3D7432)]
ORANGE_R = [rgb(0xFFC48A), rgb(0xF58E42), rgb(0xD0652A), rgb(0x8F401E)]
RED_R = [rgb(0xFF9A82), rgb(0xEC4E3E), rgb(0xC43328), rgb(0x861E22)]
BLUE_R = [rgb(0xD8FAFF), rgb(0x8FDDF7), rgb(0x5BC0EB), rgb(0x2F7FA3)]
STONE_R = [rgb(0xD2D2DA), rgb(0xA6A6B0), rgb(0x7E7E8A), rgb(0x55555F)]
METAL_R = [rgb(0xE6EAF0), rgb(0xBCC3CF), rgb(0x8F98A8), rgb(0x5F6778)]
LEAF_R = [rgb(0x9BE07A), rgb(0x5DAE48), rgb(0x3E8E3A), rgb(0x285E26)]
GRASS_R = [rgb(0x8FD06A), rgb(0x74BB55), rgb(0x5FA646), rgb(0x4B8C39)]
SKY_R = [rgb(0x5EB4EE), rgb(0x8FD0F7), rgb(0xC8ECFF)]
NIGHT_R = [rgb(0x0B1230), rgb(0x16224A), rgb(0x24386A)]
PANEL_R = [rgb(0x22344A), rgb(0x1C2A36), rgb(0x131D27)]
VILLAGER_R = [rgb(0xD9A68A), rgb(0xBD8B72), rgb(0x9C6E58), rgb(0x7A5242)]

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


GLYPHS = {
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "x": [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
}


class Pen:
    """Draws in 96x56 GUI units onto a canvas `scale` texels per unit (supersampled for the smooth styles)."""

    def __init__(self, style):
        self.style = style
        self.S = STYLES[style]
        self.SS = 1 if style == "pixel" else 4
        self.R = self.S * self.SS
        self.size = (W * self.R, H * self.R)
        self.img = Image.new("RGBA", self.size, NAVY)
        self.pixel = style == "pixel"
        self.dither = 0.45
        # Outline thickness in canvas pixels.
        self.ow = {"pixel": 1, "cartoon": 2 * self.SS, "soft": self.SS}[style]

    # -- coordinates
    def P(self, x, y):
        return (x * self.R, y * self.R)

    def box(self, x0, y0, x1, y1):
        a, b = x0 * self.R, y0 * self.R
        return [a, b, max(a, x1 * self.R - 1), max(b, y1 * self.R - 1)]

    def u(self, n):
        """A length in GUI units as canvas pixels, at least one."""
        return max(1, int(round(n * self.R)))

    # -- masks (canvas-sized "L" images)
    def _mask(self):
        m = Image.new("L", self.size, 0)
        return m, ImageDraw.Draw(m)

    def ell(self, cx, cy, rx, ry=None):
        ry = rx if ry is None else ry
        m, d = self._mask()
        d.ellipse(self.box(cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
        return m

    def rect(self, x0, y0, x1, y1, r=0):
        m, d = self._mask()
        if r:
            d.rounded_rectangle(self.box(x0, y0, x1, y1), radius=r * self.R, fill=255)
        else:
            d.rectangle(self.box(x0, y0, x1, y1), fill=255)
        return m

    def poly(self, pts):
        m, d = self._mask()
        d.polygon([self.P(*p) for p in pts], fill=255)
        return m

    def stroke(self, pts, w):
        m, d = self._mask()
        pw = self.u(w)
        d.line([self.P(*p) for p in pts], fill=255, width=pw)
        if pw > 2:
            for p in pts:
                x, y = self.P(*p)
                d.ellipse([x - pw / 2, y - pw / 2, x + pw / 2, y + pw / 2], fill=255)
        return m

    def arc(self, cx, cy, rx, ry, w, a0=0, a1=360):
        pts = [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
               for a in np.linspace(a0, a1, max(8, int(abs(a1 - a0) / 4)))]
        return self.stroke(pts, w)

    @staticmethod
    def union(*ms):
        out = ms[0]
        for m in ms[1:]:
            out = ImageChops.lighter(out, m)
        return out

    @staticmethod
    def minus(a, b):
        return ImageChops.subtract(a, b)

    @staticmethod
    def inter(a, b):
        return ImageChops.multiply(a, b)

    def dilate(self, m, k):
        bbox = m.getbbox()
        if not bbox or k <= 0:
            return m
        x0, y0 = max(0, bbox[0] - k - 2), max(0, bbox[1] - k - 2)
        x1, y1 = min(self.size[0], bbox[2] + k + 2), min(self.size[1], bbox[3] + k + 2)
        part = m.crop((x0, y0, x1, y1))
        for i in range(k):
            part = part.filter(ImageFilter.MaxFilter(3))
        out = Image.new("L", self.size, 0)
        out.paste(part, (x0, y0))
        return out

    # -- colour
    def _colors(self, ramp, grad, bbox):
        x0, y0, x1, y1 = bbox
        h, w = y1 - y0, x1 - x0
        ramp = [c if len(c) == 4 else c + (255,) for c in ramp]
        if grad is None or len(ramp) == 1:
            return Image.new("RGBA", (w, h), ramp[0])
        ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        gx, gy = (xs + 0.5) / self.R, (ys + 0.5) / self.R
        kind = grad[0]
        if kind == "v":
            t = (gy - grad[1]) / (grad[2] - grad[1])
        elif kind == "h":
            t = (gx - grad[1]) / (grad[2] - grad[1])
        elif kind == "r":
            t = np.hypot(gx - grad[1], gy - grad[2]) / grad[3]
        else:
            raise ValueError(kind)
        t = np.clip(t, 0, 1)
        n = len(ramp)
        arr = np.array(ramp, dtype=np.float32)
        if self.pixel:
            d = BAYER[(ys.astype(int) % 4), (xs.astype(int) % 4)]
            idx = np.clip(np.floor(t * n + (d - 0.5) * self.dither), 0, n - 1).astype(int)
            out = arr[idx]
        else:
            f = t * (n - 1)
            i0 = np.clip(np.floor(f).astype(int), 0, n - 2)
            frac = (f - i0)[..., None]
            out = arr[i0] * (1 - frac) + arr[i0 + 1] * frac
        return Image.fromarray(out.astype(np.uint8), "RGBA")

    def paint(self, m, ramp, grad=None, outline=OUTLINE, ow=None):
        """Fills mask m with a colour ramp (gradient `grad`), outlined unless outline is None."""
        if isinstance(ramp, tuple):
            ramp = [ramp]
        if outline is not None:
            if self.style == "soft" and outline == OUTLINE:
                outline = darker(ramp[-1], 0.55)
            k = self.ow if ow is None else ow
            o = self.dilate(m, k)
            self.img.paste(Image.new("RGBA", self.size, outline), (0, 0), o)
        bbox = m.getbbox()
        if not bbox:
            return
        col = self._colors(ramp, grad, bbox)
        self.img.paste(col, bbox[:2], m.crop(bbox))

    def tint(self, m, color, alpha):
        """Lays a translucent colour over mask m (shadows, light)."""
        if self.pixel:
            # Pixel art keeps hard edges: a flat translucent colour on a hard-edged mask.
            m = m.point(lambda v: 255 if v > 127 else 0)
        layer = Image.new("RGBA", self.size, color[:3] + (0,))
        layer.putalpha(m.point(lambda v: int(v * alpha)))
        self.img.alpha_composite(layer)

    def shadow(self, cx, cy, rx, ry, alpha=0.35):
        m = self.ell(cx, cy, rx, ry)
        if not self.pixel:
            m = m.filter(ImageFilter.GaussianBlur(ry * self.R * (0.6 if self.style == "soft" else 0.3)))
        self.tint(m, OUTLINE, alpha)

    def glow(self, m, color, radius, strength=0.8):
        if self.pixel:
            k = max(1, self.u(radius * 0.6))
            self.tint(self.minus(self.dilate(m, k), m), color, 0.3 * strength)
            self.tint(self.minus(self.dilate(m, max(1, k // 2)), m), color, 0.35 * strength)
            return
        blurred = m.filter(ImageFilter.GaussianBlur(radius * self.R / 2))
        layer = Image.new("RGBA", self.size, color[:3] + (0,))
        layer.putalpha(blurred.point(lambda v: min(255, int(v * strength * 1.6))))
        self.img.alpha_composite(layer)

    def line(self, pts, color, w=1.0, outline=None):
        self.paint(self.stroke(pts, w), color, outline=outline)

    def text(self, x, y, s, color, size=8):
        if self.pixel:
            # A Minecraft-like 5x7 pixel font, one font pixel per GUI unit, like the game's own GUI text.
            m = Image.new("L", self.size, 0)
            d = ImageDraw.Draw(m)
            cx = x
            for ch in s:
                rows = GLYPHS[ch]
                for gy, row in enumerate(rows):
                    for gx, c in enumerate(row):
                        if c == "#":
                            d.rectangle(self.box(cx + gx, y + gy, cx + gx + 1, y + gy + 1), fill=255)
                cx += len(rows[0]) + 1
        else:
            font = ImageFont.truetype(BOLD_FONT, int(size * self.R))
            m, d = self._mask()
            d.text(self.P(x, y), s, font=font, fill=255)
        self.paint(m, color, outline=None)

    def texture(self, img, x, y, scale=1.0):
        """Pastes a game texture (pixel art) at GUI position (x, y), one texel per GUI unit times scale."""
        k = self.R * scale
        big = img.resize((int(img.width * k), int(img.height * k)), Image.NEAREST)
        self.img.alpha_composite(big, (int(x * self.R), int(y * self.R)))

    def finish(self):
        img = self.img
        if self.SS > 1:
            img = img.resize((W * self.S, H * self.S), Image.LANCZOS)
        if self.style == "soft":
            # Painted light: bloom on the bright parts, warm wash, gentle vignette.
            a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
            bright = np.clip((a - 0.55) / 0.45, 0, 1)
            bloom = np.asarray(Image.fromarray((bright * 255).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(6))).astype(np.float32) / 255
            a = 1 - (1 - a) * (1 - bloom * 0.45)
            a = a * np.array([1.03, 1.0, 0.95])
            ys, xs = np.mgrid[0:a.shape[0], 0:a.shape[1]]
            v = np.hypot((xs / a.shape[1] - 0.5) * 1.2, (ys / a.shape[0] - 0.5) * 1.4)
            a = a * (1 - np.clip(v - 0.35, 0, 1) * 0.55)[..., None]
            img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")
        return img


# ------------------------------------------------------------------ shared pieces

def rng(seed):
    return random.Random(seed)


def bg(p, m, ramp, grad):
    """Large background gradients dither less, so pixel art bands instead of turning to noise."""
    old, p.dither = p.dither, 0.2
    p.paint(m, ramp, grad, outline=None)
    p.dither = old


def panel(p):
    """The Browser's navy screen: soft gradient, faint grid and corner glow."""
    bg(p, p.rect(0, 0, W, H), PANEL_R, ("r", W * 0.3, H * 0.2, W * 0.9))
    for x in range(4, W, 6):
        for y in range(4, H, 6):
            p.paint(p.rect(x, y, x + 0.5, y + 0.5), rgb(0x2A3D50), outline=None)


def sky(p, top=0, bottom=H, ramp=SKY_R):
    bg(p, p.rect(0, top, W, bottom), ramp, ("v", top, bottom))


def clouds(p, spots):
    for cx, cy, s in spots:
        m = p.union(p.ell(cx, cy, 5 * s, 2.4 * s), p.ell(cx - 3 * s, cy + 0.8 * s, 3 * s, 1.8 * s),
                    p.ell(cx + 3.5 * s, cy + 0.8 * s, 3.2 * s, 1.6 * s), p.ell(cx + 0.5 * s, cy - 1.5 * s, 3 * s, 2 * s))
        p.paint(m, [WHITE, rgb(0xDCEAF5)], ("v", cy - 3 * s, cy + 3 * s), outline=None)


def hills(p, y, color_far=rgb(0x7DBF66), color_near=rgb(0x63A852)):
    p.paint(p.union(p.ell(18, y + 6, 30, 10), p.ell(70, y + 8, 36, 11)), color_far, outline=None)
    p.paint(p.union(p.ell(44, y + 10, 40, 9), p.ell(96, y + 9, 20, 8)), color_near, outline=None)


def meadow(p, top, seed=1, flowers=True):
    """Side-view ground: a grass band with blades poking up along the top edge."""
    r = rng(seed)
    bg(p, p.rect(0, top, W, H), GRASS_R, ("v", top, H + 4))
    p.paint(p.rect(0, top, W, top + 1), GRASS_R[0], outline=None)
    for x in np.arange(0, W, 1.6):
        h = r.uniform(1.0, 2.6)
        lean = r.uniform(-0.8, 0.8)
        p.line([(x, top + 0.8), (x + lean, top - h)], GRASS_R[r.randint(0, 1)], 0.6)
    for _ in range(26):
        x, y = r.uniform(0, W), r.uniform(top + 3, H)
        p.line([(x, y), (x - 0.6, y - 1.5)], GRASS_R[3], 0.5)
        p.line([(x + 0.6, y), (x + 1.2, y - 1.4)], GRASS_R[0], 0.5)
    if flowers:
        for _ in range(7):
            x, y = r.uniform(2, W - 2), r.uniform(top + 4, H - 2)
            c = r.choice([WHITE, GOLD, PINK])
            p.paint(p.ell(x, y, 0.8), c, outline=None)


def lawn(p, ramp=GRASS_R, seed=2, flowers=True):
    """Top-down grass for the capture arena pictures."""
    r = rng(seed)
    bg(p, p.rect(0, 0, W, H), ramp, ("r", W * 0.5, H * 0.45, W * 0.75))
    for _ in range(9):
        x, y = r.uniform(0, W), r.uniform(0, H)
        p.paint(p.ell(x, y, r.uniform(6, 12), r.uniform(3, 6)), ramp[0], outline=None) if r.random() < 0.5 else None
    for _ in range(90):
        x, y = r.uniform(0, W), r.uniform(0, H)
        c = ramp[3] if r.random() < 0.6 else ramp[0]
        p.line([(x, y), (x - 0.5, y - 1.3)], c, 0.5)
        p.line([(x + 0.7, y), (x + 1.1, y - 1.1)], c, 0.5)
    if flowers:
        for _ in range(6):
            x, y = r.uniform(2, W - 2), r.uniform(2, H - 2)
            c = r.choice([WHITE, GOLD, PINK])
            for a in range(0, 360, 90):
                p.paint(p.ell(x + 0.8 * math.cos(math.radians(a)), y + 0.8 * math.sin(math.radians(a)), 0.55), c,
                        outline=None)
            p.paint(p.ell(x, y, 0.45), GOLD_DARK, outline=None)


def sparkle(p, x, y, size=2.5, color=WHITE, glow=ACCENT_LIGHT):
    pts = []
    for k in range(8):
        a = math.radians(k * 45 - 90)
        rr = size if k % 2 == 0 else size * 0.28
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    m = p.poly(pts)
    if glow:
        p.glow(m, glow, size * 0.6, 0.6)
    p.paint(m, color, outline=None)


def heart(p, x, y, s=2.2, color=PINK):
    m = p.union(p.ell(x - s * 0.5, y - s * 0.25, s * 0.55), p.ell(x + s * 0.5, y - s * 0.25, s * 0.55),
                p.poly([(x - s * 1.02, y - 0.05 * s), (x + s * 1.02, y - 0.05 * s), (x, y + s * 1.05)]))
    p.paint(m, [rgb(0xFFC2D6), color, rgb(0xD94C7E)], ("r", x - s * 0.5, y - s * 0.5, s * 1.8))
    p.paint(p.ell(x - s * 0.55, y - s * 0.35, s * 0.2), WHITE, outline=None)


def critter(p, cx, cy, r, ramp=YELLOW_R, facing=1, shadow=True):
    """The guide's original round critter with dark ear tips: the stand-in Pokémon of every picture."""
    if shadow:
        p.shadow(cx, cy + r * 0.92, r * 0.95, r * 0.26)
    for fx in (-0.45, 0.45):
        p.paint(p.ell(cx + fx * r, cy + r * 0.8, r * 0.3, r * 0.2), ramp[2:], ("v", cy + r * 0.7, cy + r))
    for side in (-1, 1):
        ex, ey = cx + side * r * 0.58, cy - r * 0.72
        p.paint(p.ell(ex, ey, r * 0.3, r * 0.34), ramp[:3], ("v", ey - r * 0.35, ey + r * 0.3))
        p.paint(p.ell(ex, ey + r * 0.04, r * 0.15, r * 0.18), PINK if ramp is YELLOW_R else ramp[3], outline=None)
    tuft = p.poly([(cx - r * 0.25, cy - r * 0.8), (cx - r * 0.1, cy - r * 1.22), (cx + r * 0.05, cy - r * 0.92),
                   (cx + r * 0.32, cy - r * 1.15), (cx + r * 0.3, cy - r * 0.78)])
    p.paint(tuft, ramp[:2], ("v", cy - r * 1.2, cy - r * 0.8))
    body = p.ell(cx, cy, r, r * 0.88)
    p.paint(body, ramp, ("r", cx - r * 0.38, cy - r * 0.42, r * 1.75))
    p.paint(p.inter(body, p.ell(cx + facing * r * 0.2, cy + r * 0.45, r * 0.55, r * 0.38)),
            mix(ramp[0], WHITE, 0.35), outline=None)
    for ex in (0.12, 0.58):
        x = cx + facing * r * ex
        p.paint(p.ell(x, cy - r * 0.12, r * 0.11, r * 0.17), OUTLINE, outline=None)
        p.paint(p.ell(x - r * 0.03, cy - r * 0.19, r * 0.045), WHITE, outline=None)
    for bx in (-0.12, 0.84):
        p.tint(p.ell(cx + facing * r * bx, cy + r * 0.14, r * 0.13, r * 0.08), PINK, 0.6)
    mx = cx + facing * r * 0.35
    p.paint(p.arc(mx, cy + r * 0.05, r * 0.1, r * 0.08, max(0.35, r * 0.06), 20, 160), RED_DARK, outline=None)
    p.paint(p.ell(cx - r * 0.45, cy - r * 0.5, r * 0.18, r * 0.1), mix(ramp[0], WHITE, 0.6), outline=None)


def styler(p, x, y, s=1.0, color=RED_R):
    """The slim red handheld styler, front view, top-left corner (x, y), 13x22 units at s=1."""
    def X(v):
        return x + v * s

    def Y(v):
        return y + v * s
    p.paint(p.stroke([(X(10.5), Y(2)), (X(11.5), Y(-3))], 0.9 * s), METAL_R[1:])
    p.paint(p.ell(X(11.6), Y(-3.4), 1.1 * s), [GOLD_LIGHT, GOLD, GOLD_DARK], ("r", X(11.2), Y(-3.8), 1.8 * s))
    body = p.rect(X(0), Y(0), X(13), Y(22), 2.6 * s)
    p.paint(body, color, ("h", X(-1), X(14)))
    p.paint(p.inter(body, p.rect(X(1), Y(1), X(2.2), Y(20))), mix(color[0], WHITE, 0.3), outline=None)
    p.paint(p.rect(X(2.5), Y(2.5), X(10.5), Y(11), 1 * s), OUTLINE, outline=None)
    scr = p.rect(X(3.3), Y(3.3), X(9.7), Y(10.2), 0.5 * s)
    p.paint(scr, BLUE_R, ("v", Y(3.3), Y(10.5)), outline=None)
    p.paint(p.inter(scr, p.poly([(X(3), Y(7)), (X(7), Y(3)), (X(8.5), Y(3)), (X(3), Y(8.5))])),
            mix(BLUE_R[0], WHITE, 0.6), outline=None)
    p.paint(p.ell(X(6.5), Y(14.5), 1.9 * s), [GOLD_LIGHT, GOLD, GOLD_DARK], ("r", X(6), Y(14), 2.6 * s))
    for k in range(3):
        p.paint(p.rect(X(3.5), Y(18 + k * 1.2), X(9.5), Y(18.5 + k * 1.2)), color[3], outline=None)


def loop_ring(p, cx, cy, rx, ry, gap=None, w=1.0, color=ACCENT, core=ACCENT_LIGHT, glow=True):
    a0, a1 = 0, 360
    segs = [(a0, a1)] if not gap else [(gap[1], 360 + gap[0])]
    for s0, s1 in segs:
        m = p.arc(cx, cy, rx, ry, w * 1.8, s0, s1)
        if glow:
            p.glow(m, color, 2.0, 0.55)
        p.paint(m, color, outline=None)
        p.paint(p.arc(cx, cy, rx, ry, w * 0.7, s0, s1), core, outline=None)


def bar(p, x, y, w, h, segments, filled, ramp=[GOLD_LIGHT, GOLD, GOLD_DARK]):
    p.paint(p.rect(x - 1, y - 1, x + w + 1, y + h + 1, 1), INSET)
    seg = w / segments
    for i in range(segments):
        m = p.rect(x + i * seg + 0.3, y, x + (i + 1) * seg - 0.4, y + h, 0.4)
        if i < filled:
            p.paint(m, ramp, ("v", y, y + h), outline=None)
            p.paint(p.rect(x + i * seg + 0.6, y + 0.4, x + (i + 1) * seg - 0.8, y + 0.9), WHITE, outline=None)
        else:
            p.paint(m, CELL_HI, outline=None)


def flame(p, x, base, w, h):
    pts = [(x - w, base), (x - w * 0.9, base - h * 0.45), (x - w * 0.3, base - h * 0.7), (x, base - h),
           (x + w * 0.35, base - h * 0.62), (x + w * 0.9, base - h * 0.4), (x + w, base)]
    m = p.union(p.poly(pts), p.ell(x, base - w * 0.5, w, w * 0.8))
    p.glow(m, FIRE, 1.6, 0.5)
    p.paint(m, [FIRE_LIGHT, FIRE, rgb(0xD0452A)], ("r", x, base, h * 1.05), outline=None)
    inner = [(x - w * 0.5, base), (x - w * 0.3, base - h * 0.4), (x, base - h * 0.62), (x + w * 0.3, base - h * 0.36),
             (x + w * 0.5, base)]
    p.paint(p.poly(inner), [FIRE_CORE, FIRE_LIGHT], ("v", base - h * 0.6, base), outline=None)


# ------------------------------------------------------------------ pages

def page_styler(p):
    panel(p)
    p.paint(p.ell(20, 32, 16, 18), [rgb(0x2B4560), rgb(0x1C2A36)], ("r", 20, 30, 18), outline=None)
    styler(p, 11, 9, 1.65)
    p.text(48, 8, "ENERGY", DIM if p.pixel else rgb(0x9DB0C0), 7)
    p.paint(p.rect(47, 20, 90, 29, 1.5), INSET)
    fill = p.rect(48.5, 21.5, 77, 27.5, 1)
    p.glow(fill, GOLD, 2, 0.5)
    p.paint(fill, [GOLD_LIGHT, GOLD, GOLD_DARK], ("v", 21.5, 27.5), outline=None)
    p.paint(p.rect(49.5, 22.3, 75, 23.3, 0.5), WHITE, outline=None)
    for k in range(1, 7):
        x = 47 + k * 43 / 7
        p.paint(p.rect(x, 21, x + 0.5, 28), INSET, outline=None)
    for i, (x, y, s) in enumerate([(80, 36, 1.6), (86, 32, 1.1), (84, 41, 1.2), (76, 43, 0.9)]):
        sparkle(p, x, y, s * 1.4, ACCENT_LIGHT if i % 2 else WHITE)
    p.text(62, 38, "+1", ACCENT, 8)


def page_capturing(p):
    lawn(p, seed=3)
    critter(p, 46, 29, 11)
    loop_ring(p, 47, 28, 33, 22, w=1.1)
    loop_ring(p, 47, 28, 27, 17, gap=(200, 262), w=0.8, color=ACCENT_DARK, core=ACCENT)
    # A spark where the critter's attack hits the line.
    bolt = p.poly([(61, 17), (66, 11), (64.5, 14.5), (70, 9), (64, 18), (65.5, 15)])
    p.glow(bolt, FIRE_LIGHT, 2, 0.7)
    p.paint(bolt, [FIRE_CORE, FIRE_LIGHT], ("v", 9, 18))
    sparkle(p, 72, 8, 3, WHITE, FIRE_LIGHT)
    # Stylus drawing the loop.
    p.shadow(87, 44, 3, 1.2)
    p.paint(p.stroke([(80.5, 29.5), (88, 40)], 2.2), METAL_R, ("h", 79, 90))
    p.paint(p.stroke([(86.5, 38), (88.5, 41)], 2.4), RED_R[1:], outline=None)
    p.paint(p.ell(80.3, 29.2, 0.9), WHITE, outline=None)
    sparkle(p, 80, 29, 1.6, WHITE)


def page_browser(p):
    panel(p)
    cards = [GREEN_R, None, ORANGE_R, None, BLUE_R, None, None, YELLOW_R, None]
    for i, ramp in enumerate(cards):
        x, y = 5 + (i % 3) * 18, 5 + (i // 3) * 16
        m = p.rect(x, y, x + 16, y + 14, 1.5)
        if ramp:
            p.paint(m, [CELL_HI, CELL], ("v", y, y + 14), outline=INSET)
            p.paint(p.rect(x, y + 11, x + 16, y + 14, 0), mix(ramp[2], NAVY, 0.3), outline=None)
            critter(p, x + 8, y + 7, 3.6, ramp, shadow=False)
        else:
            p.paint(m, INSET, outline=rgb(0x16222D))
            p.paint(p.union(p.ell(x + 8, y + 7.5, 3.6, 3.1), p.poly([(x + 5.5, y + 6), (x + 6.2, y + 2.6), (x + 7.6, y + 5)]),
                            p.poly([(x + 8.4, y + 5), (x + 9.8, y + 2.6), (x + 10.5, y + 6)])), rgb(0x1A2733), outline=None)
            p.text(x + 6, y + 3 if p.pixel else y + 3.2, "?", DIM, 7)
    sel = p.minus(p.rect(3.8, 3.8, 22.2, 20.2, 2), p.rect(4.8, 4.8, 21.2, 19.2, 1.5))
    p.glow(sel, ACCENT, 1.5, 0.6)
    p.paint(sel, ACCENT_LIGHT, outline=None)
    p.paint(p.rect(60, 5, 91, 51, 2), [rgb(0x0F1A24), INSET], ("v", 5, 51), outline=rgb(0x2A3D50))
    p.paint(p.ell(75.5, 39, 11, 3.2), [rgb(0x3A5670), CELL_HI], ("v", 36, 42))
    p.tint(p.ell(75.5, 38.5, 8, 2), ACCENT, 0.35)
    critter(p, 75.5, 29, 8, GREEN_R, shadow=False)
    p.paint(p.rect(64, 44.5, 87, 46, 0.6), WHITE, outline=None)
    p.paint(p.rect(64, 47.5, 80, 48.6, 0.5), DIM, outline=None)


def page_friends(p):
    sky(p, 0, 40)
    clouds(p, [(16, 9, 1.0), (78, 6, 0.8)])
    hills(p, 28)
    meadow(p, 40, seed=4)
    ranger(p, 26, 22)
    critter(p, 60, 38, 9, facing=-1)
    heart(p, 43, 18, 2.2)
    heart(p, 51, 10, 1.7)
    heart(p, 60, 22, 2.0)
    sparkle(p, 47, 26, 1.4, WHITE, PINK)


def ranger(p, x, y):
    """A Ranger in a red jacket and navy trousers, about 28 units tall, head top at (x, y)."""
    p.shadow(x + 1, y + 26.5, 6, 1.4)
    for lx in (-2.4, 2.4):
        p.paint(p.rect(x + lx - 1.7, y + 15, x + lx + 1.7, y + 25), [rgb(0x34466A), rgb(0x1F2B48)], ("h", x - 4, x + 4))
        p.paint(p.rect(x + lx - 2, y + 24, x + lx + 2.4, y + 26.5, 0.8), [rgb(0x4A3A30), rgb(0x2B2018)], ("v", y + 24, y + 27))
    jacket = p.rect(x - 5, y + 7, x + 5, y + 17, 2)
    p.paint(jacket, RED_R, ("h", x - 6, x + 6))
    p.paint(p.rect(x - 0.5, y + 7.5, x + 0.5, y + 16.5), RED_R[3], outline=None)
    p.paint(p.rect(x - 5, y + 14, x + 5, y + 15.4), GOLD, outline=None)
    p.paint(p.rect(x + 4.5, y + 8, x + 7, y + 15, 1.2), RED_R[1:], ("h", x + 4, x + 7.5))
    p.paint(p.ell(x + 5.9, y + 15.6, 1.3), [SKIN, SKIN_DARK], ("v", y + 14.5, y + 17))
    p.paint(p.rect(x - 7, y + 8, x - 4.5, y + 14, 1.2), RED_R[1:], ("h", x - 7.5, x - 4))
    styler(p, x - 9.2, y + 11.4, 0.36)
    head = p.ell(x, y + 3.6, 4.2, 4.3)
    p.paint(head, [rgb(0xFFDDBC), SKIN, SKIN_DARK], ("r", x - 1.5, y + 2, 6))
    hair = p.inter(p.union(p.ell(x, y + 2.6, 4.6, 3.6), p.ell(x - 3.6, y + 4, 1.4, 2.4)), p.rect(x - 6, y - 2, x + 6, y + 3))
    p.paint(p.union(hair, p.poly([(x - 4.5, y + 2.4), (x - 2, y + 4.2), (x - 1, y + 2.5)])),
            [rgb(0x6B4A32), rgb(0x47301F)], ("v", y - 1, y + 4))
    p.paint(p.rect(x - 4.8, y + 0.6, x + 4.8, y + 2, 0.6), [RED_LIGHT, RED], ("v", y + 0.6, y + 2), outline=None)
    for ex in (-1.3, 1.6):
        p.paint(p.ell(x + ex + 0.5, y + 4.6, 0.55, 0.8), OUTLINE, outline=None)
    p.tint(p.ell(x + 3.2, y + 6, 0.8, 0.5), RED_LIGHT, 0.6)


def page_assists(p):
    lawn(p, seed=5)
    critter(p, 68, 28, 10, PURPLE_R, facing=-1)
    loop_ring(p, 67, 27, 25, 18, w=0.9)
    critter(p, 13, 41, 5.5, ORANGE_R)
    for i, x in enumerate(range(24, 46, 4)):
        flame(p, x + 2, 46 + (i % 2), 2.4, 7 + (i % 2) * 4)
    sparkle(p, 41, 22, 2.4, FIRE_CORE, FIRE_LIGHT)
    sparkle(p, 22, 32, 1.4, WHITE, FIRE_LIGHT)


def page_bosses(p):
    lawn(p, [rgb(0x7FBF5C), rgb(0x67A84C), rgb(0x548F3E), rgb(0x3F7230)], seed=6, flowers=False)
    p.tint(p.rect(0, 0, W, H), rgb(0x3A1020), 0.18)
    crack = [(2, 52), (10, 46), (17, 48.5), (25, 42), (32, 45), (40, 39), (46, 41)]
    m = p.stroke(crack, 3.2)
    p.paint(m, OUTLINE, outline=None)
    hot = p.stroke(crack[:5], 1.6)
    p.glow(hot, FIRE, 3, 0.7)
    p.paint(hot, [FIRE_CORE, FIRE_LIGHT, FIRE], ("h", 2, 32), outline=None)
    for x, y in [(12, 43), (21, 40), (28, 38)]:
        p.paint(p.poly([(x, y), (x + 1.4, y - 1), (x + 2.2, y + 0.6), (x + 0.8, y + 1.5)]), STONE_R[1:], ("v", y - 1, y + 2))
    sparkle(p, 26, 44, 2.4, FIRE_CORE, FIRE)
    aura = p.ell(62, 25, 23, 18.5)
    p.glow(p.minus(aura, p.ell(62, 25, 21.5, 17)), RED, 2.5, 0.8)
    p.paint(p.minus(aura, p.ell(62, 25, 21.8, 17.3)), RED_LIGHT, outline=None)
    p.paint(p.minus(p.ell(62, 25, 19.5, 15.5), p.ell(62, 25, 18.8, 14.8)), rgb(0xFF9A82, 255), outline=None)
    critter(p, 62, 27, 11, PURPLE_R, facing=-1)
    # Alpha mark: a red glowing alpha.
    am = p.union(p.arc(86, 7, 2.4, 2.2, 1.1, 30, 330), p.stroke([(87.6, 5), (90.4, 9.6)], 1.1),
                 p.stroke([(87.6, 9), (90.2, 4.6)], 1.1))
    p.glow(am, RED, 1.5, 0.7)
    p.paint(am, RED_LIGHT, outline=None)
    # Friendship gauge with two stage notches.
    bar(p, 7, 6, 34, 4, 10, 5)
    for x, c in ((17.2, GOLD), (27.4, RED_LIGHT)):
        n = p.rect(x - 0.7, 3, x + 0.7, 13, 0.5)
        p.paint(n, c)


def page_partner(p):
    panel(p)
    p.paint(p.ell(24, 46.5, 13, 3.5), [rgb(0x3A5670), CELL_HI], ("v", 43, 50))
    p.tint(p.ell(24, 46, 10, 2.2), GOLD, 0.25)
    critter(p, 24, 35, 10, shadow=False)
    pts = [(24 + 6.5 * math.cos(math.radians(a)) * (1 if k % 2 == 0 else 0.45),
            11 + 6.5 * math.sin(math.radians(a)) * (1 if k % 2 == 0 else 0.45))
           for k, a in enumerate(range(-90, 270, 36))]
    star = p.poly(pts)
    p.glow(star, GOLD, 2.5, 0.7)
    p.paint(star, [GOLD_LIGHT, GOLD, GOLD_DARK], ("r", 22.5, 9, 8))
    p.text(47, 8, "CHARGE", DIM if p.pixel else rgb(0x9DB0C0), 7)
    bar(p, 47, 21, 42, 4.5, 10, 7, BLUE_R[:3])
    loop_ring(p, 68, 39, 11, 7, w=0.8)
    p.text(63, 34.5 if p.pixel else 35, "x7", ACCENT_LIGHT, 7)


def page_field_moves(p):
    sky(p, 0, 42)
    clouds(p, [(70, 8, 0.9)])
    hills(p, 30)
    meadow(p, 42, seed=7)
    # A bush being cut.
    p.shadow(22, 43, 12, 2)
    bush = p.union(p.ell(22, 32, 11, 10), p.ell(14, 37, 6, 5.5), p.ell(30, 37, 6, 5.5), p.ell(22, 25, 6.5, 5))
    p.paint(bush, LEAF_R, ("r", 17, 24, 22))
    r = rng(8)
    for _ in range(14):
        x, y = r.uniform(13, 31), r.uniform(25, 40)
        p.paint(p.ell(x, y, 1.3, 0.8), LEAF_R[0] if y < 33 else LEAF_R[1], outline=None)
    slash = p.poly([(5, 44), (8, 43), (39, 14), (37, 13.5)])
    p.glow(slash, ACCENT_LIGHT, 2.5, 0.8)
    p.paint(slash, [WHITE, ACCENT_LIGHT], ("h", 5, 39), outline=None)
    p.paint(p.stroke([(10, 45), (41, 18)], 0.6), ACCENT, outline=None)
    for x, y, a in [(36, 12, 30), (41, 21, -20), (8, 38, 60)]:
        leaf = p.poly([(x, y), (x + 1.6 * math.cos(math.radians(a)), y - 1.2), (x + 2.6, y + 0.4), (x + 1, y + 1)])
        p.paint(leaf, LEAF_R[1:])
    # A cracked rock.
    p.shadow(70, 43.5, 15, 2)
    rock = [(55, 43), (58, 27), (66, 20), (77, 21), (85, 30), (85, 43)]
    p.paint(p.poly(rock), STONE_R, ("r", 62, 22, 26))
    p.paint(p.poly([(58.5, 28), (66, 21), (76, 22), (70, 27), (62, 30)]), mix(STONE_R[0], WHITE, 0.3), outline=None)
    p.paint(p.poly([(78, 24), (84.5, 31), (84.5, 42.5), (80, 42.5)]), STONE_R[3], outline=None)
    crack = p.stroke([(71, 21.5), (68, 28), (73, 33), (69, 42.5)], 0.9)
    p.paint(crack, OUTLINE, outline=None)
    p.paint(p.stroke([(73, 33), (78, 35)], 0.6), OUTLINE, outline=None)
    sparkle(p, 88, 17, 3)
    sparkle(p, 52, 21, 1.6)
    sparkle(p, 79, 13, 1.2)


FIELD_MOVE_ORDER = ["headbutt", "burn", "surf", "cut", "flash", "freeze", "rock_smash", "decompose", "dig", "tailwind",
                    "telekinesis", "string_shot", "stone_edge", "spook", "outrage", "snatch", "magnet", "charm"]


def page_field_move_picker(p):
    sky(p, 0, 32)
    clouds(p, [(12, 8, 0.8), (84, 12, 0.7)])
    hills(p, 22)
    meadow(p, 32, seed=9)
    p.tint(p.rect(0, 0, W, H), NAVY, 0.25)
    atlas = Image.open("src/main/resources/assets/cobblemonranger/textures/gui/field_moves.png").convert("RGBA")
    cx, cy = W / 2, H / 2 + 1
    p.tint(p.ell(cx, cy, 36, 23), NAVY, 0.3)
    shown = ["flash", "tailwind", "charm", "string_shot", "magnet", "spook"]
    for i, name in enumerate(shown):
        a = -math.pi / 2 + i * 2 * math.pi / len(shown)
        x = round(cx + 30 * math.cos(a)) - 10
        y = round(cy + 17 * math.sin(a)) - 10
        k = FIELD_MOVE_ORDER.index(name)
        tile = atlas.crop(((k % 6) * 20, (k // 6) * 20, (k % 6) * 20 + 20, (k // 6) * 20 + 20))
        if i == 0:
            ring = p.minus(p.rect(x - 1.5, y - 1.5, x + 21.5, y + 21.5, 2.5), p.rect(x - 0.5, y - 0.5, x + 20.5, y + 20.5, 2))
            p.glow(ring, GOLD, 2.5, 0.9)
            p.paint(ring, [GOLD_LIGHT, GOLD], ("v", y, y + 20), outline=None)
        p.texture(tile, x, y)
    cross = p.union(p.rect(cx - 3, cy - 0.5, cx + 3, cy + 0.5), p.rect(cx - 0.5, cy - 3, cx + 0.5, cy + 3))
    p.paint(cross, WHITE)


def page_missions(p):
    panel(p)
    # The HQ terminal.
    p.shadow(21, 46, 15, 2)
    p.paint(p.rect(8, 14, 34, 46, 2), METAL_R, ("h", 8, 34))
    p.paint(p.rect(8, 14, 34, 19, 2), RED_R, ("v", 14, 19), outline=None)
    p.paint(p.rect(8, 17, 34, 19), RED_R[2], outline=None)
    scr = p.rect(11.5, 22, 30.5, 36, 1)
    p.paint(scr, [rgb(0x2B4A6E), rgb(0x1E2F4A), rgb(0x142036)], ("v", 22, 36), outline=OUTLINE)
    p.glow(scr, ACCENT, 1.2, 0.3)
    loop_ring(p, 21, 29, 5.5, 4, w=0.6)
    p.paint(p.rect(12, 22.5, 30, 23.5), rgb(0x3E6690), outline=None)
    for k, c in enumerate([GOLD, ACCENT, RED_LIGHT]):
        p.paint(p.ell(14 + k * 4, 40.5, 1.2), c)
    p.paint(p.rect(26, 39.5, 31, 41.5, 0.5), INSET, outline=None)
    # A Ranger villager with a mission bubble.
    vx = 57
    p.shadow(vx, 48, 9, 1.8)
    p.paint(p.rect(vx - 7, 31, vx + 7, 48, 2), RED_R, ("h", vx - 8, vx + 8))
    p.paint(p.rect(vx - 7, 31, vx + 7, 34), [GOLD_LIGHT, GOLD, GOLD_DARK], ("v", 31, 34))
    p.paint(p.rect(vx - 7.5, 36, vx + 7.5, 40, 1.2), RED_R[1:], ("v", 36, 40))
    p.paint(p.rect(vx - 5, 19, vx + 5, 31, 1), VILLAGER_R, ("r", vx - 3, 20, 14))
    p.paint(p.rect(vx - 5.4, 18, vx + 5.4, 21.5, 0.8), [rgb(0x5A3D2A), rgb(0x3E2A1C)], ("v", 18, 21.5))
    p.paint(p.rect(vx - 1, 24.5, vx + 1, 29.5, 0.8), VILLAGER_R[2:], ("v", 24, 30))
    for ex in (-3, 2):
        p.paint(p.rect(vx + ex, 23.2, vx + ex + 1.6, 24.4), WHITE, outline=None)
        p.paint(p.rect(vx + ex + (0.8 if ex < 0 else 0), 23.2, vx + ex + (1.6 if ex < 0 else 0.8), 24.4),
                rgb(0x2E7D32), outline=None)
    bub = p.union(p.rect(66, 4, 90, 20, 4), p.poly([(68, 18), (73, 18), (63.5, 25)]))
    p.paint(bub, [WHITE, rgb(0xD6E2EA)], ("v", 4, 22))
    p.paint(p.rect(76.8, 6.8, 79.2, 14.2, 1), RED_R, ("v", 7, 14), outline=None)
    p.paint(p.ell(78, 16.6, 1.3), RED_R[1:], outline=None)


def page_upgrades(p):
    panel(p)
    p.paint(p.ell(19, 30, 15, 18), [rgb(0x2B4560), rgb(0x1C2A36)], ("r", 19, 30, 17), outline=None)
    styler(p, 9, 10, 1.55)
    arrow = p.union(p.rect(39, 28.5, 51, 31.5, 1), p.poly([(50, 24.5), (57, 30), (50, 35.5)]))
    p.glow(arrow, ACCENT, 2, 0.6)
    p.paint(arrow, [ACCENT_LIGHT, ACCENT], ("v", 25, 35))
    for k in range(4):
        for yy in (15.5, 40.5):
            p.paint(p.rect(65 + k * 5, yy, 67 + k * 5, yy + 3.5, 0.4), [GOLD_LIGHT, GOLD, GOLD_DARK], ("v", yy, yy + 3.5))
    p.shadow(74, 45, 12, 1.6)
    p.paint(p.rect(61, 18, 87, 42, 2), METAL_R, ("r", 64, 20, 30))
    core = p.rect(65, 22, 83, 38, 1)
    p.paint(core, [rgb(0x9BE36A), rgb(0x5DB848), rgb(0x2E7D32)], ("r", 69, 25, 18), outline=OUTLINE)
    bolt = p.poly([(76, 23.5), (69.5, 31), (73.5, 31), (71.5, 36.5), (78.5, 28.5), (74.5, 28.5)])
    p.glow(bolt, GOLD_LIGHT, 1.5, 0.6)
    p.paint(bolt, [GOLD_LIGHT, GOLD], ("v", 23, 37))
    p.paint(p.rect(62, 19, 70, 20), WHITE, outline=None)
    sparkle(p, 88, 15, 2.4)


def page_signs(p):
    sky(p, 0, H, NIGHT_R)
    r = rng(10)
    for _ in range(26):
        x, y = r.uniform(1, W - 1), r.uniform(1, H - 10)
        p.paint(p.ell(x, y, r.choice([0.35, 0.45, 0.6])), r.choice([WHITE, ACCENT_LIGHT, DIM]), outline=None)
    for x, y in [(8, 6), (84, 9), (90, 30)]:
        sparkle(p, x, y, 1.6, WHITE, ACCENT_LIGHT)
    p.paint(p.union(p.ell(20, 62, 34, 12), p.ell(78, 64, 34, 13)), rgb(0x0A1024), outline=None)
    pts = [(20, 40), (34, 14), (48, 34), (62, 12), (76, 40)]
    m = p.stroke(pts, 4)
    p.glow(m, ACCENT, 4, 0.8)
    p.paint(m, ACCENT_DARK, outline=None)
    p.paint(p.stroke(pts, 2.4), ACCENT, outline=None)
    p.paint(p.stroke(pts, 1.0), WHITE, outline=None)
    for x, y in pts:
        sparkle(p, x, y, 2.8)


def page_rescues(p):
    sky(p, 0, 43)
    clouds(p, [(84, 7, 0.8), (10, 12, 0.6)])
    hills(p, 32)
    meadow(p, 42, seed=11)
    rubble = Image.open("src/main/resources/assets/cobblemonranger/textures/block/rescue_rubble.png").convert("RGBA")
    p.shadow(48, 42.5, 28, 1.6, 0.3)
    beam = p.poly([(44, 0), (52, 0), (51, 42), (45, 42)])
    p.glow(beam, ACCENT_LIGHT, 3, 0.5)
    p.tint(beam, ACCENT_LIGHT, 0.45)
    for x, y in [(23, 26), (57, 26), (23, 10)]:
        p.texture(rubble, x, y)
    critter(p, 48, 35, 6.5)
    for i, y in enumerate(range(4, 22, 5)):
        sparkle(p, 48 + (1.2 if i % 2 else -1.2), y, 1.4 + (i % 2), WHITE if i % 2 else ACCENT_LIGHT)
    # Rock Smash breaking the rubble on the right.
    burst = p.poly([(81 + 6 * math.cos(math.radians(a)) * (1 if k % 2 == 0 else 0.45),
                     23 + 6 * math.sin(math.radians(a)) * (1 if k % 2 == 0 else 0.45))
                    for k, a in enumerate(range(0, 360, 30))])
    p.glow(burst, GOLD, 2.5, 0.8)
    p.paint(burst, [FIRE_CORE, GOLD_LIGHT, GOLD], ("r", 81, 23, 6))
    for x, y, s in [(74, 15, 1.4), (89, 30, 1.2), (88, 15, 1), (74, 31, 1.1)]:
        p.paint(p.poly([(x, y), (x + s, y - s * 0.6), (x + s * 1.5, y + s * 0.5), (x + s * 0.3, y + s)]), STONE_R[1:],
                ("v", y - s, y + s))


PAGES = {
    "styler": page_styler, "capturing": page_capturing, "browser": page_browser, "friends": page_friends,
    "assists": page_assists, "bosses": page_bosses, "partner": page_partner, "field_moves": page_field_moves,
    "field_move_picker": page_field_move_picker, "rescues": page_rescues, "missions": page_missions,
    "upgrades": page_upgrades, "signs": page_signs,
}


def render(name, style):
    p = Pen(style)
    PAGES[name](p)
    img = p.finish()
    # A 1-texel inset frame like the Browser's other panels.
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width - 1, img.height - 1], outline=INSET)
    return img


def main(args):
    if args and args[0] == "previews":
        out = args[1]
        os.makedirs(out, exist_ok=True)
        for style in STYLES:
            os.makedirs(os.path.join(out, style), exist_ok=True)
            for name in PAGES:
                render(name, style).save(os.path.join(out, style, name + ".png"))
        return
    os.makedirs(OUT, exist_ok=True)
    for name in PAGES:
        render(name, CHOSEN).save(os.path.join(OUT, name + ".png"))


if __name__ == "__main__":
    main(sys.argv[1:])
