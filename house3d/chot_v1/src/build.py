"""Dựng mô hình nhà 3 tầng từ config.yaml.

Chạy:  .venv\\Scripts\\python.exe build.py            (thêm --no-render để bỏ qua render,
        --chi-mat-bang để chỉ render lại mặt bằng)

Trục X: trái -> phải. Trục Y: từ mặt đường (sân trước) -> sau nhà. Trục Z: lên.
Vị trí CỬA ĐI / CỬA SỔ trong file này là "vị trí ước lượng", trừ cửa PN2 (nét đậm trên bản vẽ).
Vân vật liệu, lan can, nội thất, ký hiệu mặt bằng: xem chi_tiet.py
"""
import math
import sys
from pathlib import Path

import bpy
import yaml
from mathutils import Vector

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
C = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))

G, F1, F2, F3, ST = (C[k] for k in ("gia_dinh", "tang1", "tang2", "tang3", "cau_thang"))
W = C["chieu_rong"]
H = G["cao_tang"]
TE, TI, TS = G["day_tuong_ngoai"], G["day_tuong_trong"], G["day_san"]
DOOR, WIN = G["cua_di"], G["cua_so"]
WALL_H = H - TS                      # tường cao đến đáy sàn tầng trên

# ---------- Các mốc theo trục Y (tính từ số đo) ----------
YH = F1["san_truoc_trai"]            # mặt tiền tầng 1
YS = YH + F1["phong_khach"]          # chân cầu thang - TRỤC GIÓNG giữa các tầng
YK = YS + F1["bep"]                  # tường sau tầng 1
YE = YK + F1["san_sau"]              # cuối đất
YST = YS + ST["dai_vung"]            # hết vùng cầu thang
YWC = YST + F1["wc_sau"]
XWC = W - F1["wc_rong"]
Y2F = YS - F2["pn1"]                 # tường mặt tiền tầng 2
Y2B = Y2F - F2["ban_cong"]           # mép ban công
Y2S = YS + F2["p_shc"]
Y2E = Y2S + F2["pn2"]
NW, ND = F2["o_goc"]["rong"], F2["o_goc"]["sau"]
YPT = YS + F3["pt"]
YKHO = YPT + F3["kho"]
Y3E = YKHO + F3["pnd"]
YG = YS - F3["giat"]
XR = F3["rong_pt_kho"]

# ---------- Cầu thang ----------
XS0 = W - TE - ST["rong"]            # mép trái cầu thang
XS1 = W - TE                         # mép phải = mặt trong tường phải
N_RISE = round(H / ST["cao_bac"])
RISE = H / N_RISE
YL = YS + ST["dai_chieu_nghi"]       # bắt đầu vế chính
N_MAIN = N_RISE - ST["so_bac_dan"] - 2 - 1
TREAD = min(ST["mat_bac"], (YST - YL) / N_MAIN)

Z_YARD = -G["nen_cao"]               # mặt sân thấp hơn nền nhà
DOORS = []                           # (tầng, trục, vị trí, đầu, cuối, dày, bản lề, phía mở) để vẽ mặt bằng
WARNINGS, ERRORS = [], []


# ============================================================ tiện ích Blender
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, rgb, rough=0.8, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        m.blend_method = "BLEND"
    m.diffuse_color = (*rgb, alpha)
    return m


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def mesh_obj(name, verts, faces, mat, col):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(mat)
    world_uv(me)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def world_uv(me):
    """UV theo mét ngoài đời để vân gỗ / gạch đúng tỷ lệ ở mọi khối."""
    uv = me.uv_layers.active or me.uv_layers.new(name="UV")
    for poly in me.polygons:
        k = me.materials[poly.material_index].get("size_m", 1.0)
        n = [abs(c) for c in poly.normal]
        a, b = (0, 1) if n[2] >= max(n[0], n[1]) else ((1, 2) if n[0] > n[1] else (0, 2))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co[a] / k, co[b] / k)


def prism(name, pts, z0, z1, mat, col):
    """Lăng trụ đứng từ đa giác pts (ngược chiều kim đồng hồ)."""
    n = len(pts)
    verts = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh_obj(name, verts, faces, mat, col)


def box(name, x0, y0, x1, y1, z0, z1, mat, col):
    if x1 - x0 < 1e-4 or y1 - y0 < 1e-4 or z1 - z0 < 1e-4:
        return None
    return prism(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat, col)


def subtract(rect, hole):
    """Hình chữ nhật trừ đi lỗ -> danh sách hình chữ nhật còn lại."""
    x0, y0, x1, y1 = rect
    a, b, c, d = hole
    a, c, b, d = max(a, x0), min(c, x1), max(b, y0), min(d, y1)
    if a >= c or b >= d:
        return [rect]
    parts = [(x0, y0, x1, b), (x0, d, x1, y1), (x0, b, a, d), (c, b, x1, d)]
    return [p for p in parts if p[2] - p[0] > 1e-6 and p[3] - p[1] > 1e-6]


