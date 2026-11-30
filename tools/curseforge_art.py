"""Draws the CurseForge page graphics: the header banner, one header strip per feature section, a divider and the
footer, all in the capture screen's look (the red styler bezel with its three status lights) and Minecraft's own font.

Run from the repository root:
    python3 tools/curseforge_art.py --jar minecraft_1.21.1_client.jar [--bg screenshot.png]
The client jar is only read for the font (assets/minecraft/textures/font); it is not committed.
--bg is the in-game screenshot shown on the banner's screen. Output goes to curseforge/art/.
"""
import argparse
import io
import json
import os
import zipfile

from PIL import Image, ImageDraw, ImageFilter

from item_textures import styler

OUT = "curseforge/art"
TEX = "src/main/resources/assets/cobblemonranger/textures"
S = 4  # screen pixels per art pixel

# Colours from client/CaptureScreen.
OUTLINE = (20, 24, 38)
BEZEL = (176, 46, 38)  # red dye bezel
GLOW = (140, 232, 255)
GOLD, GOLD_DARK = (242, 193, 78), (168, 120, 30)
PANEL, PANEL_EDGE = (26, 34, 50), (60, 84, 112)
LIGHTS = [(91, 224, 122), (255, 210, 63), (255, 90, 60)]
WHITE = (255, 255, 255)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(a, t):
    return tuple(int(c * t) for c in a[:3])


# ---------------------------------------------------------------- Minecraft font


