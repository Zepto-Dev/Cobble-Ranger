"""A tiny software renderer for Minecraft-style box models, used to draw game things exactly as they look in game.

Models are lists of cubes in Java model space (y down, front faces -z, the model's right side is -x) with Java
box UVs. Bedrock geometry (Cobblemon .geo.json) is converted on load. Rendering is orthographic with nearest
texture sampling and per-face shading, so the result is crisp pixel art of the real model and texture.
"""
import io
import json
import math
import zipfile

import numpy as np
from PIL import Image


class Assets:
    """Reads textures and models from game jars (Minecraft client jar, Cobblemon jar) and the mod's resources."""

    def __init__(self, jars, resources="src/main/resources"):
        self.zips = [zipfile.ZipFile(j) for j in jars if j]
        self.resources = resources

    def read(self, path):
        import os
        local = os.path.join(self.resources, path)
        if os.path.exists(local):
            with open(local, "rb") as f:
                return f.read()
        for z in self.zips:
            try:
                return z.read(path)
            except KeyError:
                pass
        raise FileNotFoundError(path)

    def texture(self, path):
        img = Image.open(io.BytesIO(self.read(path))).convert("RGBA")
        if path.startswith("assets/") and "/textures/block/" in path and img.height > img.width:
            img = img.crop((0, 0, img.width, img.width))  # first frame of an animated texture
        return img

    def json(self, path):
        return json.loads(self.read(path))


def rot_matrix(rx, ry, rz):
    """Java ModelPart rotation (radians), applied Z, then Y, then X, to points in the part's space."""
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


class Cube:
    def __init__(self, frm, size, uv, inflate=0.0, mirror=False, transforms=(), tex_size=(64, 64), texture=None):
        self.frm, self.size, self.uv = np.array(frm, float), np.array(size, float), uv
        self.inflate, self.mirror = inflate, mirror
        self.transforms = list(transforms)  # [(pivot, matrix)] innermost first
        self.tex_size = tex_size
        self.texture = texture  # per-cube texture override (layered models)

    def faces(self):
        """Yields (corners[4] in model space, uv rect (u0, v0, u1, v1)); corners map to uv TL, TR, BR, BL."""
        x0, y0, z0 = self.frm - self.inflate
        x1, y1, z1 = self.frm + self.size + self.inflate
        w, h, d = self.size
        u, v = self.uv
        P = lambda x, y, z: np.array([x, y, z], float)
        right = (P(x0, y0, z1), P(x0, y0, z0), P(x0, y1, z0), P(x0, y1, z1))  # -x, back -> front
        left = (P(x1, y0, z0), P(x1, y0, z1), P(x1, y1, z1), P(x1, y1, z0))   # +x, front -> back
        front = (P(x0, y0, z0), P(x1, y0, z0), P(x1, y1, z0), P(x0, y1, z0))
        back = (P(x1, y0, z1), P(x0, y0, z1), P(x0, y1, z1), P(x1, y1, z1))
        top = (P(x0, y0, z1), P(x1, y0, z1), P(x1, y0, z0), P(x0, y0, z0))
        bottom = (P(x0, y1, z0), P(x1, y1, z0), P(x1, y1, z1), P(x0, y1, z1))
        rects = {
            "right": (u, v + d, u + d, v + d + h), "front": (u + d, v + d, u + d + w, v + d + h),
            "left": (u + d + w, v + d, u + 2 * d + w, v + d + h), "back": (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h),
            "top": (u + d, v, u + d + w, v + d), "bottom": (u + d + w, v, u + d + 2 * w, v + d),
        }
        quads = {"right": right, "front": front, "left": left, "back": back, "top": top, "bottom": bottom}
        if self.mirror:
            rects["right"], rects["left"] = rects["left"], rects["right"]
            for k in rects:
                a, b, c, e = rects[k]
                rects[k] = (c, b, a, e)
        for k, q in quads.items():
            pts = []
            for p in q:
                for pivot, m in self.transforms:
                    p = m @ (p - pivot) + pivot
                pts.append(p)
            yield k, pts, rects[k]