def wall(name, axis, pos, a, b, t, z0, h, col, openings=(), skin=None):
    """Tường thẳng. axis='x': chạy theo X tại y=pos; 'y': chạy theo Y tại x=pos.
    pos = tim tường. openings = [(tâm, rộng, bệ, cao, 'door'|'window', bản lề, phía mở)].
    skin = vật liệu ốp khác tường trắng."""
    def seg(s0, s1, za, zb, mat=skin or M["wall"], thick=t, tag="", off=0.0):
        lo, hi = pos + off - thick / 2, pos + off + thick / 2
        if axis == "x":
            box(name + tag, s0, lo, s1, hi, za, zb, mat, col)
        else:
            box(name + tag, lo, s0, hi, s1, za, zb, mat, col)

    cur = a
    for center, width, sill, oh, kind, hinge, side in sorted(openings):
        s0, s1 = center - width / 2, center + width / 2
        if s0 < cur - 1e-6 or s1 > b + 1e-6:
            ERRORS.append(f"{name}: {kind} tại {center:.2f} (rộng {width}) không nằm vừa trong tường")
            continue
        oh = min(oh, h - sill)
        seg(cur, s0, z0, z0 + h)
        seg(s0, s1, z0, z0 + sill)
        seg(s0, s1, z0 + sill + oh, z0 + h)
        top = z0 + sill + oh
        fw, ft = 0.05, t + 0.03                  # khuôn cửa
        fm = M["door"] if kind == "door" else M["frame"]
        for u0, u1, za, zb in ((s0, s0 + fw, z0 + sill, top), (s1 - fw, s1, z0 + sill, top), (s0 + fw, s1 - fw, top - fw, top)):
            seg(u0, u1, za, zb, fm, ft, "_khuon")
        if kind == "door":
            DOORS.append((round(z0 / H) + 1, axis, pos, s0, s1, t, hinge, side))
            seg(s0 + fw, s1 - fw, z0 + 0.01, top - fw, M["door"], 0.04, "_cua")
            hx = s1 - 0.14 if hinge == "a" else s0 + 0.14
            seg(hx - 0.05, hx + 0.05, z0 + 0.98, z0 + 1.01, M["steel"], 0.12, "_cua")
        else:
            seg(s0 + fw, s1 - fw, z0 + sill, z0 + sill + fw, fm, ft, "_khuon")
            seg(s0 + fw, s1 - fw, z0 + sill + fw, top - fw, M["glass"], 0.02, "_kinh")
            seg(center - 0.025, center + 0.025, z0 + sill + fw, top - fw, M["frame"], 0.05, "_khung")
        cur = s1
    seg(cur, b, z0, z0 + h)


# vị trí ước lượng: hàm tạo lỗ cửa
def door(center, width=None, hinge="a", side=1):
    """hinge: bản lề ở đầu 'a' (tọa độ nhỏ) hay 'b'; side: mở về phía + hay - của trục vuông góc."""
    return (center, width or DOOR["rong"], 0.0, DOOR["cao"], "door", hinge, side)


def window(center, width=None):
    return (center, width or WIN["rong"], WIN["be_cua"], WIN["cao"], "window", "a", 1)


def parapet(name, axis, pos, a, b, z0, col, h=None):
    wall(name, axis, pos, a, b, TI, z0, h or G["cao_lan_can"], col)


def front_rail(name, z, col):
    if C["chi_tiet"]["lan_can_kinh"]:
        ct.glass_rail(name, "x", Y2B + TI / 2, TI, W - TI, z, G["cao_lan_can"], col)
        for x in (0, W - TI):
            box(name + "_tru", x, Y2B, x + TI, Y2B + TI, z, z + G["cao_lan_can"], M["wall"], col)
    else:
        parapet(name, "x", Y2B + TI / 2, 0, W, z, col)