class Font:
    """Minecraft's bitmap font (ascii.png + accented.png) with its glyph widths, 1 px spacing and drop shadow."""

    def __init__(self, jar):
        z = zipfile.ZipFile(jar)
        providers = json.loads(z.read("assets/minecraft/font/include/default.json"))["providers"]
        self.glyphs = {}
        for p in providers:
            if p.get("type") != "bitmap":
                continue
            name = p["file"].split(":")[1]
            if name not in ("font/ascii.png", "font/accented.png"):
                continue
            img = Image.open(io.BytesIO(z.read("assets/minecraft/textures/" + name))).convert("RGBA")
            rows = p["chars"]
            cw, ch = img.width // len(rows[0]), img.height // len(rows)
            height, ascent = p.get("height", 8), p["ascent"]
            for r, row in enumerate(rows):
                for c, char in enumerate(row):
                    if char == "\0" or char in self.glyphs:
                        continue
                    cell = img.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
                    if height != ch:
                        cell = cell.resize((cw * height // ch, height), Image.NEAREST)
                    box = cell.getbbox()
                    width = (box[2] if box else 0)
                    # Glyphs sit on a baseline 7 px below the top of the line.
                    self.glyphs[char] = (cell.crop((0, 0, max(width, 1), cell.height)), width, 7 - ascent)
        self.glyphs[" "] = (Image.new("RGBA", (1, 8)), 3, 0)

    def width(self, s):
        return sum(self.glyphs.get(ch, self.glyphs["?"])[1] + 1 for ch in s) - 1

    def draw(self, img, s, x, y, color, shadow=True, k=1):
        """Draws s with its top-left at (x, y) in art pixels, each font pixel k art pixels big."""
        if shadow:
            self._draw(img, s, x + k, y + k, shade(color, 0.25), k)
        self._draw(img, s, x, y, color, k)

    def _draw(self, img, s, x, y, color, k):
        for ch in s:
            g, w, dy = self.glyphs.get(ch, self.glyphs["?"])
            mask = g.split()[3].point(lambda a: 255 if a > 128 else 0)
            if k != 1:
                mask = mask.resize((mask.width * k, mask.height * k), Image.NEAREST)
            img.paste(color + (255,), (x, y + dy * k), mask)
            x += (w + 1) * k


# ---------------------------------------------------------------- shapes


def rounded(d, x1, y1, x2, y2, r, fill):
    """CaptureScreen.roundedFill: a rectangle with r-pixel stepped corners (x2/y2 exclusive)."""
    d.rounded_rectangle([x1, y1, x2 - 1, y2 - 1], radius=r, fill=fill)


def bezel(img, x1, y1, x2, y2, body=BEZEL, lights=True):
    """The styler shell around a screen, as CaptureScreen.drawBezel draws it. Returns the screen rectangle."""
    d = ImageDraw.Draw(img)
    rounded(d, x1 - 1, y1 - 1, x2 + 1, y2 + 1, 6, OUTLINE)
    rounded(d, x1, y1, x2, y2, 5, shade(body, 0.62))
    rounded(d, x1, y1, x2, y2 - 2, 5, body)
    d.rectangle([x1 + 5, y1 + 1, x2 - 6, y1 + 1], fill=mix(body, WHITE, 0.45))
    d.rectangle([x1 + 1, y1 + 5, x1 + 1, y2 - 8], fill=mix(body, WHITE, 0.25))
    for cx, cy in ((x1 + 3, y1 + 3), (x2 - 6, y1 + 3), (x1 + 3, y2 - 8), (x2 - 6, y2 - 8)):
        d.rectangle([cx, cy, cx + 2, cy + 2], fill=shade(body, 0.5))
        d.rectangle([cx, cy, cx + 1, cy + 1], fill=mix(body, WHITE, 0.35))
    if lights:
        cx = (x1 + x2) // 2
        for i in range(3):
            lx, ly = cx - 13 + i * 10, y1 + 3
            rounded(d, lx - 1, ly - 1, lx + 7, ly + 5, 1, OUTLINE)
            d.rectangle([lx, ly, lx + 5, ly + 3], fill=LIGHTS[i])
            d.rectangle([lx + 1, ly + 1, lx + 2, ly + 1], fill=mix(LIGHTS[i], WHITE, 0.75))


def screen(img, x1, y1, x2, y2):
    """Dark rim and the thin lit edge around a screen (x2/y2 exclusive)."""
    d = ImageDraw.Draw(img)
    rounded(d, x1 - 3, y1 - 3, x2 + 3, y2 + 3, 2, OUTLINE)
    d.rectangle([x1 - 1, y1 - 1, x2, y2], fill=GLOW)


def panel(img, x1, y1, x2, y2, fill=PANEL, edge=PANEL_EDGE):
    """The dark rounded label box used for the Pokémon's name and the hint text."""
    d = ImageDraw.Draw(img)
    rounded(d, x1, y1, x2, y2, 3, OUTLINE)
    rounded(d, x1 + 1, y1 + 1, x2 - 1, y2 - 1, 2, edge)
    rounded(d, x1 + 2, y1 + 2, x2 - 2, y2 - 2, 2, fill)


def styler_sprite(dye=0xB02E26):
    shell, top = styler()
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    r, g, b = (dye >> 16) & 255, (dye >> 8) & 255, dye & 255
    for (x, y), c in shell.items():
        img.putpixel((x, y), (c[0] * r // 255, c[1] * g // 255, c[2] * b // 255, 255))
    for (x, y), c in top.items():
        img.putpixel((x, y), c + (255,))
    return img


def outlined(sprite, color=OUTLINE):
    """Adds a 1 px outline around a sprite so it reads on any background."""
    w, h = sprite.size
    out = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    a = sprite.split()[3].point(lambda v: 255 if v > 0 else 0)
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2), (0, 0), (2, 2), (0, 2), (2, 0)):
        out.paste(color + (255,), (dx, dy), a)
    out.alpha_composite(sprite, (1, 1))
    return out


def icon(name):
    """A section icon: a field move icon from gui/field_moves.png, or an item texture."""
    moves = ["headbutt", "burn", "surf", "cut", "flash", "freeze", "rock_smash", "decompose", "dig", "tailwind",
             "telekinesis", "string_shot", "stone_edge", "spook", "outrage", "snatch", "magnet", "charm"]
    if name in moves:
        i = moves.index(name)
        sheet = Image.open(f"{TEX}/gui/field_moves.png").convert("RGBA")
        return sheet.crop(((i % 6) * 20, (i // 6) * 20, (i % 6) * 20 + 20, (i // 6) * 20 + 20))
    if name in ("styler", "styler_blue", "styler_green"):
        dye = {"styler": 0xB02E26, "styler_blue": 0x3C44AA, "styler_green": 0x5E7C16}[name]
        return outlined(styler_sprite(dye))
    if name.startswith("block:"):
        return outlined(Image.open(f"{TEX}/block/{name[6:]}.png").convert("RGBA"))
    return outlined(Image.open(f"{TEX}/item/{name}.png").convert("RGBA"))


def up(img):
    return img.resize((img.width * S, img.height * S), Image.NEAREST)


def sparkle(d, x, y, n, c=(168, 240, 255)):
    d.rectangle([x - n, y, x + n, y], fill=c)
    d.rectangle([x, y - n, x, y + n], fill=c)
    d.point((x, y), fill=WHITE)


# ---------------------------------------------------------------- graphics


def banner(font, bg, box=None, flip=False):
    """480x200 art px (1920x800): the styler bezel framing a capture arena, with the title over it.

    bg is a capture screenshot taken at GUI scale 2; box=(x, y) crops the screen's size from it one screenshot pixel
    per art pixel, so the arena keeps its own pixel grid (2 arena pixels per art pixel... 8 screen pixels each)."""
    w, h = 480, 200
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bezel(img, 2, 2, w - 2, h - 2)
    sx1, sy1, sx2, sy2 = 12, 14, w - 12, h - 12
    screen(img, sx1, sy1, sx2, sy2)
    sw, sh = sx2 - sx1, sy2 - sy1
    if bg and box:
        shot = Image.open(bg).convert("RGB")
        scene = shot.crop((box[0], box[1], box[0] + sw, box[1] + sh))
        if flip:
            scene = scene.transpose(Image.FLIP_LEFT_RIGHT)
    elif bg:
        shot = Image.open(bg).convert("RGB")
        # Crop to the screen's aspect, then shrink to art pixels so the scene shares the banner's pixel grid.
        aspect = sw / sh
        cw = min(shot.width, int(shot.height * aspect))
        ch = int(cw / aspect)
        left, top = (shot.width - cw) // 2, (shot.height - ch) // 2
        scene = shot.crop((left, top, left + cw, top + ch)).resize((sw, sh), Image.BOX)
    else:
        scene = Image.new("RGB", (sw, sh), (92, 160, 70))
    # Darken towards the left so the title reads.
    shadow = Image.new("RGBA", (sw, sh))
    sd = shadow.load()
    for x in range(sw):
        a = int(max(0, 170 * (1 - x / (sw * 0.75))))
        for y in range(sh):
            sd[x, y] = (10, 14, 26, a)
    scene = scene.convert("RGBA")
    scene.alpha_composite(shadow)
    img.paste(scene, (sx1, sy1))

    # Title: two lines of Minecraft font at 4x, gold "RANGER" like the HUD's gold.
    k = 4
    tx, ty = sx1 + 16, sy1 + 30
    font.draw(img, "COBBLEMON", tx, ty, WHITE, k=k)
    font.draw(img, "RANGER", tx, ty + 9 * k, GOLD, k=k + 2)
    sub_y = ty + 9 * k + 9 * (k + 2) + 6
    font.draw(img, "Befriend wild Pokémon", tx, sub_y, (220, 232, 245), k=1)
    font.draw(img, "the Pokémon Ranger way.", tx, sub_y + 10, (220, 232, 245), k=1)

    # Version chips under the subtitle.
    chips = [("NeoForge 1.21.1", (216, 64, 47)), ("Cobblemon 1.8.4+", (60, 140, 220))]
    cx = tx
    cy = sub_y + 26
    d = ImageDraw.Draw(img)
    for text, col in chips:
        cw = font.width(text) + 8
        rounded(d, cx - 1, cy - 1, cx + cw + 1, cy + 13, 2, OUTLINE)
        rounded(d, cx, cy, cx + cw, cy + 12, 2, col)
        d.rectangle([cx + 2, cy, cx + cw - 3, cy], fill=mix(col, WHITE, 0.4))
        font.draw(img, text, cx + 4, cy + 2, WHITE)
        cx += cw + 6

    return up(img)


def header(font, title, icon_name, subtitle=None):
    """480x44 art px (1920x176): a short bezel strip with a section icon and its title."""
    w, h = 480, 44
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bezel(img, 2, 2, w - 2, h - 2, lights=False)
    sx1, sy1, sx2, sy2 = 8, 8, w - 8, h - 10
    screen(img, sx1, sy1, sx2, sy2)
    d = ImageDraw.Draw(img)
    # Screen: a dark gradient with faint scan lines, like the HUD panels.
    for y in range(sy1, sy2):
        t = (y - sy1) / (sy2 - sy1)
        col = mix((34, 46, 68), (18, 24, 38), t)
        if (y - sy1) % 2 == 1:
            col = shade(col, 0.92)
        d.line([sx1, y, sx2 - 1, y], fill=col)
    ic = icon(icon_name)
    ic = ic.resize((ic.width * 1, ic.height * 1), Image.NEAREST)
    iy = sy1 + (sy2 - sy1 - ic.height) // 2
    img.alpha_composite(ic, (sx1 + 6, iy))
    k = 2
    tx = sx1 + 6 + ic.width + 8
    ty = sy1 + (sy2 - sy1 - 8 * k) // 2
    font.draw(img, title, tx, ty, GOLD, k=k)
    if subtitle:
        sw = font.width(subtitle)
        font.draw(img, subtitle, sx2 - 8 - sw, sy1 + (sy2 - sy1 - 8) // 2, (184, 200, 218))
    # Status lights in the bezel's bottom lip, small.
    for i in range(3):
        lx, ly = w // 2 - 13 + i * 10, h - 7
        rounded(d, lx - 1, ly - 1, lx + 7, ly + 4, 1, OUTLINE)
        d.rectangle([lx, ly, lx + 5, ly + 2], fill=LIGHTS[i])
    return up(img)


def divider():
    """480x8 art px: a thin line of capture-disc dots."""
    w, h = 480, 8
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([40, 3, w - 41, 4], fill=OUTLINE)
    d.rectangle([40, 3, w - 41, 3], fill=PANEL_EDGE)
    for i, c in enumerate(LIGHTS):
        x = w // 2 - 13 + i * 10
        rounded(d, x - 1, 1, x + 7, 7, 1, OUTLINE)
        d.rectangle([x, 2, x + 5, 5], fill=c)
        d.rectangle([x + 1, 3, x + 2, 3], fill=mix(c, WHITE, 0.75))
    return up(img)


SECTIONS = [
    ("capture", "The Capture", "styler", "Loop. Dodge. Befriend."),
    ("bosses", "Boss Captures", "outrage", "Alphas and legendaries"),
    ("assists", "Poké Assists", "burn", "18 types, 18 effects"),
    ("partner", "Friends and Partner", "charm", "Your team in the field"),
    ("field_moves", "Field Moves", "cut", "One move for every type"),
    ("rescues", "Rescue Events", "block:rescue_rubble", "Pokémon in trouble"),
    ("browser", "Ranger Browser", "styler_screen", "Your field guide"),
    ("hq", "Ranger HQ and Missions", "block:ranger_hq_front", "Rank 1 to 10"),
    ("signs", "Ranger Signs", "flash", "Call on legends"),
    ("stylers", "Stylers and Upgrades", "styler_power_module", "16 colours, 3 modules"),
    ("compat", "Compatibility", "magnet", None),
    ("faq", "FAQ and Credits", "telekinesis", None),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jar", required=True)
    ap.add_argument("--bg")
    ap.add_argument("--box", help="x,y of the crop in --bg (one screenshot pixel per art pixel)")
    ap.add_argument("--flip", action="store_true")
    a = ap.parse_args()
    font = Font(a.jar)
    os.makedirs(OUT, exist_ok=True)
    box = tuple(int(v) for v in a.box.split(",")) if a.box else None
    banner(font, a.bg, box, a.flip).save(f"{OUT}/banner.png")
    for key, title, ic, sub in SECTIONS:
        header(font, title, ic, sub).save(f"{OUT}/header-{key}.png")
    divider().save(f"{OUT}/divider.png")


if __name__ == "__main__":
    main()