def bedrock_cubes(geo, pose=None, hidden=()):
    """Converts a bedrock .geo.json (first geometry) to Java-space cubes.

    pose adds rotations (degrees, bedrock axes) per bone, e.g. frame 0 of an idle animation; bones whose name
    contains any string in `hidden` (and their children) are left out."""
    pose = pose or {}
    g = geo["minecraft:geometry"][0]
    tw, th = g["description"]["texture_width"], g["description"]["texture_height"]
    bones = {b["name"]: b for b in g["bones"]}

    def chain(name):
        out = []
        while name:
            b = bones[name]
            r = [a + c for a, c in zip(b.get("rotation", [0, 0, 0]), pose.get(name, [0, 0, 0]))]
            if any(r):
                px, py, pz = b.get("pivot", [0, 0, 0])
                m = rot_matrix(math.radians(r[0]), math.radians(-r[1]), math.radians(-r[2]))
                out.append((np.array([-px, 24 - py, pz], float), m))
            name = b.get("parent")
        return out

    def is_hidden(name):
        while name:
            if any(h in name for h in hidden):
                return True
            name = bones[name].get("parent")
        return False

    cubes = []
    for b in g["bones"]:
        if is_hidden(b["name"]):
            continue
        tr = chain(b["name"])
        for c in b.get("cubes", []):
            ox, oy, oz = c["origin"]
            w, h, d = c["size"]
            ctr = list(tr)
            if c.get("rotation"):
                px, py, pz = c.get("pivot", [0, 0, 0])
                r = c["rotation"]
                ctr.insert(0, (np.array([-px, 24 - py, pz], float),
                               rot_matrix(math.radians(r[0]), math.radians(-r[1]), math.radians(-r[2]))))
            cubes.append(Cube((-(ox + w), 24 - (oy + h), oz), (w, h, d), c.get("uv", [0, 0]), c.get("inflate", 0.0),
                              c.get("mirror", False), ctr, (tw, th)))
    return cubes


def render(cubes, texture, scale, yaw=0.0, pitch=0.0, light=True, shading=None):
    """Renders cubes orthographically; returns an RGBA image cropped to the model, `scale` pixels per model unit.

    yaw turns the model (degrees, positive shows more of its left side), pitch tilts the view down onto it.
    shading maps a face name to a brightness instead of the default lighting.
    """
    view = rot_matrix(math.radians(pitch), 0, 0) @ rot_matrix(0, math.radians(yaw), 0)
    polys = []
    for cube in cubes:
        tex = cube.texture if cube.texture is not None else texture
        tw, th = cube.tex_size
        kx, ky = tex.width / tw, tex.height / th
        for name, pts, rect in cube.faces():
            sp = [view @ p for p in pts]
            polys.append((name, sp, rect, tex, kx, ky))
    allp = np.array([p for _, sp, _, _, _, _ in polys for p in sp])
    minx, miny = allp[:, 0].min(), allp[:, 1].min()
    maxx, maxy = allp[:, 0].max(), allp[:, 1].max()
    Wd, Ht = int(math.ceil((maxx - minx) * scale)) + 2, int(math.ceil((maxy - miny) * scale)) + 2
    color = np.zeros((Ht, Wd, 4), np.uint8)
    depth = np.full((Ht, Wd), np.inf)
    lvec = np.array([0.35, -1.0, -0.75])
    lvec /= np.linalg.norm(lvec)
    for name, sp, rect, tex, kx, ky in polys:
        o = (sp[0] - [minx, miny, 0]) * [scale, scale, 1] + [1, 1, 0]
        a = (sp[1] - sp[0]) * [scale, scale, 1]
        b = (sp[3] - sp[0]) * [scale, scale, 1]
        det = a[0] * b[1] - a[1] * b[0]
        if abs(det) < 1e-6:
            continue
        n = np.cross(sp[1] - sp[0], sp[3] - sp[0])
        nn = np.linalg.norm(n)
        if nn < 1e-9:
            continue
        n /= nn
        # Faces whose normal points away are skipped unless the face is a flat plane (zero-thickness cubes).
        corners = np.array([o, o + a, o + a + b, o + b])
        x0, x1 = int(max(0, math.floor(corners[:, 0].min()))), int(min(Wd, math.ceil(corners[:, 0].max())))
        y0, y1 = int(max(0, math.floor(corners[:, 1].min()))), int(min(Ht, math.ceil(corners[:, 1].max())))
        if x1 <= x0 or y1 <= y0:
            continue
        ys, xs = np.mgrid[y0:y1, x0:x1] + 0.5
        dx, dy = xs - o[0], ys - o[1]
        s = (dx * b[1] - dy * b[0]) / det
        t = (a[0] * dy - a[1] * dx) / det
        inside = (s >= 0) & (s < 1) & (t >= 0) & (t < 1)
        if not inside.any():
            continue
        z = o[2] + s * a[2] + t * b[2]
        u0, v0, u1, v1 = rect
        tu = (u0 + s * (u1 - u0)) * kx
        tv = (v0 + t * (v1 - v0)) * ky
        tui = np.clip(np.floor(tu).astype(int), 0, tex.width - 1)
        tvi = np.clip(np.floor(tv).astype(int), 0, tex.height - 1)
        texarr = np.asarray(tex)
        texel = texarr[tvi, tui]
        ok = inside & (texel[..., 3] > 0) & (z < depth[y0:y1, x0:x1])
        if shading:
            br = shading.get(name, 1.0)
        elif light:
            facing = n if n[2] < 0 else -n  # light the side we see
            br = 0.62 + 0.38 * max(0.0, float(np.dot(facing, -lvec)))
            if name == "top":
                br = max(br, 0.95)
        else:
            br = 1.0
        rgbv = np.clip(texel[..., :3].astype(float) * br, 0, 255).astype(np.uint8)
        region = color[y0:y1, x0:x1]
        region[ok, :3] = rgbv[ok]
        region[ok, 3] = 255
        depth[y0:y1, x0:x1][ok] = z[ok]
    img = Image.fromarray(color, "RGBA")
    bbox = img.getbbox()
    return img.crop(bbox) if bbox else img