# ============================================================ danh sách phòng
def rooms():
    """{tầng: [(id, nhãn, [rect...], loại)]}  loại: in | out | yard | stair"""
    stair = ("CauThang", "Cầu thang", [(XS0, YS, W, YST)], "stair")
    r1 = [
        ("Gara", "Gara / Sân", [(0, 0, W, YH)], "yard"),
        ("PK", "PK", [(0, YH, W, YS)], "in"),
        ("Bep", "Bếp", [(0, YS, XWC, YK), (XWC, YS, XS0, YST)], "in"),
        ("WC1", "WC", [(XWC, YST, W, YWC)], "in"),
        ("San", "Sân", [(0, YK, XWC, YE), (XWC, YWC, W, YE)], "yard"),
        stair,
    ]
    pshc = [(0, YS, XS0, Y2S), (NW, Y2S, XS0, Y2S + ND)]
    pn2 = [(0, Y2S + ND, W, Y2E)]
    r2 = [
        ("BanCong", "Ban công", [(0, Y2B, W, Y2F)], "out"),
        ("PN1", "PN1", [(0, Y2F, W, YS)], "in"),
        ("PSHC", "P.SHC", pshc, "in"),
        ("PN2", "PN2", pn2, "in"),
        stair,
    ]
    if F2["o_goc_la_wc"]:
        r2.append(("WC2", "WC", [(0, Y2S, NW, Y2S + ND)], "in"))
    else:
        pn2.append((0, Y2S, NW, Y2S + ND))
    r3 = [
        ("SanThuong", "Sân thượng", [(0, Y2B, XS0, YS), (XS0, Y2B, W, YG)], "out"),
        ("Giat", "Giặt", [(XS0, YG, W, YS)], "in"),
        ("PT", "PT", [(0, YS, XR, YPT)], "in"),
        ("Kho", "Kho", [(0, YPT, XR, YKHO)], "in"),
        ("Sanh", "Sảnh", [(XR, YS, XS0, YKHO + ND)], "in" if F3["sanh_co_mai"] else "out"),
        ("PNd", "PNd", [(0, YKHO, XR, Y3E), (XR, YKHO + ND, W, Y3E)], "in"),
        stair,
    ]
    return {1: r1, 2: r2, 3: r3}


# ============================================================ sàn, mái
def floor_outline(level):
    if level == 1:
        return [(0, YH, W, YK), (XWC, YK, W, YWC)]
    return [(0, Y2B, W, Y2E if level == 2 else Y3E)]


STAIR_HOLE = (XS0, YL, XS1, YST)     # lỗ thang trên sàn tầng 2, 3


def build_slabs(cols, R):
    for level in (1, 2, 3):
        z = (level - 1) * H
        col = cols[level]
        for rect in floor_outline(level):
            parts = [rect] if level == 1 else subtract(rect, STAIR_HOLE)
            for p in parts:
                box(f"San_T{level}", *p, z - TS if level > 1 else Z_YARD - TS, z, M["slab"], col)
        for rid, _, rects, kind in R[level]:
            if kind in ("yard", "stair"):
                continue
            mat = M["wood"]
            if rid.startswith(("WC", "Giat")):
                mat = M["wctile"]
            elif rid in ("Bep", "PK"):
                mat = M["tile"]
            elif kind == "out" or rid == "Sanh":
                mat = M["deck"]
            for p in rects:
                box(f"LatSan_{rid}_T{level}", *p, z, z + 0.008, mat, col)
    # sân trước: hình thang theo 2 số đo; sân sau
    prism("San_truoc", [(0, 0), (W, YH - F1["san_truoc_phai"]), (W, YH), (0, YH)], Z_YARD - TS, Z_YARD,
          M["yard"], cols[1])
    for p in [(0, YK, XWC, YE), (XWC, YWC, W, YE)]:
        box("San_sau", *p, Z_YARD - TS, Z_YARD, M["yard"], cols[1])


def build_roof(col, R):
    """Mái bằng (bê tông) che các phòng 'in' và cầu thang tầng 3. Sân thượng để trống."""
    z = 3 * H
    for rid, _, rects, kind in R[3]:
        if kind == "out":
            continue
        for p in rects:
            box(f"Mai_{rid}", *p, z - TS, z, M["roof"], col)
    t, k = TI, 0.3                       # gờ mái theo chu vi và quanh ô trống
    for i, r in enumerate([(0, YS, t, Y3E), (W - t, YG, W, Y3E), (t, Y3E - t, W - t, Y3E), (t, YS, XR, YS + t),
                           (XS0, YG, W - t, YG + t), (XS0, YG + t, XS0 + t, YS)]):
        box("Mai_go", *r, z, z + k, M["wall"], col)
    if not F3["sanh_co_mai"]:
        for r in [(XR - t, YS + t, XR, YKHO + ND), (XS0, YS, XS0 + t, YKHO + ND), (XR - t, YKHO + ND, XS0 + t, YKHO + ND + t)]:
            box("Mai_go", *r, z, z + 0.15, M["wall"], col)


