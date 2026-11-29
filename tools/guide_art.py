"""Draws the Ranger Guide's page illustrations in Minecraft's own pixel style, at 2x (192x112 texels shown in a
96x56 GUI-pixel space).

Game things are not redrawn: they are rendered from the real assets, as they appear in game. Pokémon are shown
as Cobblemon's Substitute (its .geo.json model and texture), the player as Steve, the Ranger villager from the
vanilla villager model with the mod's profession texture, blocks as the inventory draws them, items as flat
16x16 sprites with their real tints and durability bar, and text in Minecraft's font.

Needs the Minecraft 1.21.1 client jar and the Cobblemon jar (for vanilla and Cobblemon textures and models):
  python3 tools/guide_art.py --jars client-1.21.1.jar,Cobblemon-neoforge-1.8.4+1.21.1.jar
  python3 tools/guide_art.py --jars ... previews DIR    (also writes a 4x zoomed sheet to DIR)
Run from the repository root. Output: src/main/resources/assets/cobblemonranger/textures/gui/guide/<page>.png.
The client jar's URL is in Mojang's version manifest; Cobblemon is on Modrinth. Neither is committed.
"""
import argparse
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

from mc_render import Assets, bedrock_cubes, block_cubes, gui_block, java_player, java_villager, render, tinted

OUT = "src/main/resources/assets/cobblemonranger/textures/gui/guide"
W, H = 192, 112  # texels; 2 per GUI pixel

MC = "assets/minecraft/textures/"
MOD = "assets/cobblemonranger/textures/"
COB = "assets/cobblemon/"


def rgb(v, a=255):
    return ((v >> 16) & 255, (v >> 8) & 255, v & 255, a)


# The Browser's own colours (client/RangerStyle) and Minecraft's.
NAVY, CELL, CELL_HI, INSET = rgb(0x101820), rgb(0x1C2A36), rgb(0x29404F), rgb(0x0B1118)
ACCENT, ACCENT_LIGHT, GOLD = rgb(0x5BC0EB), rgb(0xA8F0FF), rgb(0xFFD23F)
WHITE, DIM, BLACK = rgb(0xFFFFFF), rgb(0x8090A0), rgb(0x000000)
SKY, SKY_LOW = rgb(0x78A7FF), rgb(0xA9C8FF)
NIGHT, NIGHT_LOW = rgb(0x0A0F24), rgb(0x18244A)
GRASS_TINT = rgb(0x91BD59)   # plains grass colour
FOLIAGE_TINT = rgb(0x77AB2F)  # plains foliage colour
RED_DYE = rgb(0xB02E26)      # DyeColor.RED texture diffuse colour, the red styler's tint
SLOT_DARK, SLOT_FILL, SLOT_LIGHT, GUI_BG = rgb(0x373737), rgb(0x8B8B8B), rgb(0xFFFFFF), rgb(0xC6C6C6)