def java_villager(textures):
    """The vanilla villager model (VillagerModel), arms folded, with the given 64x64 texture layers composited."""
    tex = textures[0].copy()
    for t in textures[1:]:
        tex.alpha_composite(t)
    arms = [(np.array([0, 3, -1.0]), rot_matrix(-0.75, 0, 0))]
    head = [(np.array([0, 0, 0.0]), np.eye(3))]
    nose = [(np.array([0, -2, 0.0]), np.eye(3))]
    cubes = [
        Cube((-4, -10, -4), (8, 10, 8), (0, 0), transforms=head),
        Cube((-4, -10, -4), (8, 10, 8), (32, 0), inflate=0.51, transforms=head),
        Cube((-1, -3, -6), (2, 4, 2), (24, 0), transforms=nose),
        Cube((-4, 0, -3), (8, 12, 6), (16, 20)),
        Cube((-4, 0, -3), (8, 20, 6), (0, 38), inflate=0.5),
        Cube((-8, 0, -2), (4, 8, 4), (44, 22), transforms=[(np.array([0, 3, -1.0]), rot_matrix(-0.75, 0, 0))]),
        Cube((4, 0, -2), (4, 8, 4), (44, 22), mirror=True, transforms=arms),
        Cube((-4, 4, -2), (8, 4, 4), (40, 38), transforms=arms),
        Cube((-4, 12, -2), (4, 12, 4), (0, 22)),
        Cube((0, 12, -2), (4, 12, 4), (0, 22), mirror=True),
    ]
    # Java offsets the arms/legs by their pivots; the boxes above are already in model space except the arms,
    # whose boxes are relative to the pivot (0, 3, -1).
    for c in cubes[5:8]:
        c.frm = c.frm + np.array([0, 3, -1.0])
    return cubes, tex


def java_player(skin, arm_pose=None):
    """The vanilla player model (wide arms) with its outer layer."""
    cubes = []

    def part(boxes, pivot=(0, 0, 0), rot=(0, 0, 0)):
        pv = np.array(pivot, float)
        tr = [(pv, rot_matrix(*rot))]
        for frm, size, uv, inf in boxes:
            cubes.append(Cube(np.array(frm) + pv, size, uv, inf, transforms=tr))

    part([((-4, -8, -4), (8, 8, 8), (0, 0), 0), ((-4, -8, -4), (8, 8, 8), (32, 0), 0.5)])
    part([((-4, 0, -2), (8, 12, 4), (16, 16), 0), ((-4, 0, -2), (8, 12, 4), (16, 32), 0.25)])
    ra = arm_pose or (0, 0, 0)
    part([((-3, -2, -2), (4, 12, 4), (40, 16), 0), ((-3, -2, -2), (4, 12, 4), (40, 32), 0.25)], (-5, 2, 0), ra)
    part([((-1, -2, -2), (4, 12, 4), (32, 48), 0), ((-1, -2, -2), (4, 12, 4), (48, 48), 0.25)], (5, 2, 0))
    part([((-2, 0, -2), (4, 12, 4), (0, 16), 0), ((-2, 0, -2), (4, 12, 4), (0, 32), 0.25)], (-1.9, 12, 0))
    part([((-2, 0, -2), (4, 12, 4), (16, 48), 0), ((-2, 0, -2), (4, 12, 4), (0, 48), 0.25)], (1.9, 12, 0))
    return cubes


def block_cubes(top, side, front=None, bottom=None):
    """A full block with per-face textures, for the inventory (GUI) view."""
    faces = {"top": top, "bottom": bottom or top, "front": front or side, "left": side, "right": side, "back": side}
    out = []
    for name, tex in faces.items():
        c = _FaceCube(name, tex)
        out.append(c)
    return out


class _FaceCube(Cube):
    """One face of a 16x16x16 block with its own texture."""

    def __init__(self, face, tex):
        super().__init__((-8, -8, -8), (16, 16, 16), (0, 0), tex_size=(16, 16), texture=tex)
        self.face = face

    def faces(self):
        for name, pts, _ in super().faces():
            if name == self.face:
                yield name, pts, (0, 0, 16, 16)


def gui_block(cubes, scale):
    """A block as the inventory draws it: 30 degrees down, turned 45 degrees, MC's fixed face shading."""
    return render(cubes, None, scale, yaw=225 - 180, pitch=30,
                  shading={"top": 1.0, "front": 0.8, "left": 0.6, "right": 0.6, "back": 0.8, "bottom": 0.5})


def tinted(img, rgbv):
    """Multiplies a texture by a tint colour, as Minecraft does for grass, leaves and dyed layers."""
    arr = np.asarray(img).astype(float)
    arr[..., :3] *= np.array(rgbv[:3]) / 255.0
    return Image.fromarray(arr.astype(np.uint8), "RGBA")