# ============================================================ tường + cửa (vị trí ước lượng)
def build_floor1(col):
    z, h, e = 0.0, WALL_H, TE / 2
    wall("T1_trai", "y", e, YH, YK, TE, z, h, col)
    wall("T1_phai", "y", W - e, YH, YWC, TE, z, h, col)
    # cửa chính nằm tại bậc thềm 2m bên trái
    wall("T1_mattien", "x", YH + e, TE, W - TE, TE, z, h, col,
         [door(F1["bac_them"]["rong"] / 2 + TE / 2 - 0.1), window(3.5)], M["stone"])
    wall("T1_sau", "x", YK - e, TE, XWC, TE, z, h, col,
         [window(1.6), door(2.85, hinge="b", side=1)])
    wall("T1_wc_trai", "y", XWC, YST, YWC, TI, z, h, col, [door(YST + 0.6, hinge="a", side=-1)])
    wall("T1_wc_truoc", "x", YST, XWC, W - TE, TI, z, h, col)
    wall("T1_wc_sau", "x", YWC - e, XWC - TI / 2, W - TE, TE, z, h, col,
         [(XWC + (F1["wc_rong"] - TE) / 2, 0.5, 1.6, 0.5, "window", "a", 1)])
    # tường rào sân; cổng rộng 3m ở mặt đường
    rh, zy = G["cao_tuong_rao"], Z_YARD
    slope = (YH - F1["san_truoc_phai"]) / W
    parapet("Rao_truoc_trai", "y", TI / 2, TI, YH, zy, col, rh)
    parapet("Rao_truoc_phai", "y", W - TI / 2, YH - F1["san_truoc_phai"] + TI, YH, zy, col, rh)
    for a, b in [(0, 1.0), (W - 1.0, W)]:
        prism("Rao_cong", [(a, a * slope), (b, b * slope), (b, b * slope + TI), (a, a * slope + TI)],
              zy, zy + rh, M["wall"], col)
    ct.gate(col, 1.0, W - 1.0, slope, zy, rh)
    parapet("Rao_sau_trai", "y", TI / 2, YK, YE, zy, col, rh)
    parapet("Rao_sau_phai", "y", W - TI / 2, YWC, YE, zy, col, rh)
    parapet("Rao_sau", "x", YE - TI / 2, TI, W - TI, zy, col, rh)
    # bậc thềm 2 cấp, bo góc phải như bản vẽ
    bt = F1["bac_them"]
    for i, (w, d, r) in enumerate([(bt["rong"], bt["sau"], 0.35), (bt["rong"] * 0.78, bt["sau"] / 2, 0.22)]):
        y0 = YH - d
        arc = [(w - r + r * math.sin(a), y0 + r - r * math.cos(a)) for a in [math.pi / 2 * k / 10 for k in range(11)]]
        prism("Bac_them", [(TI, y0)] + arc + [(w, YH), (TI, YH)], zy, zy * (1 - i) / 2, M["deck"], col)
    box("Bac_cua_sau", 2.3, YK, XWC - TI / 2, YK + 0.35, zy, zy / 2, M["deck"], col)
    ct.kitchen(col)
    ct.cabinet_by_stair(col)


def build_floor2(col):
    z, h, e = H, WALL_H, TE / 2
    wall("T2_trai", "y", e, Y2F, Y2E, TE, z, h, col)
    wall("T2_phai", "y", W - e, Y2F, Y2E, TE, z, h, col)
    wall("T2_mattien", "x", Y2F + e, TE, W - TE, TE, z, h, col, [window(1.4, 1.6), door(3.6, hinge="b")], M["clad"])
    wall("T2_sau", "x", Y2E - e, TE, W - TE, TE, z, h, col, [window(1.45), window(3.55)])
    front_rail("LC2_truoc", z, col)
    parapet("LC2_trai", "y", TI / 2, Y2B + TI, Y2F, z, col)
    parapet("LC2_phai", "y", W - TI / 2, Y2B + TI, Y2F, z, col)
    wall("T2_pn1_shc", "x", YS, TE, W - TE, TI, z, h, col, [door(2.6, hinge="b", side=-1)])
    # vách gấp khúc giữa P.SHC và PN2
    wall("T2_goc_ngang", "x", Y2S, TE, NW, TI, z, h, col)
    wall("T2_goc_doc", "y", NW, Y2S, Y2S + ND, TI, z, h, col,
         [door(Y2S + ND / 2)] if F2["o_goc_la_wc"] else [])
    if F2["o_goc_la_wc"]:
        wall("T2_wc_sau", "x", Y2S + ND, TE, NW, TI, z, h, col)
    wall("T2_shc_pn2", "x", Y2S + ND, NW, W - TE, TI, z, h, col, [door(F2["cua_pn2_tam"], hinge="b")])   # [BV] nét đậm trên vách