class Art:
    def __init__(self, assets):
        self.a = assets
        self._font = None
        self._sub = None

    # -- assets
    def tex(self, path):
        return self.a.texture(path)

    def substitute(self, scale, yaw=25, pitch=12, silhouette=None, alpha=False):
        """Cobblemon's Substitute in its idle pose, rendered from the real model."""
        if self._sub is None:
            geo = self.a.json(COB + "bedrock/generic/models/substitute.geo.json")
            anim = self.a.json(COB + "bedrock/generic/animations/substitute.animation.json")
            pose = {k: v["rotation"] for k, v in
                    anim["animations"]["animation.substitute.ground_idle"]["bones"].items() if "rotation" in v}
            self._sub = bedrock_cubes(geo, pose, ("ditto", "blink", "mouth_open", "locator"))
        tex = self.tex(COB + "textures/pokemon/substitute.png")
        if alpha:
            tex.alpha_composite(self.tex(COB + "textures/pokemon/substitute_alpha.png").resize(tex.size))
        img = render(self._sub, tex, scale, yaw=yaw, pitch=pitch)
        if silhouette:
            mask = img.getchannel("A")
            img = Image.new("RGBA", img.size, silhouette)
            img.putalpha(mask)
        return img

    def villager(self, scale, yaw=20):
        cubes, tex = java_villager([self.tex(MC + "entity/villager/villager.png"),
                                    self.tex(MC + "entity/villager/type/plains.png"),
                                    self.tex(MOD + "entity/villager/profession/ranger.png")])
        return render(cubes, tex, scale, yaw=yaw, pitch=6)

    def steve(self, scale, yaw=-25):
        skin = self.tex(MC + "entity/player/wide/steve.png")
        return render(java_player(skin, (-0.5, 0.15, 0)), skin, scale, yaw=yaw, pitch=6)

    def styler_item(self, tint=RED_DYE):
        img = tinted(self.tex(MOD + "item/styler_shell.png"), tint)
        img.alpha_composite(self.tex(MOD + "item/styler_screen.png"))
        return img

    # -- MC font (font/ascii.png), one font pixel = 2 texels like GUI text at 2x
    def font(self):
        if self._font is None:
            sheet = self.tex(MC + "font/ascii.png")
            glyphs = {}
            for code in range(32, 127):
                gx, gy = (code % 16) * 8, (code // 16) * 8
                g = sheet.crop((gx, gy, gx + 8, gy + 8))
                a = np.asarray(g)[..., 3]
                cols = np.where(a.max(axis=0) > 0)[0]
                width = 3 if code == 32 else (cols.max() + 1 if len(cols) else 0)
                glyphs[chr(code)] = (g.getchannel("A"), width)
            self._font = glyphs
        return self._font

    def text_width(self, s, k=2):
        return sum((self.font()[c][1] + 1) * k for c in s)

    def text(self, img, x, y, s, color, k=2, shadow=True):
        for dx, col in ([(k, tuple(int(c * 0.25) for c in color[:3]) + (255,))] if shadow else []) + [(0, color)]:
            cx = x + dx
            for c in s:
                mask, w = self.font()[c]
                big = mask.resize((8 * k, 8 * k), Image.NEAREST)
                img.paste(Image.new("RGBA", big.size, col), (cx, y + dx), big)
                cx += (w + 1) * k


# ------------------------------------------------------------------ drawing helpers (texel space)

def canvas(color=NAVY):
    return Image.new("RGBA", (W, H), color)


def paste(img, sprite, x, y, k=1):
    """Pastes a sprite scaled by an integer k (nearest), top-left at (x, y)."""
    if k != 1:
        sprite = sprite.resize((sprite.width * k, sprite.height * k), Image.NEAREST)
    img.alpha_composite(sprite, (int(x), int(y)))


def paste_c(img, sprite, cx, bottom, k=1):
    """Pastes a sprite centred on cx with its bottom edge at `bottom`."""
    w, h = sprite.width * k, sprite.height * k
    paste(img, sprite, cx - w // 2, bottom - h, k)


def vgrad(img, top, bottom, c0, c1, steps=6):
    """A banded vertical gradient, Minecraft-sky style."""
    d = ImageDraw.Draw(img)
    for i in range(steps):
        y0 = top + (bottom - top) * i // steps
        y1 = top + (bottom - top) * (i + 1) // steps
        t = i / max(1, steps - 1)
        d.rectangle([0, y0, W - 1, y1 - 1], fill=tuple(int(c0[j] + (c1[j] - c0[j]) * t) for j in range(4)))


def tile(img, tex, x0, y0, x1, y1, k=1):
    t = tex.resize((tex.width * k, tex.height * k), Image.NEAREST) if k != 1 else tex
    for y in range(y0, y1, t.height):
        for x in range(x0, x1, t.width):
            part = t.crop((0, 0, min(t.width, x1 - x), min(t.height, y1 - y)))
            img.alpha_composite(part, (x, y))


def shadow(img, cx, cy, rx, ry):
    """Minecraft's round entity shadow: a soft-edged dark disc, drawn in hard pixels."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(0, 0, 0, 90))
    img.alpha_composite(layer)


def outline_rect(d, box, color):
    d.rectangle(box, outline=color)


def slot(img, x, y, size=36):
    """A Minecraft inventory slot at 2x (18x18 GUI pixels by default)."""
    d = ImageDraw.Draw(img)
    d.rectangle([x, y, x + size - 1, y + size - 1], fill=SLOT_FILL)
    d.rectangle([x, y, x + size - 1, y + 1], fill=SLOT_DARK)
    d.rectangle([x, y, x + 1, y + size - 1], fill=SLOT_DARK)
    d.rectangle([x, y + size - 2, x + size - 1, y + size - 1], fill=SLOT_LIGHT)
    d.rectangle([x + size - 2, y, x + size - 1, y + size - 1], fill=SLOT_LIGHT)


def gui_panel(img, box):
    """Minecraft's light grey window with its bevelled edge, at 2x."""
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    d.rectangle([x0 + 2, y0, x1 - 2, y1], fill=BLACK)
    d.rectangle([x0, y0 + 2, x1, y1 - 2], fill=BLACK)
    d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=GUI_BG)
    d.rectangle([x0 + 2, y0 + 2, x1 - 4, y0 + 3], fill=WHITE)
    d.rectangle([x0 + 2, y0 + 2, x0 + 3, y1 - 4], fill=WHITE)
    d.rectangle([x0 + 4, y1 - 3, x1 - 2, y1 - 2], fill=rgb(0x555555))
    d.rectangle([x1 - 3, y0 + 4, x1 - 2, y1 - 2], fill=rgb(0x555555))


def durability_bar(img, x, y, k, fraction):
    """The item damage bar exactly as Minecraft draws it over an item (13x2 at item pixel (2, 13)), k texels/px."""
    d = ImageDraw.Draw(img)
    d.rectangle([x + 2 * k, y + 13 * k, x + 15 * k - 1, y + 15 * k - 1], fill=BLACK)
    w = round(13 * fraction)
    hue = fraction / 3.0
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(hue, 1, 1)
    d.rectangle([x + 2 * k, y + 13 * k, x + (2 + w) * k - 1, y + 14 * k - 1],
                fill=(int(r * 255), int(g * 255), int(b * 255), 255))


def loop(img, pts, color, closed=True):
    """The capture line as the minigame draws it: a translucent glow in the styler's colour, then a white core."""
    if closed:
        pts = pts + [pts[0]]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).line(pts, fill=color[:3] + (150,), width=6, joint="curve")
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    d.line(pts, fill=color, width=4, joint="curve")
    d.line(pts, fill=WHITE, width=2, joint="curve")


