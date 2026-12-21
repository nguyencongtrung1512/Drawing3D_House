"""Chi tiết cho mô hình: vân vật liệu, lan can, nội thất, ký hiệu mặt bằng.

Được build.py gọi. Phân biệt:
  [BV] = có trên bản vẽ tay        [MH] = minh họa thêm, bản vẽ KHÔNG có
"""
import math

import bpy
import numpy as np
from mathutils import Vector

import __main__ as B      # dùng chung số đo, vật liệu và hàm dựng của build.py


# ============================================================ vân vật liệu (ảnh tạo bằng numpy, xuất được ra .glb)
def _image(name, rgb):
    h, w, _ = rgb.shape
    img = bpy.data.images.new(name, w, h)
    px = np.ones((h, w, 4), dtype=np.float32)
    px[..., :3] = np.clip(rgb, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def tex_planks(name, base, n=8, size=1024, contrast=0.10, seed=1):
    rng = np.random.default_rng(seed)
    out = np.empty((size, size, 3), dtype=np.float32)
    pw = size // n
    y = np.arange(size)
    for i in range(n):
        joint = rng.integers(0, size)
        grain = np.cumsum(rng.normal(0, 1, pw))
        grain = (grain - grain.mean()) / (np.ptp(grain) + 1e-6)
        wave = 0.03 * np.sin(2 * np.pi * (y / size * rng.integers(1, 4)) + rng.random() * 6)
        tone = np.where(((y - joint) % size) < size // 2, rng.normal(0, 1), rng.normal(0, 1)) * contrast * 0.6
        shade = 1 + tone[:, None] + wave[:, None] + grain[None, :] * contrast + rng.normal(0, .012, (size, pw))
        shade[:, :2] *= 0.62
        shade[np.isin((y - joint) % (size // 2), (0, 1))] *= 0.68
        out[:, i * pw:(i + 1) * pw] = np.array(base) * shade[..., None]
    return _image(name, out)


def tex_tiles(name, base, n=4, size=512, grout=0.8, noise=0.02, seed=2):
    rng = np.random.default_rng(seed)
    p = size // n
    size = n * p
    tone = np.kron(rng.normal(1, noise * 1.5, (n, n)), np.ones((p, p)))
    shade = tone + rng.normal(0, noise * 0.5, (size, size))
    idx = np.arange(size) % p
    line = np.isin(idx, (0, 1))
    shade[line, :] *= grout
    shade[:, line] *= grout
    return _image(name, np.array(base) * shade[..., None])


def textured(name, img, size_m, rough):
    """Vật liệu có vân; size_m = cạnh (m) mà một ảnh phủ."""
    m = B.material(name, (1, 1, 1), rough)
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nt.links.new(t.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    m["size_m"] = size_m
    return m


def make_materials():
    mat = B.material
    return {
        "wall": mat("Tuong_trang", (0.83, 0.81, 0.76)),
        "slab": mat("Be_tong", (0.50, 0.49, 0.47)),
        "wood": textured("San_go", tex_planks("van_go", (0.70, 0.51, 0.34)), 1.6, 0.45),
        "tile": textured("Gach_60", tex_tiles("gach_60", (0.86, 0.85, 0.82), 4), 2.4, 0.3),
        "wctile": textured("Gach_WC", tex_tiles("gach_wc", (0.66, 0.75, 0.77), 8, seed=4), 2.4, 0.3),
        "deck": textured("Gach_san_thuong", tex_tiles("gach_st", (0.74, 0.65, 0.55), 6, seed=5), 2.4, 0.6),
        "yard": textured("Gach_san", tex_tiles("gach_san", (0.62, 0.60, 0.57), 6, noise=0.05, seed=6), 2.4, 0.8),
        "clad": textured("Op_go", tex_planks("op_go", (0.53, 0.34, 0.20), 16, seed=8), 1.6, 0.5),
        "stone": textured("Op_da", tex_tiles("op_da", (0.40, 0.40, 0.41), 4, noise=0.06, seed=9), 2.4, 0.6),
        "roof": mat("Mai_xam", (0.20, 0.21, 0.23)),
        "stair": textured("Bac_thang", tex_planks("bac_go", (0.50, 0.33, 0.21), 8, seed=11), 1.6, 0.4),
        "door": textured("Cua_go", tex_planks("cua_go", (0.42, 0.26, 0.16), 8, seed=12), 1.6, 0.4),
        "glass": mat("Kinh", (0.45, 0.65, 0.72), 0.05, 0.35),
        "frame": mat("Khung", (0.04, 0.04, 0.045), 0.35),
        "text": mat("Chu", (0.012, 0.012, 0.015)),
        "white": mat("Son_trang", (0.88, 0.88, 0.87), 0.35),
        "cream": mat("Vai_kem", (0.74, 0.68, 0.58), 0.95),
        "sofa": mat("Vai_xam", (0.22, 0.27, 0.32), 0.95),
        "blue": mat("Vai_xanh", (0.16, 0.30, 0.38), 0.95),
        "rug": mat("Tham", (0.55, 0.50, 0.43), 1.0),
        "oak": mat("Go_soi", (0.47, 0.30, 0.16), 0.5),
        "steel": mat("Inox", (0.55, 0.56, 0.58), 0.25),
        "leaf": mat("La_cay", (0.09, 0.24, 0.06), 0.8),
        "pot": mat("Chau", (0.35, 0.33, 0.31), 0.8),
        "red": mat("Do_tho", (0.42, 0.06, 0.03), 0.5),
        "gold": mat("Vang", (0.75, 0.48, 0.10), 0.3),
        "car": mat("Son_xe", (0.30, 0.04, 0.04), 0.2),
        "card": mat("Thung", (0.50, 0.35, 0.19), 0.9),
    }


# ============================================================ dựng vật thể ghép từ khối đơn giản
class Item:
    """Gom nhiều khối thành MỘT object. Tọa độ cục bộ: lưng tựa tường tại y=0, mặt hướng +y.
    turn: 0 mặt hướng ra sau nhà (+Y) | 1 hướng trái (-X) | 2 hướng ra đường (-Y) | 3 hướng phải (+X)"""

    def __init__(self, name, col, x=0.0, y=0.0, z=0.0, turn=0):
        self.name, self.col, self.o, self.turn = name, col, (x, y, z), turn
        self.v, self.f, self.mi, self.mats = [], [], [], []

    def _add(self, verts, faces, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[self.turn]
        n = len(self.v)
        self.v += [(self.o[0] + x * c - y * s, self.o[1] + x * s + y * c, self.o[2] + z) for x, y, z in verts]
        self.f += [tuple(n + i for i in f) for f in faces]
        self.mi += [self.mats.index(mat)] * len(faces)
        return self

    def loft(self, a, b, mat):
        """Nối 2 vòng điểm a -> b (cùng số điểm, ngược chiều kim đồng hồ nhìn từ phía b)."""
        n = len(a)
        faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        return self._add(list(a) + list(b), faces, mat)

    def box(self, x0, y0, x1, y1, z0, z1, mat):
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return self.loft([(*p, z0) for p in r], [(*p, z1) for p in r], mat)

    def cyl(self, x, y, r, z0, z1, mat, r2=None, n=20):
        r2 = r if r2 is None else r2
        cs = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        return self.loft([(x + r * c, y + r * s, z0) for c, s in cs], [(x + r2 * c, y + r2 * s, z1) for c, s in cs], mat)

    def beam(self, p, q, t, mat):
        """Thanh vuông cạnh t nối 2 điểm bất kỳ."""
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))).normalized() * t / 2
        w = d.cross(u).normalized() * t / 2
        ring = [-u - w, u - w, u + w, -u + w]
        return self.loft([tuple(p + r) for r in ring], [tuple(q + r) for r in ring], mat)

    def ball(self, x, y, z, r, mat, seg=16, rings=10):
        vs, fs = [(x, y, z - r)], []
        for j in range(1, rings):
            a = math.pi * j / rings
            vs += [(x + r * math.sin(a) * math.cos(2 * math.pi * i / seg),
                    y + r * math.sin(a) * math.sin(2 * math.pi * i / seg), z - r * math.cos(a)) for i in range(seg)]
        vs.append((x, y, z + r))
        top = len(vs) - 1
        for i in range(seg):
            k = (i + 1) % seg
            fs.append((0, 1 + k, 1 + i))
            for j in range(rings - 2):
                a, b = 1 + j * seg, 1 + (j + 1) * seg
                fs.append((a + i, a + k, b + k, b + i))
            fs.append((top, top - seg + i, top - seg + k))
        return self._add(vs, fs, mat)

    def done(self, bevel=0.0):
        ob = B.mesh_obj(self.name, self.v, self.f, self.mats[0], self.col)
        for m in self.mats[1:]:
            ob.data.materials.append(m)
        ob.data.polygons.foreach_set("material_index", self.mi)
        B.world_uv(ob.data)
        for poly in ob.data.polygons:            # tán lá bo tròn mịn
            poly.use_smooth = self.mats[poly.material_index] == B.M["leaf"]
        if bevel:
            md = ob.modifiers.new("Bo_canh", "BEVEL")
            md.width, md.segments, md.limit_method, md.angle_limit = bevel, 2, "ANGLE", math.radians(40)
        return ob


# ============================================================ lan can, tay vịn, cổng
def glass_rail(name, axis, pos, a, b, z, h, col):
    """Lan can: gờ bê tông 12cm, kính, tay vịn inox. [MH] kiểu dáng"""
    M = B.M
    it = Item(name, col)

    def bar(s0, s1, t, za, zb, mat):
        if axis == "x":
            it.box(s0, pos - t / 2, s1, pos + t / 2, za, zb, mat)
        else:
            it.box(pos - t / 2, s0, pos + t / 2, s1, za, zb, mat)
    bar(a, b, B.TI, z, z + 0.12, M["wall"])
    bar(a, b, 0.016, z + 0.12, z + h - 0.05, M["glass"])
    bar(a, b, 0.06, z + h - 0.05, z + h, M["frame"])
    n = max(1, round((b - a) / 1.2))
    for i in range(n + 1):
        s = min(max(a + (b - a) * i / n, a + 0.02), b - 0.02)
        bar(s - 0.02, s + 0.02, 0.05, z + 0.12, z + h - 0.05, M["frame"])
    it.done()


def stair_rail(level, col):
    z0 = (level - 1) * B.H
    n0 = B.ST["so_bac_dan"] + 3
    it = Item(f"Thang_T{level}_lancan", col)
    x = B.XS0 + 0.04
    pts = []
    for i in range(B.N_MAIN):
        y, z = B.YL + (i + 0.5) * B.TREAD, z0 + (n0 + i) * B.RISE
        pts.append((y, z))
        it.beam((x, y, z), (x, y, z + 0.9), 0.018, B.M["frame"])
    it.beam((x, pts[0][0] - 0.1, pts[0][1] + 0.9 - 0.06), (x, pts[-1][0], pts[-1][1] + 0.9), 0.05, B.M["oak"])
    it.done()


def hole_guard(level, col):
    """Lan can quanh lỗ thang trên sàn tầng 2, 3; chừa 0.95m cuối để bước ra."""
    z, x, h = (level - 1) * B.H, B.XS0 - 0.03, 0.95
    it = Item(f"NT_lancan_lo_thang_T{level}", col)
    runs = [((x, B.YL), (x, B.YST - 0.95))]
    if level == 3:
        runs.append(((x, B.YL - 0.03), (B.XS1, B.YL - 0.03)))
    for (xa, ya), (xb, yb) in runs:
        n = max(2, round(math.dist((xa, ya), (xb, yb)) / 0.14))
        for i in range(n + 1):
            px, py = xa + (xb - xa) * i / n, ya + (yb - ya) * i / n
            it.beam((px, py, z), (px, py, z + h), 0.016, B.M["frame"])
        it.beam((xa, ya, z + h), (xb, yb, z + h), 0.05, B.M["oak"])
    it.done()


def gate(col, a, b, slope, z, h):
    it = Item("Rao_cong_sat", col)
    y = lambda x: x * slope + B.TI / 2
    n = round((b - a) / 0.12)
    for i in range(n + 1):
        x = a + (b - a) * i / n
        it.beam((x, y(x), z + 0.05), (x, y(x), z + h), 0.02, B.M["frame"])
    for zz in (0.08, h * 0.5, h):
        it.beam((a, y(a), z + zz), (b, y(b), z + zz), 0.045, B.M["frame"])
    it.done()


# ============================================================ đồ đạc
def bed(col, x, y, z, turn, w=1.6):
    M, h = B.M, w / 2
    it = Item("NT_giuong", col, x, y, z, turn)
    it.box(-h - .05, 0, h + .05, .07, 0, 1.0, M["oak"]).box(-h, .07, h, 2.07, .08, .28, M["oak"])
    it.box(-h + .02, .09, h - .02, 2.05, .28, .48, M["white"])
    it.box(-h - .01, .72, h + .01, 2.08, .30, .52, M["blue"]).box(-h - .01, .60, h + .01, .80, .47, .55, M["cream"])
    for s in (-1, 1):
        it.box(s * h / 2 - .30, .13, s * h / 2 + .30, .50, .48, .60, M["white"])
        cx = s * (h + .30)
        it.box(cx - .21, .02, cx + .21, .42, .05, .45, M["oak"])
        it.cyl(cx, .22, .05, .45, .62, M["steel"]).cyl(cx, .22, .13, .62, .82, M["cream"], .09)
    it.done(.018)


def wardrobe(col, x, y, z, turn, w=2.0):
    M = B.M
    it = Item("NT_tu_ao", col, x, y, z, turn)
    it.box(-w / 2, 0, w / 2, .57, 0, 2.2, M["oak"])
    n = max(2, round(w / .5))
    for i in range(n):
        a = -w / 2 + w * i / n
        it.box(a + .006, .57, a + w / n - .006, .59, .06, 2.18, M["white"])
        hx = a + (w / n - .05 if i % 2 == 0 else .05)
        it.box(hx - .008, .59, hx + .008, .61, .95, 1.25, M["frame"])
    it.done()


def sofa(col, x, y, z, turn, w=2.1):
    M, h = B.M, w / 2
    it = Item("NT_sofa", col, x, y, z, turn)
    it.box(-h + .03, .01, h - .03, .84, .09, .32, M["sofa"]).box(-h + .03, .01, h - .03, .22, .3, .80, M["sofa"])
    n = max(1, round((w - .36) / .75))
    for s in (-1, 1):
        it.box(min(s * h, s * (h - .18)), 0, max(s * h, s * (h - .18)), .85, .08, .58, M["sofa"])
    for i in range(n):
        a, d = -h + .18 + (w - .36) * i / n, (w - .36) / n
        it.box(a + .01, .2, a + d - .01, .87, .32, .46, M["sofa"])
        it.box(a + .04, .22, a + d - .04, .36, .46, .76, M["cream"] if i % 2 == 0 else M["blue"])
    it.done(.03)


def rug_table(col, x, y, z, rw, rl, tw=.6, tl=1.1):
    M = B.M
    Item("NT_tham", col, x, y, z).box(-rw / 2, -rl / 2, rw / 2, rl / 2, .008, .02, M["rug"]).done()
    it = Item("NT_ban_tra", col, x, y, z).box(-tw / 2, -tl / 2, tw / 2, tl / 2, .36, .40, M["oak"])
    for a in (-1, 1):
        for b in (-1, 1):
            it.box(a * (tw / 2 - .05) - .02, b * (tl / 2 - .05) - .02, a * (tw / 2 - .05) + .02, b * (tl / 2 - .05) + .02, .02, .36, M["frame"])
    it.cyl(0, .2, .07, .40, .52, M["white"], .05).ball(0, .2, .6, .11, M["leaf"])
    it.done()


def tv(col, x, y, z, turn, w=1.8):
    M = B.M
    it = Item("NT_ke_tivi", col, x, y, z, turn)
    it.box(-w / 2, 0, w / 2, .38, .12, .45, M["oak"]).box(-w / 2 + .02, .38, w / 2 - .02, .39, .15, .42, M["white"])
    it.box(-.62, .03, .62, .07, .72, 1.43, M["frame"])
    it.done(.006)


def chair(it, x, y, dx, dy, mat):
    """Ghế: (dx,dy) là hướng lưng ghế."""
    s = .21
    it.box(x - s, y - s, x + s, y + s, .42, .46, mat)
    for a in (-1, 1):
        for b in (-1, 1):
            it.box(x + a * .18 - .015, y + b * .18 - .015, x + a * .18 + .015, y + b * .18 + .015, 0, .42, B.M["frame"])
    cx, cy = x + dx * .19, y + dy * .19
    hx, hy = (.02, s) if dx else (s, .02)
    it.box(cx - hx, cy - hy, cx + hx, cy + hy, .5, .88, mat)


def dining(col, x, y, z, w=.85, l=1.5, name="NT_ban_an", umbrella=False):
    M = B.M
    it = Item(name, col, x, y, z)
    it.box(-w / 2, -l / 2, w / 2, l / 2, .71, .75, M["oak"])
    for a in (-1, 1):
        for b in (-1, 1):
            px, py = a * (w / 2 - .06), b * (l / 2 - .06)
            it.box(px - .025, py - .025, px + .025, py + .025, 0, .71, M["frame"])
            chair(it, a * (w / 2 + .12), b * l / 4, a, 0, M["cream"])
    if umbrella:
        it.cyl(0, 0, .025, .75, 2.3, M["steel"]).cyl(0, 0, 1.25, 2.0, 2.4, M["cream"], .03, 8)
    else:
        it.cyl(0, 0, .13, .75, .81, M["white"], .16)
    it.done(.006)


def desk(col, x, y, z, turn, w=1.2):
    M = B.M
    it = Item("NT_ban_lam_viec", col, x, y, z, turn)
    it.box(-w / 2, 0, w / 2, .5, .71, .75, M["oak"]).box(-w / 2, .02, -w / 2 + .38, .48, .08, .71, M["white"])
    it.box(w / 2 - .04, 0, w / 2, .5, 0, .71, M["oak"]).box(-.18, .08, .30, .10, .85, 1.15, M["frame"])
    it.box(.03, .07, .09, .12, .75, .87, M["frame"])
    chair(it, .1, .62, 0, 1, M["blue"])
    it.done()


def toilet(col, x, y, z, turn):
    W = B.M["white"]
    it = Item("NT_bon_cau", col, x, y, z, turn)
    it.box(-.19, 0, .19, .18, .36, .78, W).box(-.12, .1, .12, .5, 0, .36, W)
    it.cyl(0, .42, .20, .33, .43, W).box(-.18, .14, .18, .42, .325, .425, W)
    it.done(.015)


def basin(col, x, y, z, turn, w=.5):
    M = B.M
    it = Item("NT_lavabo", col, x, y, z, turn)
    it.box(-w / 2, 0, w / 2, .42, .45, .78, M["oak"]).box(-w / 2, 0, w / 2, .44, .78, .82, M["white"])
    it.cyl(0, .23, .15, .82, .90, M["white"], .18).box(-.012, .04, .012, .16, .98, 1.0, M["steel"])
    it.box(-.012, .03, .012, .06, .82, 1.0, M["steel"]).box(-w / 2, 0, w / 2, .015, 1.05, 1.42, M["glass"])
    it.done()


def shower(col, x0, y0, x1, y1, z, glass_axis, glass_pos, head):
    """Khu tắm đứng: khay, vách kính, sen."""
    M = B.M
    it = Item("NT_tam_dung", col, 0, 0, z)
    it.box(x0, y0, x1, y1, .008, .04, M["white"])
    if glass_axis == "x":
        it.box(x0 + (x1 - x0) * .45, glass_pos - .006, x1, glass_pos + .006, .04, 1.95, M["glass"])
    else:
        it.box(glass_pos - .006, y0, glass_pos + .006, y0 + (y1 - y0) * .55, .04, 1.95, M["glass"])
    it.beam((*head, .9), (*head, 2.05), .025, M["steel"]).cyl((x0 + x1) / 2, (y0 + y1) / 2, .1, 2.03, 2.05, M["steel"])
    it.beam((*head, 2.05), ((x0 + x1) / 2, (y0 + y1) / 2, 2.05), .02, M["steel"])
    it.done()


def plant(col, x, y, z, s=1.0):
    M = B.M
    it = Item("NT_cay", col, x, y, z)
    it.cyl(0, 0, .13 * s, 0, .32 * s, M["pot"], .18 * s).cyl(0, 0, .02, .32 * s, .6 * s, M["oak"], n=8)
    for i, (dx, dy, dz, r) in enumerate([(0, 0, .95, .24), (.15, .05, .72, .19), (-.13, .1, .75, .18), (0, -.15, .7, .18), (.05, .1, 1.15, .15)]):
        it.ball(dx * s, dy * s, dz * s, r * s, M["leaf"], 14, 8)
    it.done()


def kitchen(col):
    """[BV] Kệ bếp chạy suốt 6.5m dọc tường trái, bếp 2 lò. [MH] chậu rửa, hút mùi, tủ trên, tủ lạnh."""
    M, d = B.M, B.F1["ke_bep_sau"]
    x, a, b = B.TE, B.YS, B.YK - B.TE
    fr = .75                                   # tủ lạnh chiếm đầu dãy, sát phòng khách
    it = Item("NT_ke_bep", col)
    it.box(x, a + fr, x + d - .05, b, .1, .84, M["white"]).box(x, a + fr, x + d - .1, b, 0, .1, M["frame"])
    it.box(x, a + fr, x + d, b, .84, .88, M["stone"])
    n = round((b - a - fr) / .6)
    for i in range(1, n):
        y = a + fr + (b - a - fr) * i / n
        it.box(x + d - .05, y - .004, x + d - .045, y + .004, .12, .82, M["frame"])
    yb = B.YS + (B.YK - B.YS) * 0.57           # [BV] vị trí bếp
    it.box(x + .15, yb - .42, x + d - .15, yb + .42, .88, .895, M["frame"])
    for s in (-1, 1):
        it.cyl(x + d / 2, yb + s * .21, .13, .895, .915, M["steel"]).cyl(x + d / 2, yb + s * .21, .07, .915, .925, M["frame"])
    ys = b - 1.3                               # chậu rửa gần cửa sổ
    it.box(x + .15, ys - .4, x + d - .15, ys + .4, .88, .89, M["steel"])
    for s in (-1, 1):
        it.box(x + .2, ys + s * .19 - .16, x + d - .2, ys + s * .19 + .16, .89, .893, M["pot"])
    it.beam((x + .1, ys, .88), (x + .1, ys, 1.15), .025, M["steel"]).beam((x + .1, ys, 1.15), (x + .32, ys, 1.15), .025, M["steel"])
    it.done()
    f = Item("NT_tu_lanh", col).box(x, a + .06, x + .66, a + fr - .02, .03, 1.8, M["steel"])
    f.box(x + .66, a + .06, x + .67, a + fr - .02, 1.16, 1.17, M["frame"]).box(x + .66, a + .12, x + .69, a + .14, .7, 1.6, M["frame"]).done(.012)
    u = Item("NTcao_tu_bep", col)              # NTcao = ẩn khi vẽ mặt bằng
    for s0, s1 in ((a + fr, yb - .45), (yb + .45, b)):
        u.box(x, s0, x + .35, s1, 1.5, 2.2, M["white"])
        k = max(1, round((s1 - s0) / .6))
        for i in range(1, k):
            y = s0 + (s1 - s0) * i / k
            u.box(x + .35, y - .004, x + .353, y + .004, 1.5, 2.2, M["frame"])
    u.box(x, yb - .4, x + .45, yb + .4, 1.6, 1.68, M["steel"]).box(x, yb - .15, x + .25, yb + .15, 1.68, 2.3, M["steel"]).done()


def altar(col, x, y, z, turn, w=1.27):
    """[BV] vạch ngắn sát tường trước của PT -> hiểu là bàn thờ (cần xác nhận)."""
    M, h = B.M, w / 2
    it = Item("NT_ban_tho", col, x, y, z, turn)
    it.box(-h, 0, h, .55, 1.02, 1.08, M["red"]).box(-h + .05, .05, h - .05, .50, .55, 1.02, M["red"])
    for a in (-1, 1):
        for b in (.06, .46):
            it.box(a * (h - .06) - .035, b - .035, a * (h - .06) + .035, b + .035, 0, .6, M["red"])
        it.cyl(a * .42, .3, .035, 1.08, 1.3, M["gold"], .02).cyl(a * .25, .15, .06, 1.08, 1.25, M["white"], .04)
    it.cyl(0, .3, .06, 1.08, 1.2, M["gold"], .1).box(-.2, .02, .2, .05, 1.12, 1.6, M["gold"]).done()


def shelves(col, x, y, z, turn, w=1.2):
    M = B.M
    it = Item("NT_ke_kho", col, x, y, z, turn)
    for s in (-1, 1):
        for d in (.02, .38):
            it.box(s * w / 2 - .015, d - .015, s * w / 2 + .015, d + .015, 0, 1.9, M["frame"])
    for i, zz in enumerate((.15, .7, 1.25, 1.85)):
        it.box(-w / 2, 0, w / 2, .4, zz, zz + .025, M["steel"])
        if i < 3:
            it.box(-w / 2 + .06, .05, -.08, .35, zz + .025, zz + .33, M["card"])
            it.box(.0 + .05 * i, .06, .38 + .05 * i, .34, zz + .025, zz + .26, M["card"])
    it.done()


def washer(col, x, y, z, turn):
    M = B.M
    it = Item("NT_may_giat", col, x, y, z, turn)
    it.box(-.3, 0, .3, .58, .02, .86, M["white"]).box(-.28, .58, .28, .585, .72, .84, M["steel"])
    ring = lambda r, d: [(r * math.cos(a), d, .4 + r * math.sin(a)) for a in [2 * math.pi * i / 20 for i in range(20)]]
    it.loft(ring(.2, .60), ring(.2, .58), M["frame"]).done()


def car(col, x, y, z):
    """[MH] ô tô để thấy tỷ lệ gara. (x, y) = giữa đuôi xe phía đường; mũi xe hướng vào nhà."""
    M, w, l = B.M, .86, 4.1
    it = Item("NT_xe", col, x, y, z)

    def slab(sec, mat, hw0, hw1):
        # sec: 4 điểm (y, z) dưới-sau, dưới-trước, trên-trước, trên-sau
        (a, b, c, d) = sec
        it.loft([(-hw0, a[0], a[1]), (hw0, a[0], a[1]), (hw0, b[0], b[1]), (-hw0, b[0], b[1])],
                [(-hw1, d[0], d[1]), (hw1, d[0], d[1]), (hw1, c[0], c[1]), (-hw1, c[0], c[1])], mat)
    slab(((.05, .25), (l - .05, .25), (l, .62), (0, .62)), M["car"], w, w)
    slab(((0, .62), (l, .62), (l - .15, .84), (.03, .92)), M["car"], w, w - .04)
    slab(((.12, .90), (3.0, .86), (2.35, 1.42), (.5, 1.42)), M["frame"], w - .07, w - .2)
    slab(((.48, 1.42), (2.37, 1.42), (2.3, 1.47), (.6, 1.47)), M["car"], w - .19, w - .22)
    for s in (-1, 1):
        for yy in (.78, 3.25):
            pts = [2 * math.pi * i / 20 for i in range(20)]
            for r, d0, d1, m in ((.32, w - .2, w + .01, M["frame"]), (.2, w, w + .02, M["steel"])):
                a = [(s * d0, yy + r * math.cos(t), .32 + r * math.sin(t)) for t in pts]
                b = [(s * d1, yy + r * math.cos(t), .32 + r * math.sin(t)) for t in pts]
                it.loft(a, b, m) if s > 0 else it.loft(a[::-1], b[::-1], m)
        it.box(s * .62 - .15, l - .03, s * .62 + .15, l + .005, .6, .72, M["white"])
        it.box(s * .62 - .15, -.005, s * .62 + .15, .03, .66, .78, M["red"])
    it.done(.03)


def dry_rack(col, x, y, z):
    M = B.M
    it = Item("NT_gian_phoi", col, x, y, z)
    for s in (-.7, .7):
        it.beam((-.28, s, 0), (0, s, 1.4), .025, M["steel"]).beam((.28, s, 0), (0, s, 1.4), .025, M["steel"])
    it.beam((0, -.7, 1.4), (0, .7, 1.4), .03, M["steel"])
    for i, m in enumerate(("white", "blue", "cream")):
        it.box(-.012, -.55 + i * .4, .012, -.25 + i * .4, .75, 1.41, M[m])
    it.done()


def cabinet_by_stair(col):
    """[BV] ô nhỏ ~0.8 x 0.55m sát chân cầu thang, không ghi tên -> dựng thành tủ thấp (cần xác nhận)."""
    t, M = B.F1["o_canh_thang"], B.M
    it = Item("Tu_canh_thang", col)
    x0, x1, y0, y1 = B.W - t["rong"], B.XS1, B.YS - t["sau"], B.YS
    it.box(x0, y0, x1, y1, 0, .85, M["oak"]).box(x0 - .02, y0 - .02, x1, y1, .85, .88, M["stone"])
    it.box(x0 + .02, y0 - .01, (x0 + x1) / 2 - .004, y0, .08, .82, M["white"])
    it.box((x0 + x1) / 2 + .004, y0 - .01, x1 - .02, y0, .08, .82, M["white"]).done()


def furniture(cols):
    """[MH] Nội thất minh họa, trừ kệ bếp, bàn thờ. Tắt bằng chi_tiet.noi_that: false"""
    W, H, TE, TI, XR, NW = B.W, B.H, B.TE, B.TI, B.XR, B.NW
    L, Rr, t = TE, W - TE, TI / 2             # mặt trong tường trái / phải, nửa tường ngăn
    c, z = cols[1], .008
    ym = (B.YH + TE + B.YS) / 2 - .3
    sofa(c, Rr, ym, z, 1)
    rug_table(c, Rr - 1.45, ym, 0, 1.7, 2.3)
    tv(c, L, ym + .55, z, 3)
    dining(c, (TE + B.F1["ke_bep_sau"] + B.XS0) / 2 + .1, B.YS + 3.2, z)
    toilet(c, Rr, B.YST + 1.05, z, 1)
    basin(c, Rr - .3, B.YST + t, z, 0)
    y0 = B.YWC - TE - .8
    shower(c, B.XWC + t, y0, Rr, B.YWC - TE, z, "x", y0, (Rr - .02, y0 + .4))
    if B.C["chi_tiet"]["xe_o_to"]:
        car(c, W * .66, .75, B.Z_YARD)
    for x in (.45, 1.15, 1.85, 2.55):
        plant(c, x, B.YE - .4, B.Z_YARD, 1.0 + .25 * math.sin(x * 5))
    plant(c, .4, .5, B.Z_YARD, 1.2)
    plant(c, F1w() + .3, B.YH - .3, B.Z_YARD, .9)

    c, z = cols[2], H + .008
    for x, s in ((.35, 1.0), (W - .35, .9)):
        plant(c, x, B.Y2B + .35, z, s)
    b = Item("NT_ban_ghe_BC", c, 1.45, (B.Y2B + B.Y2F) / 2, z).cyl(0, 0, .25, .66, .69, B.M["oak"]).cyl(0, 0, .02, 0, .66, B.M["frame"])
    chair(b, -.55, 0, -1, 0, B.M["cream"])
    chair(b, .55, 0, 1, 0, B.M["cream"])
    b.done()
    bed(c, L, (B.Y2F + TE + B.YS) / 2 - .1, z, 3, 1.8)
    wardrobe(c, Rr, B.YS - t - 1.1, z, 1, 2.0)
    desk(c, Rr, B.Y2F + TE + 1.75, z, 1, 1.1)
    sofa(c, L + .95, B.Y2S - t, z, 2, 1.75)
    rug_table(c, L + .95, B.Y2S - 1.6, H, 1.7, 1.5, .9, .55)
    tv(c, L + .9, B.YS + t, z, 0, 1.5)
    if B.F2["o_goc_la_wc"]:
        ya, yb = B.Y2S + t, B.Y2S + B.ND - t
        shower(c, L, ya, L + .8, yb, z, "y", L + .8, (L + .02, (ya + yb) / 2))
        toilet(c, L + 1.2, yb, z, 2)
        basin(c, L + 1.2, ya, z, 0)
    bed(c, L, (B.Y2S + B.ND + t + B.Y2E - TE) / 2, z, 3)
    wardrobe(c, Rr, B.Y2E - TE - 1.15, z, 1, 1.8)

    c, z = cols[3], 2 * H + .008
    altar(c, L + .75, B.YS + TE / 2, z, 0)
    shelves(c, L, (B.YPT + B.YKHO) / 2, z, 3)
    bed(c, L, (B.YKHO + B.ND + t + B.Y3E - TE) / 2, z, 3)
    wardrobe(c, Rr, B.Y3E - TE - 1.15, z, 1, 1.8)
    desk(c, (L + XR) / 2, B.YKHO + t, z, 0, 1.3)
    plant(c, XR + .35, B.YS + .45, z, 1.1)
    bn = Item("NT_ghe_dai", c, XR + t, B.YKHO + B.ND / 2, z, 3).box(-.55, 0, .55, .38, .38, .44, B.M["oak"])
    bn.box(-.5, .03, -.44, .35, 0, .38, B.M["frame"]).box(.44, .03, .5, .35, 0, .38, B.M["frame"]).done()
    washer(c, Rr, B.YG + .42, z, 1)
    basin(c, Rr, B.YG + 1.0, z, 1, .45)
    dining(c, 1.75, (B.Y2B + B.YS) / 2 - .2, z, .85, 1.3, "NT_ban_ngoai_troi", True)
    dry_rack(c, W - .75, B.YG - 1.2, z)
    for x, y in ((.4, B.Y2B + .4), (1.2, B.Y2B + .35), (W - .4, B.Y2B + .4), (.4, B.YS - .5), (1.3, B.YS - .45)):
        plant(c, x, y, z, 1.0 + .25 * math.sin(x * 7 + y))


def F1w():
    return B.F1["bac_them"]["rong"]


# ============================================================ ký hiệu mặt bằng (chỉ để render mặt bằng)
def text_mesh(name, body, size, loc, rot, col, mat, font, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    if font:
        cu.font = font
    cu.body, cu.size, cu.align_x, cu.align_y = body, size, align, "CENTER"
    tmp = bpy.data.objects.new("tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    me.materials.clear()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler = loc, (0, 0, rot)
    ob.visible_shadow = False
    col.objects.link(ob)
    return ob


def flat(name, rgb):
    """Vật liệu phát sáng phẳng cho nét vẽ, không phụ thuộc ánh sáng."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, o = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs["Color"].default_value = (*rgb, 1)
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


class Plan:
    """Nét vẽ trên mặt bằng. Ảnh: ngang = trục Y (đường bên trái), lên = -X, giống bản vẽ."""

    def __init__(self, level, font):
        self.z, self.font = (level - 1) * B.H + 4.8, font       # cao hơn tay vịn thang
        self.col = B.collection(f"MatBang_T{level}")
        self.ink, self.dim_c, self.paper = flat("Net_den", (.01, .01, .012)), flat("Net_kt", (.02, .12, .35)), flat("Giay", (.93, .93, .91))
        self.lines = Item(f"Net_T{level}", self.col)

    def line(self, p, q, mat=None, t=.022):
        d = Vector((q[0] - p[0], q[1] - p[1]))
        if d.length < 1e-5:
            return
        n = Vector((-d.y, d.x)).normalized() * t / 2
        r = [(p[0] - n.x, p[1] - n.y), (p[0] + n.x, p[1] + n.y), (q[0] + n.x, q[1] + n.y), (q[0] - n.x, q[1] - n.y)]
        r = r[::-1]
        self.lines.loft([(*a, self.z) for a in r], [(*a, self.z + .002) for a in r], mat or self.ink)

    def text(self, s, x, y, size=.27, rot=math.pi / 2, mat=None, align="CENTER"):
        return text_mesh("Chu_mb", s, size, (x, y, self.z + .01), rot, self.col, mat or self.ink, self.font, align)

    def label(self, name, sub, x, y, size):
        a = self.text(name, x - size * .55, y, size)
        b = self.text(sub, x + size * .62, y, size * .78)
        half = max(a.dimensions.x, b.dimensions.x) / 2 + .09     # nền trắng cho dễ đọc
        self.lines.box(x - size * 1.15, y - half, x + size * 1.15, y + half, self.z - .004, self.z - .002, self.paper)

    def arrow(self, pts, mat=None, t=.035):
        for p, q in zip(pts, pts[1:]):
            self.line(p, q, mat, t)
        d = (Vector(pts[-1]) - Vector(pts[-2])).normalized()
        for s in (-1, 1):
            w = Vector((d.x * math.cos(2.6) - s * d.y * math.sin(2.6), s * d.x * math.sin(2.6) + d.y * math.cos(2.6))) * .24
            self.line(pts[-1], (pts[-1][0] + w.x, pts[-1][1] + w.y), mat, t)

    def dim(self, axis, pos, a, b, side=-1, note="", size=.25):
        """Đường kích thước. axis 'y': dọc nhà tại x=pos; 'x': ngang nhà tại y=pos."""
        P = (lambda s, o=0: (pos + o, s)) if axis == "y" else (lambda s, o=0: (s, pos + o))
        self.line(P(a), P(b), self.dim_c)
        for s in (a, b):
            self.line(P(s, -.13), P(s, .13), self.dim_c)
            k = .08
            self.line(P(s - k, -k if axis == "x" else k), P(s + k, k if axis == "x" else -k), self.dim_c, .035)
        val = f"{abs(b - a):.2f}".rstrip("0").rstrip(".").replace(".", ",") + " m"
        x, y = P((a + b) / 2, side * .23)
        if size < .25:                             # kích thước nằm trong phòng: lót nền giấy
            u, v = (.13, .3) if axis == "y" else (.3, .13)
            self.lines.box(x - u, y - v, x + u, y + v, self.z - .004, self.z - .002, self.paper)
        self.text(f"({val})" if note else val, x, y, size, math.pi / 2 if axis == "y" else math.pi, self.dim_c)

    def stair(self):
        """[BV] vạch từng bậc thang."""
        x0, x1, a, b = B.XS0, B.XS1, B.YS + B.TI / 2, B.YL
        n = B.ST["so_bac_dan"]
        xa = x0 - B.ST["dai_bac_dan"]
        for i in range(n + 1):
            x = xa + (x0 - xa) * i / n
            self.line((x, a), (x, b), t=.014)
        self.line((xa, a), (x0, a), t=.014)
        self.line((xa, b), (x0, b), t=.014)
        self.line((x0, b), (x1, a), t=.014)
        self.steps()

    def steps(self):
        for i in range(B.N_MAIN + 1):
            y = B.YL + i * B.TREAD
            self.line((B.XS0, y), (B.XS1, y), t=.014)
        self.line((B.XS0, B.YL), (B.XS0, B.YST), t=.014)

    def door(self, d):
        axis, pos, s0, s1, t, hinge, side = d
        h, e = (s0, s1) if hinge == "a" else (s1, s0)
        w, sg = s1 - s0, 1 if hinge == "a" else -1
        base = pos + side * t / 2
        P = (lambda s, o: (s, base + side * o)) if axis == "x" else (lambda s, o: (base + side * o, s))
        self.line(P(h, 0), P(h, w), t=.045)
        pts = [P(h + sg * w * math.cos(a), w * math.sin(a)) for a in [math.pi / 2 * i / 14 for i in range(15)]]
        for p, q in zip(pts, pts[1:]):
            self.line(p, q, t=.014)


def plans(R, font):
    out = {}
    W = B.W
    xs = (B.XS0 + B.XS1) / 2
    ya = B.YS + B.ST["dai_chieu_nghi"] / 2
    for lv in (1, 2, 3):
        p = Plan(lv, font)
        for d in B.DOORS:
            if d[0] == lv:
                p.door(d[1:])
        for rid, label, rects, kind in R[lv]:
            if kind != "stair":
                x, y, size = B.label_pos(rid, rects)
                p.label(label, f"{B.room_area(rid, rects):.1f} m²".replace(".", ","), x, y, size)
        up, dn = -.75, W + .75
        if lv == 1:
            e = B.YH - B.F1["san_truoc_phai"]
            for a, b in ((0, B.YH), (B.YH, B.YS), (B.YS, B.YK), (B.YK, B.YE)):
                p.dim("y", up, a, b)
            p.dim("y", up - .75, B.YH, B.YK)
            for a, b in ((e, B.YH), (B.YH, B.YS), (B.YS, B.YST), (B.YST, B.YWC)):
                p.dim("y", dn, a, b, 1)
            p.dim("x", B.YE + .5, 0, W, 1)
            p.dim("x", B.YH - B.F1["bac_them"]["sau"] - .2, 0, F1w(), -1, size=.22)
        elif lv == 2:
            for a, b in ((B.Y2B, B.Y2F), (B.Y2F, B.YS), (B.YS, B.Y2S), (B.Y2S, B.Y2E)):
                p.dim("y", up, a, b)
            for a, b in ((B.Y2F, B.YS), (B.YS, B.YST), (B.YST, B.Y2E)):
                p.dim("y", dn, a, b, 1)
            p.dim("x", B.Y2S - .22, 0, B.NW, -1, size=.22)
            p.dim("y", B.NW + .22, B.Y2S, B.Y2S + B.ND, 1, size=.22)
        else:
            p.dim("y", up, B.Y2B, B.YS, note="suy ra")
            for a, b in ((B.YS, B.YPT), (B.YPT, B.YKHO), (B.YKHO, B.Y3E)):
                p.dim("y", up, a, b)
            for a, b in ((B.YG, B.YS), (B.YS, B.YST), (B.YST, B.Y3E)):
                p.dim("y", dn, a, b, 1)
            p.dim("x", B.YKHO - .2, 0, B.XR, -1, size=.22)
        if lv > 1:
            p.dim("x", B.Y2B - .5, 0, W, -1)
            p.dim("x", B.Y2E + .5, 0, W, 1)
        # mũi tên cầu thang [BV]
        if lv < 3:
            p.stair()
            p.arrow([(B.XS0 - B.ST["dai_bac_dan"] - .1, ya), (xs, ya), (xs, B.YST - .5)])
            p.text("LÊN", xs - .28, B.YST - 1.2, .2)
        else:
            p.steps()
            p.arrow([(xs, B.YST - .5), (xs, B.YL + .2)])
            p.text("XUỐNG", xs - .28, B.YST - 1.3, .2)
            p.arrow([(xs - .3, B.YS + .75), (xs - .3, B.YS - .45)])     # [BV] mũi tên ra khu giặt / sân thượng
        p.text(f"MẶT BẰNG TẦNG {lv}", W + 1.75, -.6, .42, align="LEFT")
        p.lines.box(-30, -40, 40, 60, (lv - 1) * B.H - 5, (lv - 1) * B.H - 4.9, p.paper)
        p.lines.done().visible_shadow = False
        p.col.hide_render = p.col.hide_viewport = True
        out[lv] = p.col
    return out


def surroundings():
    """[MH] nền đất, vỉa hè, đường: chỉ để render, không xuất .glb."""
    col = B.collection("BoiCanh")
    z = B.Z_YARD - .12
    M = B.M
    grass = B.material("Nen", (.50, .52, .47))
    road = B.material("Duong", (.13, .13, .14))
    base = B.box("Nen_dat", -80, -1.8, 85, 100, z - .1, z, grass, col)
    B.box("Via_he", -80, -1.8, 85, 0, z, z + .1, M["slab"], col)
    B.box("Mat_duong", -80, -40, 85, -1.8, z - .1, z - .02, road, col)
    for i in range(-10, 12):
        B.box("Vach_duong", i * 3.0, -5.1, i * 3.0 + 1.6, -4.95, z - .02, z - .015, M["white"], col)
    return col, base