def build_floor3(col):
    z, h, e = 2 * H, WALL_H, TE / 2
    wall("T3_trai", "y", e, YS - e, Y3E, TE, z, h, col)
    wall("T3_phai", "y", W - e, YG - TI / 2, Y3E, TE, z, h, col)
    # tường ngăn sân thượng: cửa đi từ chân thang ra khu giặt
    wall("T3_truoc", "x", YS, TE, W - TE, TE, z, h, col,
         [window((XR + XS0) / 2 + 0.05), door((XS0 + XS1) / 2, hinge="b", side=1)])
    wall("T3_sau", "x", Y3E - e, TE, W - TE, TE, z, h, col, [window(1.45), window(3.55)])
    wall("T3_pt_kho", "x", YPT, TE, XR, TI, z, h, col)
    wall("T3_pt_kho_doc", "y", XR, YS + e, YKHO, TI, z, h, col,
         [door((YS + e + YPT) / 2), door((YPT + YKHO) / 2, hinge="b")])
    wall("T3_goc_ngang", "x", YKHO, TE, XR, TI, z, h, col)
    wall("T3_goc_doc", "y", XR, YKHO, YKHO + ND, TI, z, h, col)
    wall("T3_pnd", "x", YKHO + ND, XR, W - TE, TI, z, h, col, [door(F2["cua_pn2_tam"], hinge="b")])   # ước lượng: thẳng cửa PN2
    wall("T3_giat_truoc", "x", YG, XS0, W - TE, TI, z, h, col)
    wall("T3_giat_doc", "y", XS0, YG, YG + 0.6, TI, z, h, col)
    # lan can sân thượng
    front_rail("ST_truoc", z, col)
    parapet("ST_trai", "y", TI / 2, Y2B + TI, YS - e, z, col)
    parapet("ST_phai", "y", W - TI / 2, Y2B + TI, YG - TI / 2, z, col)


# ============================================================ cầu thang
def build_stair(level, col):
    z0 = (level - 1) * H
    n_dan = ST["so_bac_dan"]
    run = ST["dai_bac_dan"] / n_dan
    xa = XS0 - ST["dai_bac_dan"]
    name = f"Thang_T{level}-{level + 1}"

    def step(pts, k):                # bậc thứ k: mặt bậc cao k*RISE
        bottom = z0 if k <= n_dan + 2 else z0 + (k - 1) * RISE - 0.12
        prism(f"{name}_bac{k:02d}", pts, bottom, z0 + k * RISE, M["stair"], col)

    for i in range(n_dan):           # bậc dẫn đi theo +X
        x = xa + i * run
        step([(x, YS + TI / 2), (x + run, YS + TI / 2), (x + run, YL), (x, YL)], i + 1)
    pivot = (XS0, YL)                # 2 bậc chéo ở góc rẽ
    step([(XS0, YS + TI / 2), (XS1, YS + TI / 2), pivot], n_dan + 1)
    step([pivot, (XS1, YS + TI / 2), (XS1, YL)], n_dan + 2)
    for i in range(N_MAIN):          # vế chính đi theo +Y
        y = YL + i * TREAD
        step([(XS0, y), (XS1, y), (XS1, y + TREAD), (XS0, y + TREAD)], n_dan + 3 + i)
    y = YL + N_MAIN * TREAD          # chiếu tới, bằng mặt sàn tầng trên
    box(f"{name}_chieutoi", XS0, y, XS1, YST - TI / 2, z0 + H - 0.12, z0 + H, M["stair"], col)


# ============================================================ nhãn phòng
def area(rects):
    return sum((x1 - x0) * (y1 - y0) for x0, y0, x1, y1 in rects)


def gara_area():
    return W * (F1["san_truoc_trai"] + F1["san_truoc_phai"]) / 2


def room_area(rid, rects):
    return gara_area() if rid == "Gara" else area(rects)


def label_pos(rid, rects):
    """Chỗ đặt nhãn: giữa phòng, có dịch để tránh đồ đạc. Trả về (x, y, cỡ chữ)."""
    x0, y0, x1, y1 = max(rects, key=lambda r: area([r]))
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    size = min(0.32, (x1 - x0) / 4.5, (y1 - y0) / 4.8)
    at = {
        "Gara": (1.2, YH * 0.42), "PK": (W * 0.40, y - 0.75), "Bep": (2.1, YS + 1.25), "San": (1.75, y),
        "BanCong": (W * 0.52, y), "PN1": (W * 0.64, y + 0.1), "PSHC": (2.75, YS + 2.1), "PN2": (W * 0.62, y + 0.55),
        "SanThuong": (W * 0.70, y - 0.9), "PT": (x + 0.35, y + 0.35), "Kho": (x + 0.25, y - 0.2), "PNd": (W * 0.62, y + 0.3),
        "Giat": (x + 0.05, y + 0.2), "Sanh": (x + 0.25, y),
    }
    if rid == "PNd":                     # nhánh lớn của chữ L là phần phía sau
        return W * 0.62, YKHO + ND + (Y3E - YKHO - ND) / 2 + 0.55, 0.32
    return (*at.get(rid, (x, y)), size)


def build_labels(cols, R, font):
    for level, items in R.items():
        for rid, label, rects, kind in items:
            x, y, size = label_pos(rid, rects)
            z = Z_YARD + 0.01 if kind == "yard" else (level - 1) * H + 0.022
            empty = bpy.data.objects.new(f"Room_{rid}_T{level}", None)
            empty.location = (x, y, z)
            empty.empty_display_size = 0.3
            empty["ten_phong"] = label
            empty["dien_tich_m2"] = round(room_area(rid, rects), 2)
            cols[level].objects.link(empty)
            if kind != "stair":
                ct.text_mesh(f"Label_{rid}_T{level}", f"{label}\n{room_area(rid, rects):.1f} m²", size,
                             (x, y, z), math.pi / 2, cols[level], M["text"], font)