def wobbly_ellipse(cx, cy, rx, ry, a0=0, a1=360, seed=0, wob=0.04):
    r = random.Random(seed)
    phase = r.uniform(0, 6)
    out = []
    for a in range(a0, a1 + 1, 6):
        t = math.radians(a)
        f = 1 + wob * math.sin(3 * t + phase)
        out.append((cx + rx * f * math.cos(t), cy + ry * f * math.sin(t)))
    return out


def arena(art, img, theme="grass", darken=0):
    """The capture arena's floor: the real arena terrain texture, tiled at 1 texel per texture pixel."""
    ground = art.tex(MOD + f"gui/capture/terrain/{theme}.png")
    if theme == "grass":
        ground = tinted(ground, GRASS_TINT)  # ArenaTheme tints grass with the biome's grass colour
    tile(img, ground, 0, 0, W, H)
    if darken:
        layer = Image.new("RGBA", img.size, (40, 0, 10, darken))
        img.alpha_composite(layer)


def world(art, img, ground_top=80, clouds=True):
    """A side view of the world: Minecraft sky and a row of grass blocks (16 texels each) on dirt."""
    vgrad(img, 0, ground_top, SKY, SKY_LOW)
    if clouds:
        d = ImageDraw.Draw(img)
        for x, y, w in [(18, 10, 40), (40, 16, 24), (120, 8, 52), (150, 14, 20)]:
            d.rectangle([x, y, x + w - 1, y + 5], fill=rgb(0xF4F7FF))
    side = art.tex(MC + "block/grass_block_side.png")
    overlay = tinted(art.tex(MC + "block/grass_block_side_overlay.png"), GRASS_TINT)
    block = side.copy()
    block.alpha_composite(overlay)
    tile(img, block, 0, ground_top, W, ground_top + 16)
    tile(img, art.tex(MC + "block/dirt.png"), 0, ground_top + 16, W, H)