# ============================================================ kiểm tra
def check(R):
    def near(a, b, msg, tol=0.02):
        if abs(a - b) > tol:
            WARNINGS.append(f"{msg}: tính được {a:.2f}, bản vẽ ghi {b:.2f}")

    near(F1["phong_khach"] + F1["bep"], F1["tong_nha_ghi"], "Tầng 1: PK + Bếp")
    near(F2["p_shc"] + ND, ST["dai_vung"], "Tầng 2: P.SHC + ô góc phải bằng vùng thang")
    near(F2["pn2"] - ND, F2["pn2_canh_phai_ghi"], "Tầng 2: cạnh phải PN2")
    near(F3["pt"] + F3["kho"], F2["p_shc"], "Tầng 3: PT + Kho so với P.SHC tầng 2")
    near(F3["pt"] + F3["kho"] + F3["pnd"], F2["p_shc"] + F2["pn2"], "Tầng 3 và tầng 2: chiều dài phần sau")
    if F1["san_truoc_trai"] != F1["san_truoc_phai"]:
        WARNINGS.append(f"Sân trước: 2 cạnh lệch nhau {abs(F1['san_truoc_trai'] - F1['san_truoc_phai']):.2f}m "
                        "-> dựng thành hình thang (cần xác nhận)")
    if YH - Y2B > 0.01:
        WARNINGS.append(f"Tầng 2, 3 đua ra trước mặt tiền tầng 1 {YH - Y2B:.2f}m (cần xác nhận; cần kết cấu đỡ)")
    if Y2E > YK:
        WARNINGS.append(f"Tầng 2, 3 đua ra sau tường bếp {Y2E - YK:.2f}m (cần xác nhận)")
    if TREAD < ST["mat_bac"] - 1e-6:
        WARNINGS.append(f"Cầu thang không đủ chỗ: mặt bậc bị thu còn {TREAD:.3f}m")
    top = YST - (YL + N_MAIN * TREAD)
    if top < 0.8:
        WARNINGS.append(f"Chiếu tới cầu thang chỉ còn {top:.2f}m (nên >= 0.8m) - kiểm tra tại công trường")

    for level, items in R.items():
        flat = [(rid, r) for rid, _, rects, _ in items for r in rects]
        for rid, (x0, y0, x1, y1) in flat:
            if x1 <= x0 or y1 <= y0:
                ERRORS.append(f"Tầng {level}: phòng {rid} có kích thước âm/bằng 0")
        for i, (a, ra) in enumerate(flat):
            for b, rb in flat[i + 1:]:
                ov = (max(0, min(ra[2], rb[2]) - max(ra[0], rb[0]))
                      * max(0, min(ra[3], rb[3]) - max(ra[1], rb[1])))
                if ov > 1e-4:
                    ERRORS.append(f"Tầng {level}: {a} chồng lấn {b} ({ov:.2f} m²)")
        # phòng phải phủ kín sàn
        indoor = [r for rid, _, rects, kind in items if kind != "yard" for r in rects]
        gap = area(floor_outline(level)) - area(indoor)
        if abs(gap) > 0.01:
            ERRORS.append(f"Tầng {level}: tổng phòng lệch diện tích sàn {gap:+.2f} m²")


def report(R):
    print("\n================ BẢNG DIỆN TÍCH (đo theo mép ngoài / tim tường) ================")
    totals = {"in": 0.0, "out": 0.0, "stair": 0.0, "yard": 0.0}
    for level, items in R.items():
        print(f"\nTầng {level}")
        sub = dict.fromkeys(totals, 0.0)
        for rid, label, rects, kind in items:
            a = room_area(rid, rects)
            sub[kind] += a
            note = {"out": "ngoài trời", "yard": "sân, không tính sàn", "stair": "thang"}.get(kind, "")
            print(f"  {label:<14}{a:8.2f} m²  {note}")
        for k in totals:
            totals[k] += sub[k]
        print(f"  -> Sàn tầng {level}: {sub['in'] + sub['out'] + sub['stair']:.2f} m² "
              f"(trong đó ngoài trời {sub['out']:.2f})")
    san = totals["in"] + totals["out"] + totals["stair"]
    print(f"\nTỔNG diện tích sàn 3 tầng : {san:.2f} m²")
    print(f"  - có mái/trong nhà      : {totals['in'] + totals['stair']:.2f} m² (gồm thang)")
    print(f"  - ban công, sân thượng, ô trống mái: {totals['out']:.2f} m²")
    print(f"Sân trước + sân sau       : {totals['yard']:.2f} m²")
    print(f"Cầu thang: {N_RISE} bậc mỗi tầng, cao bậc {RISE:.3f}m, mặt bậc {TREAD:.3f}m, rộng {ST['rong']}m")
    print("\n---------------- KIỂM TRA ----------------")
    for w in WARNINGS:
        print("  [CẢNH BÁO]", w)
    for er in ERRORS:
        print("  [LỖI]", er)
    if not ERRORS:
        print("  Không có phòng chồng lấn; các phòng phủ kín sàn từng tầng.")


# ============================================================ camera, render
def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.72, 0.82, 0.95, 1)
    bg.inputs["Strength"].default_value = 0.6
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 2.6
    sun.color = (1, 0.94, 0.85)
    sun.angle = math.radians(2)
    ob = bpy.data.objects.new("Sun", sun)
    ob.rotation_euler = (math.radians(48), 0, math.radians(28))
    sc.collection.objects.link(ob)


def camera(name, location, rotation, scale):
    cam = bpy.data.cameras.new(name)
    cam.type = "ORTHO"
    cam.ortho_scale = scale
    ob = bpy.data.objects.new(name, cam)
    ob.location, ob.rotation_euler = location, rotation
    bpy.context.scene.collection.objects.link(ob)
    return ob


def render(cam, path, size):
    if "--chi-mat-bang" in sys.argv and not path.name.startswith("top_view"):
        return
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def iso_camera(name="Cam_iso", target=None, scale=23.5, elev=None, side=1):
    # isometric nhìn từ phía trước - trên; side=1 bên phải, -1 bên trái
    elev, azim = elev or math.atan(1 / math.sqrt(2)), math.radians(45) * side
    target = Vector(target or (W / 2, YE / 2, 4.1))
    d = Vector((math.sin(azim) * math.cos(elev), -math.cos(azim) * math.cos(elev), math.sin(elev)))
    return camera(name, target + d * 60, (math.pi / 2 - elev, 0, azim), scale)