def sparkle(img, x, y, color=WHITE, s=2):
    d = ImageDraw.Draw(img)
    d.rectangle([x - s * 2, y - s // 2, x + s * 2, y + s // 2 - (1 if s % 2 == 0 else 0)], fill=color)
    d.rectangle([x - s // 2, y - s * 2, x + s // 2 - (1 if s % 2 == 0 else 0), y + s * 2], fill=color)


def particle(art, name, frame=0):
    return art.tex(MOD + f"particle/{name}_{frame}.png")


# ------------------------------------------------------------------ pages

def page_styler(art):
    img = canvas()
    gui_panel(img, (10, 14, 86, 98))
    paste(img, art.styler_item(), 16, 24, 4)
    durability_bar(img, 16, 24, 4, 0.55)
    art.text(img, 98, 20, "Energy", WHITE)
    slot(img, 98, 42)
    paste(img, art.styler_item(), 100, 44, 2)
    durability_bar(img, 100, 44, 2, 0.55)
    art.text(img, 140, 54, ">", ACCENT_LIGHT)
    slot(img, 152, 42)
    paste(img, art.styler_item(), 154, 44, 2)
    durability_bar(img, 154, 44, 2, 0.85)
    paste(img, art.tex(MC + "item/clock_00.png"), 104, 84, 1)
    art.text(img, 124, 86, "+1", GOLD)
    paste(img, art.tex(MC + "item/redstone.png"), 150, 84, 1)
    return img


def page_capturing(art):
    img = canvas()
    arena(art, img)
    sub = art.substitute(3, yaw=20, pitch=30)
    shadow(img, 96, 80, 26, 7)
    paste_c(img, sub, 96, 84)
    line = rgb(0xFF7A70)  # the red styler's line colour, brightened as the minigame does
    loop(img, wobbly_ellipse(96, 58, 70, 44, seed=1), line)
    loop(img, wobbly_ellipse(96, 58, 56, 34, 120, 400, seed=2), line, closed=False)
    return img


def page_browser(art):
    img = canvas()
    d = ImageDraw.Draw(img)
    known = {0, 2, 4, 7}
    icon = art.substitute(1, yaw=20, pitch=10)
    dark = art.substitute(1, yaw=20, pitch=10, silhouette=rgb(0x0F161E))
    for i in range(9):
        x, y = 8 + (i % 3) * 36, 8 + (i // 3) * 32
        d.rectangle([x, y, x + 33, y + 29], fill=CELL if i in known else INSET)
        paste_c(img, icon if i in known else dark, x + 17, y + 26)
        if i not in known:
            art.text(img, x + 25, y + 3, "?", DIM, shadow=False)
    outline_rect(d, [7, 7, 42, 38], ACCENT)
    outline_rect(d, [6, 6, 43, 39], ACCENT)
    d.rectangle([118, 8, 184, 104], fill=INSET)
    shadow(img, 151, 80, 22, 5)
    paste_c(img, art.substitute(3, yaw=25, pitch=10), 151, 82)
    d.rectangle([126, 90, 176, 91], fill=WHITE)
    d.rectangle([126, 96, 160, 97], fill=DIM)
    return img


def page_friends(art):
    img = canvas()
    world(art, img)
    shadow(img, 54, 80, 16, 3)
    paste_c(img, art.steve(2, yaw=-30), 54, 81)
    paste(img, art.styler_item(), 30, 46, 1)
    sub = art.substitute(2, yaw=-35, pitch=8)
    shadow(img, 128, 80, 18, 3)
    paste_c(img, sub, 128, 81)
    heart = art.tex(MC + "particle/heart.png")
    for x, y in [(90, 30), (106, 18), (124, 30)]:
        paste(img, heart, x, y, 2)
    return img


def page_assists(art):
    img = canvas()
    arena(art, img)
    atlas = art.tex(MOD + "gui/capture/assists.png")
    big = art.substitute(3, yaw=-25, pitch=28)
    shadow(img, 138, 78, 24, 6)
    paste_c(img, big, 138, 82)
    loop(img, wobbly_ellipse(136, 54, 48, 38, seed=3), rgb(0xFF7A70))
    friend = art.substitute(1, yaw=30, pitch=28)
    shadow(img, 22, 92, 10, 3)
    paste_c(img, friend, 22, 94)
    for i, x in enumerate(range(40, 88, 14)):
        crag = atlas.crop(((i % 4) * 16, 0, (i % 4) * 16 + 16, 16))
        paste_c(img, crag, x + 8, 98 - (i % 2) * 4, 2)
    return img


def page_bosses(art):
    img = canvas()
    arena(art, img, darken=60)
    d = ImageDraw.Draw(img)
    # The alpha's red aura.
    for r, c in ((46, rgb(0x8E2229)), (44, rgb(0xE03A30)), (42, rgb(0xFF7B63))):
        d.ellipse([124 - r, 60 - r * 0.78, 124 + r, 60 + r * 0.78], outline=c, width=2)
    sub = art.substitute(4, yaw=-25, pitch=24, alpha=True)
    shadow(img, 124, 86, 30, 7)
    paste_c(img, sub, 124, 90)
    # Friendship gauge with two stage notches, as on the capture screen.
    d.rectangle([12, 10, 82, 21], fill=BLACK)
    d.rectangle([14, 12, 80, 19], fill=rgb(0x2A3344))
    d.rectangle([14, 12, 46, 19], fill=GOLD)
    d.rectangle([14, 12, 46, 13], fill=WHITE)
    for x, c in ((34, GOLD), (56, rgb(0xFF6B5E))):
        d.rectangle([x - 2, 6, x + 1, 25], fill=BLACK)
        d.rectangle([x - 1, 7, x, 24], fill=c)
    art.text(img, 12, 30, "Alpha", rgb(0xFF6B5E))
    return img


def page_partner(art):
    img = canvas()
    d = ImageDraw.Draw(img)
    d.ellipse([18, 86, 78, 98], fill=CELL_HI)
    paste_c(img, art.substitute(3, yaw=25, pitch=10), 48, 92)
    star = []
    for k in range(10):
        a = math.radians(-90 + k * 36)
        r = 11 if k % 2 == 0 else 5
        star.append((48 + r * math.cos(a), 16 + r * math.sin(a)))
    d.polygon(star, fill=GOLD, outline=rgb(0xC98A1E))
    art.text(img, 98, 16, "Charge", WHITE)
    for i in range(10):
        x = 98 + i * 8
        d.rectangle([x, 36, x + 5, 43], fill=ACCENT if i < 7 else CELL_HI)
        if i < 7:
            d.rectangle([x, 36, x + 5, 37], fill=ACCENT_LIGHT)
    loop(img, wobbly_ellipse(136, 76, 26, 15, seed=4), ACCENT)
    art.text(img, 128, 72, "x7", WHITE)
    return img


def page_field_moves(art):
    img = canvas()
    world(art, img)
    leaves = tinted(art.tex(MC + "block/oak_leaves.png"), FOLIAGE_TINT)
    paste(img, leaves, 24, 48, 2)
    grass = tinted(art.tex(MC + "block/tall_grass_top.png"), GRASS_TINT)
    grass_b = tinted(art.tex(MC + "block/tall_grass_bottom.png"), GRASS_TINT)
    paste(img, grass, 60, 16, 2)
    paste(img, grass_b, 60, 48, 2)
    for i, (x, y) in enumerate([(30, 40), (52, 30), (44, 58), (70, 44)]):
        paste(img, particle(art, "cut", i % 4), x, y, 2)
    stone = art.tex(MC + "block/cobblestone.png").copy()
    stone.alpha_composite(art.tex(MC + "block/destroy_stage_6.png"))
    paste(img, stone, 124, 48, 2)
    for i, (x, y) in enumerate([(118, 38), (150, 34), (160, 56), (132, 30)]):
        paste(img, particle(art, "rock_smash", i % 4), x, y, 2)
    return img


FIELD_MOVE_ORDER = ["headbutt", "burn", "surf", "cut", "flash", "freeze", "rock_smash", "decompose", "dig", "tailwind",
                    "telekinesis", "string_shot", "stone_edge", "spook", "outrage", "snatch", "magnet", "charm"]


def page_field_move_picker(art):
    """The move picker exactly as the screen draws it: real icons in a ring round the crosshair."""
    img = canvas()
    world(art, img, ground_top=64)
    layer = Image.new("RGBA", img.size, NAVY[:3] + (90,))
    img.alpha_composite(layer)
    atlas = art.tex(MOD + "gui/field_moves.png")
    cx, cy = W // 2, H // 2 + 2
    shown = ["flash", "tailwind", "charm", "string_shot", "magnet", "spook"]
    d = ImageDraw.Draw(img)
    for i, name in enumerate(shown):
        a = -math.pi / 2 + i * 2 * math.pi / len(shown)
        x = round(cx + 60 * math.cos(a)) - 20
        y = round(cy + 34 * math.sin(a)) - 20
        k = FIELD_MOVE_ORDER.index(name)
        icon = atlas.crop(((k % 6) * 20, (k // 6) * 20, (k % 6) * 20 + 20, (k // 6) * 20 + 20))
        if i == 0:
            d.rectangle([x - 2, y - 2, x + 41, y + 41], outline=GOLD, width=2)
        paste(img, icon, x, y, 2)
    d.rectangle([cx - 5, cy - 1, cx + 4, cy], fill=WHITE)
    d.rectangle([cx - 1, cy - 5, cx, cy + 4], fill=WHITE)
    return img


def page_rescues(art):
    img = canvas()
    world(art, img, ground_top=84)
    rubble = art.tex(MOD + "block/rescue_rubble.png")
    for x, y in [(46, 52), (114, 52), (46, 20)]:
        paste(img, rubble, x, y, 2)
    beam = particle(art, "rescue_beam", 0)
    for y in range(0, 60, 16):
        paste(img, beam, 88, y, 2)
    shadow(img, 96, 84, 14, 3)
    paste_c(img, art.substitute(2, yaw=15, pitch=8), 96, 85)
    for i, (x, y) in enumerate([(150, 30), (166, 46), (144, 52), (162, 22)]):
        paste(img, particle(art, "rock_smash", i % 4), x, y, 2)
    return img


def page_missions(art):
    img = canvas()
    hq = block_cubes(art.tex(MOD + "block/ranger_hq_top.png"), art.tex(MOD + "block/ranger_hq_side.png"),
                     art.tex(MOD + "block/ranger_hq_front.png"), art.tex(MOD + "block/ranger_hq_bottom.png"))
    block = gui_block(hq, 3)
    paste_c(img, block, 46, 96)
    vil = art.villager(2.5, yaw=-20)
    shadow(img, 124, 98, 16, 3)
    paste_c(img, vil, 124, 100)
    d = ImageDraw.Draw(img)
    d.rectangle([146, 8, 182, 34], fill=BLACK)
    d.rectangle([148, 6, 180, 36], fill=BLACK)
    d.rectangle([148, 8, 180, 34], fill=WHITE)
    d.polygon([(150, 34), (158, 34), (146, 44)], fill=WHITE)
    art.text(img, 162, 13, "!", rgb(0xE03A30), shadow=False)
    return img


def page_upgrades(art):
    """The Ranger HQ terminal's upgrade: styler + module = upgraded styler."""
    img = canvas()
    gui_panel(img, (4, 26, 188, 86))
    slot(img, 14, 36, 40)
    paste(img, art.styler_item(), 18, 40, 2)
    art.text(img, 60, 48, "+", rgb(0x404040), shadow=False)
    slot(img, 72, 36, 40)
    paste(img, art.tex(MOD + "item/styler_energy_module.png"), 76, 40, 2)
    d = ImageDraw.Draw(img)
    # Minecraft's crafting arrow.
    d.rectangle([118, 52, 130, 59], fill=SLOT_FILL)
    d.polygon([(130, 45), (139, 55), (130, 66)], fill=SLOT_FILL)
    slot(img, 144, 36, 40)
    paste(img, art.styler_item(), 148, 40, 2)
    durability_bar(img, 148, 40, 2, 1.0)
    sparkle(img, 176, 42, GOLD, 2)
    art.text(img, 14, 94, "Upgrade", WHITE)
    return img


def page_signs(art):
    img = canvas()
    vgrad(img, 0, H, NIGHT, NIGHT_LOW, 5)
    r = random.Random(10)
    d = ImageDraw.Draw(img)
    for _ in range(30):
        x, y = r.randrange(2, W - 2), r.randrange(2, H - 2)
        d.rectangle([x, y, x + 1, y + 1], fill=r.choice([WHITE, rgb(0xC8D8FF), rgb(0x8090C0)]))
    # The sign pad as the Sign screen draws it.
    x0, y0, x1, y1 = 44, 8, 148, 104
    d.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], fill=ACCENT)
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=rgb(0x0B1F2A))
    d.rectangle([x0, y0, x1, y1], fill=rgb(0x10263A))
    pts = [(56, 88), (76, 24), (96, 72), (116, 24), (136, 88)]
    d.line(pts, fill=rgb(0xC98A1E), width=6, joint="curve")
    d.line(pts, fill=GOLD, width=4, joint="curve")
    for x, y in pts:
        sparkle(img, x, y, WHITE, 2)
    return img


PAGES = {
    "styler": page_styler, "capturing": page_capturing, "browser": page_browser, "friends": page_friends,
    "assists": page_assists, "bosses": page_bosses, "partner": page_partner, "field_moves": page_field_moves,
    "field_move_picker": page_field_move_picker, "rescues": page_rescues, "missions": page_missions,
    "upgrades": page_upgrades, "signs": page_signs,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jars", required=True, help="comma-separated: Minecraft client jar, Cobblemon jar")
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("dir", nargs="?")
    args = ap.parse_args()
    art = Art(Assets(args.jars.split(",")))
    os.makedirs(OUT, exist_ok=True)
    images = {}
    for name, draw in PAGES.items():
        img = draw(art)
        ImageDraw.Draw(img).rectangle([0, 0, W - 1, H - 1], outline=INSET)
        img.save(os.path.join(OUT, name + ".png"))
        images[name] = img
    if args.cmd == "previews":
        os.makedirs(args.dir, exist_ok=True)
        for name, img in images.items():
            img.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(args.dir, name + ".png"))


if __name__ == "__main__":
    main()