def street_camera():
    ob = camera("Cam_mat_tien", (W + 6.5, -10.5, 4.6), (0, 0, 0), 1)
    ob.data.type, ob.data.lens = "PERSP", 30
    ob.rotation_euler = (Vector((W / 2, 5.0, 4.4)) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def render_all(cols, roof, plan_cols, ground):
    ground_col, ground_ob = ground
    sun = bpy.data.objects["Sun"]
    bg = bpy.context.scene.world.node_tree.nodes["Background"].inputs["Strength"]
    texts = [o for c in cols.values() for o in c.objects if o.name.startswith("Label")]
    for o in texts:                      # ảnh ngoại thất không cần chữ trên sàn
        o.hide_render = True
    render(iso_camera(), OUT / "isometric.png", (1800, 1560))
    render(street_camera(), OUT / "phoi_canh_mat_tien.png", (1800, 1300))
    for o in texts:
        o.hide_render = False
    roof.hide_render = True
    iso_sun, sky = sun.rotation_euler.copy(), bg.default_value
    for level in (1, 2, 3):
        z0 = (level - 1) * H
        for k, col in cols.items():
            col.hide_render = k != level
        tmp = None
        if level == 3:                   # tầng 3: cho thấy thang đi lên từ tầng 2
            tmp = collection("tmp_thang")
            for o in [o for o in cols[2].objects if o.name.startswith("Thang")]:
                tmp.objects.link(o)
        # phối cảnh cắt: hạ tường còn 1.1m để nhìn vào trong
        for o in ground_col.objects:
            o.hide_render = level > 1 and o is not ground_ob
        ground_ob.location = (0, 0, 0) if level == 1 else (0, -40, z0 - TS - Z_YARD + 0.10)
        upper = [o for o in cols[level].objects if o.name.startswith("NTcao")]
        for o in upper:
            o.hide_render = True
        undo = cut_plan(cols[level], z0 + 1.1, M["slab"])
        flip = [o for o in cols[level].objects if level > 1 and o.name.startswith("Label")]
        for o in flip:                   # nhìn từ bên trái: xoay chữ để không bị ngược
            o.rotation_euler.z += math.pi
        mid = YE / 2 if level == 1 else (Y2B + Y2E) / 2
        render(iso_camera(f"Cam_cat_T{level}", (W / 2, mid, z0), 21 if level == 1 else 17.5, math.radians(48),
                          1 if level == 1 else -1),
               OUT / f"cat_tang{level}.png", (1800, 1500))
        undo()
        for o in flip:
            o.rotation_euler.z -= math.pi
        # mặt bằng: cắt tường ở cao 1.5m, có kích thước và ký hiệu; trái ảnh = mặt đường (như bản vẽ)
        ground_col.hide_render = True
        plan_cols[level].hide_render = False
        labels = [o for o in cols[level].objects if o.name.startswith(("Label", "NTcao")) or "_cua" in o.name]
        for o in labels:
            o.hide_render = True
        sun.rotation_euler = (math.radians(14), 0, math.radians(28))   # nghiêng nhẹ để không lóa mặt bóng
        sun.data.energy, bg.default_value = 1.15, 0.5
        undo = cut_plan(cols[level], z0 + 1.5, M["text"])
        cam = camera(f"Cam_top_T{level}", (W / 2 + 0.15, YE / 2, z0 + 20), (0, 0, math.pi / 2), YE + 2.6)
        render(cam, OUT / f"top_view_tang{level}.png", (2200, 960))
        undo()
        sun.rotation_euler = iso_sun
        sun.data.energy, bg.default_value = 2.6, sky
        for o in labels:
            o.hide_render = False
        plan_cols[level].hide_render = True
        ground_col.hide_render = False
        if tmp:
            bpy.data.collections.remove(tmp)
    ground_ob.location = (0, 0, 0)
    for col in list(cols.values()) + [roof]:
        col.hide_render = False
    for o in ground_col.objects:
        o.hide_render = False
    combine_top_views()


def cut_plan(col, zc, cap):
    """Tạm hạ tường, cửa xuống cao độ zc (chừa thang, chữ, đồ đạc), tô mặt cắt bằng vật liệu cap. Trả về hàm hoàn tác."""
    saved, hidden = [], []
    for i, o in enumerate(col.objects):
        if o.type != "MESH" or o.name.startswith(("Thang", "Label", "NT", "Net", "Chu")):
            continue
        me = o.data
        zs = [v.co.z for v in me.vertices]
        if max(zs) <= zc:
            continue
        if min(zs) >= zc - 0.01:
            if not o.hide_render:
                o.hide_render = True
                hidden.append(o)
            continue
        saved.append((me, zs))
        for v in me.vertices:
            v.co.z = min(v.co.z, zc + 0.0004 * (i % 9))   # lệch nhẹ để mặt cắt không trùng nhau
        me.materials.append(cap)
        me.polygons[1].material_index = 1        # mặt trên của lăng trụ

    def undo():
        for me, zs in saved:
            for v, z in zip(me.vertices, zs):
                v.co.z = z
            me.polygons[1].material_index = 0
            me.materials.pop()
        for o in hidden:
            o.hide_render = False
    return undo


def combine_top_views():
    """Ghép 3 mặt bằng thành top_view.png (tầng 1 trên cùng)."""
    import numpy as np
    parts = []
    for level in (3, 2, 1):              # ảnh Blender lưu từ dưới lên
        img = bpy.data.images.load(str(OUT / f"top_view_tang{level}.png"))
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        parts.append(px.reshape(h, w, 4))
        bpy.data.images.remove(img)
    full = np.concatenate(parts, axis=0)
    out = bpy.data.images.new("top_all", full.shape[1], full.shape[0], alpha=True)
    out.pixels.foreach_set(full.ravel())
    out.filepath_raw, out.file_format = str(OUT / "top_view.png"), "PNG"
    out.save()
    bpy.data.images.remove(out)


# ============================================================ main
reset_scene()
OUT.mkdir(exist_ok=True)
import chi_tiet as ct  # noqa: E402  (cần các số đo ở trên)

M = ct.make_materials()
arial = Path("C:/Windows/Fonts/arial.ttf")
FONT = bpy.data.fonts.load(str(arial)) if arial.exists() else None

R = rooms()
check(R)
cols = {i: collection(f"Tang{i}") for i in (1, 2, 3)}
roof = collection("Mai")
build_slabs(cols, R)
build_floor1(cols[1])
build_floor2(cols[2])
build_floor3(cols[3])
build_stair(1, cols[1])
build_stair(2, cols[2])
build_roof(roof, R)
for lv in (1, 2):
    ct.stair_rail(lv, cols[lv])
    ct.hole_guard(lv + 1, cols[lv + 1])
if C["chi_tiet"]["noi_that"]:
    ct.furniture(cols)
build_labels(cols, R, FONT)
setup_render()

report(R)

bpy.ops.export_scene.gltf(filepath=str(OUT / "house.glb"), export_format="GLB",
                          export_extras=True, export_cameras=False, export_lights=False,
                          export_apply=True, export_image_format="JPEG")
plan_cols = ct.plans(R, FONT)            # sau khi xuất .glb: ký hiệu và bối cảnh chỉ dùng để render
ground = ct.surroundings()
if "--no-render" not in sys.argv:
    render_all(cols, roof, plan_cols, ground)
else:
    iso_camera()
bpy.context.scene.camera = bpy.data.objects["Cam_iso"]
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "house.blend"))
print(f"\nĐã xuất vào: {OUT}")
if ERRORS:
    sys.exit(1)
