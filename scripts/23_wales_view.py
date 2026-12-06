"""'View of Mount Mary from Pali Hill', after the manner of James Wales's aquatints (Twelve Views of Bombay, 1800),
showing the landscape as reconstructed for c.1660s: the first chapel on Mount Mary (Jesuits, 1640) and the
Castella de Aguada (1640) at Land's End, coconut groves on the beach ridge, brab palms and broad-leaved trees
on the slopes, rice land, mangrove along Mahim Creek, Mahim Bay with Koli boats.
Terrain: FABDEM (heights x3, as Wales's hills read taller than life); ground colours: the c.1660s 2.5 m render;
trees placed from the habitat map. Everything is generated from the project data; textures are illustrative.
Output: wales_mount_mary.png"""
import math, numpy as np, rasterio, geopandas as gpd
from rasterio.windows import from_bounds
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFilter, ImageFont

rng = np.random.default_rng(1640)
W, H = 1800, 1050                      # picture (before border)
SS = 2                                 # supersampling for sprites
EX = 3.0                               # vertical exaggeration
CAM = np.array([271341.0, 2109427.0])  # Pali Hill (OSM)
TGT = np.array([270868.0, 2107650.0])  # Mount Mary (OSM)
heading = math.atan2(TGT[0] - CAM[0], TGT[1] - CAM[1]) + math.radians(6)   # a touch west, to take in Land's End
FOV = math.radians(64)
ZMAX = 15000.0

# ---------- data window ----------
x0, y0, x1, y1 = CAM[0] - 9000, CAM[1] - 16000, CAM[0] + 9000, CAM[1] + 1500
dem_ds = rasterio.open("data/derived/dem_utm.tif")
dem = dem_ds.read(1, window=from_bounds(x0, y0, x1, y1, dem_ds.transform), boundless=True, fill_value=0)
dtr = dem_ds.window_transform(from_bounds(x0, y0, x1, y1, dem_ds.transform))
hab_ds = rasterio.open("data/derived/habitat.tif")
hab = hab_ds.read(1, window=from_bounds(x0, y0, x1, y1, hab_ds.transform), boundless=True, fill_value=1)
nat_ds = rasterio.open("data/derived/natural_c1660.tif")
ov = 4                                               # read the 2.5 m render at 10 m (overview) for ground colour
win = from_bounds(x0, y0, x1, y1, nat_ds.transform)
nat = nat_ds.read(out_shape=(3, int(win.height / ov), int(win.width / ov)), window=win, boundless=True).astype("float32") / 255
ntr = nat_ds.window_transform(win) * rasterio.Affine.scale(ov)
nat = np.stack([ndi.gaussian_filter(c, 1.2) for c in nat])            # soften map texture into paint
land = ~np.isin(hab, (1, 2))
demf = ndi.gaussian_filter(np.where(land, np.maximum(dem, 0.5), -2.0), 0.8)

def sample(arr, trf, X, Y, order=1):
    c, r = ~trf * (X, Y)
    return ndi.map_coordinates(arr, [r - 0.5, c - 0.5], order=order, mode="nearest")

zcam = float(sample(demf, dtr, np.array([CAM[0]]), np.array([CAM[1]]))[0]) * EX + 14   # eye above the hilltop scrub
horizon = int(H * 0.44)
focal = (W / 2) / math.tan(FOV / 2)

# ---------- sky ----------
yy = np.linspace(0, 1, horizon)[:, None]
top, low = np.array([0.66, 0.74, 0.80]), np.array([0.93, 0.90, 0.80])
sky = top * (1 - yy[..., None] ** 0.6) + low * (yy[..., None] ** 0.6)
sky = np.repeat(sky, W, axis=1)
cn = np.zeros((horizon, W))
for s, a in ((160, 0.55), (60, 0.3), (20, 0.15)):
    cn += a * ndi.zoom(rng.standard_normal((horizon // s + 3, W // s + 3)), s, order=3)[:horizon, :W]
cloud = np.clip((cn - 0.25) * 1.6, 0, 1) * (0.35 + 0.65 * (1 - yy))
sky = sky * (1 - 0.55 * cloud[..., None]) + np.array([0.97, 0.95, 0.90]) * 0.55 * cloud[..., None]
shade = np.clip((ndi.shift(cn, (6, 4)) - cn) * 2, 0, 1) * cloud
sky *= (1 - 0.10 * shade[..., None])

# ---------- terrain (voxel-space ray march, front to back) ----------
img = np.zeros((H, W, 3)); img[:horizon] = sky
img[horizon:] = sky[-1]
zbuf = np.full((H, W), np.inf)
ybuf = np.full(W, H, dtype=int)
cols = np.arange(W)
ang = heading + np.arctan((cols - W / 2) / focal)
dirx, diry = np.sin(ang), np.cos(ang)
cosc = np.cos(ang - heading)
haze = np.array([0.86, 0.87, 0.84])
sea_near, sea_far = np.array([0.42, 0.55, 0.58]), np.array([0.70, 0.76, 0.76])
rows = np.arange(H)[:, None]
z = 25.0
while z < ZMAX:
    X, Y = CAM[0] + dirx * z, CAM[1] + diry * z
    hh = sample(demf, dtr, X, Y)
    ht = np.where(hh > 0, hh * EX, 0.0)
    sy = (horizon + (zcam - ht) / (z * cosc) * focal).astype(int)
    sy = np.clip(sy, 0, H)
    upd = sy < ybuf
    if upd.any():
        is_land = hh > 0
        col = np.stack([sample(nat[i], ntr, X, Y) for i in range(3)], 1)
        t = np.clip(z / 9000, 0, 1)
        seac = sea_near * (1 - t[..., None] ** 0.7 if np.ndim(t) else 1) + sea_far * (t ** 0.7)
        col = np.where(is_land[:, None], col, seac)
        # simple light from the west-north-west on land
        hx = sample(demf, dtr, X + 15, Y) - sample(demf, dtr, X - 15, Y)
        hy = sample(demf, dtr, X, Y + 15) - sample(demf, dtr, X, Y - 15)
        lit = np.clip(1 - 0.07 * EX * (hx * 0.8 - hy * 0.3), 0.6, 1.25)
        col = np.where(is_land[:, None], col * lit[:, None], col)
        a = 1 - np.exp(-z / 5200)
        col = col * (1 - a) + haze * a
        m = (rows >= sy[None, :]) & (rows < ybuf[None, :]) & upd[None, :]
        r_, c_ = np.nonzero(m)
        img[r_, c_] = col[c_]
        zbuf[r_, c_] = z
        ybuf = np.where(upd, sy, ybuf)
    z += max(2.0, z * 0.004)

# sea surface: soft horizontal sheen and ripple
sea = ~np.isfinite(zbuf) | (zbuf >= ZMAX)
rp = ndi.zoom(rng.standard_normal((H // 3 + 2, W // 40 + 2)), (3, 40), order=1)[:H, :W]
seam = np.zeros((H, W), bool); seam[horizon:] = True
seam &= ~np.isfinite(zbuf) | (img.sum(2) > 0)

# ---------- sprites (trees, palms, buildings, boats) ----------
canvas = Image.fromarray((np.clip(img, 0, 1) * 255).astype("uint8")).resize((W * SS, H * SS), Image.BICUBIC)
dr = ImageDraw.Draw(canvas, "RGBA")
items = []
def project(X, Y, zground):
    dx, dy = X - CAM[0], Y - CAM[1]
    fwd = dx * math.sin(heading) + dy * math.cos(heading)
    side = dx * math.cos(heading) - dy * math.sin(heading)
    if fwd < 40: return None
    sx = W / 2 + side / fwd * focal
    sy = horizon + (zcam - zground * EX) / fwd * focal
    return sx, sy, fwd

vil = gpd.read_file("data/derived/ecology.gpkg", layer="villages")
vxy = np.array([[g.x, g.y] for g in vil.geometry])
def near_village(X, Y):
    return (np.hypot(vxy[:, 0] - X, vxy[:, 1] - Y) < 280).any()

def scatter(cls_set, dens_km2, kind, rmax):
    area = (2 * rmax) ** 2 / 1e6
    n = int(dens_km2 * area * 2.2)
    px_ = CAM[0] + rng.uniform(-rmax, rmax, n); py_ = CAM[1] + rng.uniform(-rmax * 1.8, rmax * 0.2, n)
    cl = sample(hab.astype("float32"), dtr, px_, py_, order=0).astype(int)
    for X, Y, c in zip(px_, py_, cl):
        if c not in cls_set: continue
        k = kind(X, Y, c) if callable(kind) else kind
        if k: items.append((X, Y, k))
scatter({7}, 900, "coconut", 4200)
scatter({8, 9}, 55, "brab", 4200)
scatter({9}, 520, "tree", 4200)
scatter({8}, 260, lambda X, Y, c: "tree" if near_village(X, Y) or rng.random() < 0.12 else None, 4200)
scatter({8, 9}, 900, "bush", 1800)
scatter({3}, 2600, "mangrove", 4200)

def h_at(X, Y): return float(sample(demf, dtr, np.array([X]), np.array([Y]))[0])
draw_list = []
for X, Y, k in items:
    p = project(X, Y, max(h_at(X, Y), 0.3))
    if not p: continue
    sx, sy, f = p
    if not (-60 < sx < W + 60 and sy < H + 40): continue
    iy, ix = int(min(max(sy, 0), H - 1)), int(min(max(sx, 0), W - 1))
    if zbuf[iy, ix] < f - 60: continue                           # hidden behind nearer ground
    draw_list.append((f, sx, sy, k))
draw_list.sort(key=lambda t: -t[0])

def fog(c, f):
    a = 1 - math.exp(-f / 5200); return tuple(int(255 * (c[i] * (1 - a) + haze[i] * a)) for i in range(3))
def col(hx): return tuple(int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5))
DARK, MID, LIGHT = col("#2f4a28"), col("#4f6a34"), col("#7f9550")
for f, sx, sy, k in draw_list:
    s = focal / f * SS
    x, y = sx * SS, sy * SS
    if k == "brab":
        hgt = 19 * 1.5 * s; x2 = x + rng.normal(0, 0.03) * hgt
        dr.line([(x, y), (x2, y - hgt)], fill=fog(col("#5b4a36"), f) + (255,), width=max(1, int(0.5 * s)))
        r = 3.2 * 1.5 * s
        for a_ in np.linspace(-math.pi, 0.15, 15):
            dr.line([(x2, y - hgt), (x2 + r * math.cos(a_), y - hgt + r * 0.75 * math.sin(a_))],
                    fill=fog(DARK, f) + (255,), width=max(1, int(0.45 * s)))
        dr.ellipse([x2 - r * 0.35, y - hgt - r * 0.3, x2 + r * 0.35, y - hgt + r * 0.3], fill=fog(DARK, f) + (255,))
    elif k == "coconut":
        hgt = 15 * 1.5 * s; lean = rng.normal(0, 0.18) * hgt
        pts = [(x + lean * t * t, y - hgt * t) for t in np.linspace(0, 1, 8)]
        dr.line(pts, fill=fog(col("#6b5a44"), f) + (255,), width=max(1, int(0.4 * s)))
        cx, cy = pts[-1]; r = 4.2 * 1.5 * s
        for a_ in np.linspace(0, 2 * math.pi, 10, endpoint=False):
            ex, ey = cx + r * math.cos(a_), cy + r * 0.45 * math.sin(a_) + r * 0.35
            dr.line([(cx, cy), ((cx + ex) / 2, cy - r * 0.25), (ex, ey)], fill=fog(MID, f) + (255,), width=max(1, int(0.5 * s)))
    elif k == "tree":
        r = rng.uniform(3.5, 7) * 1.4 * s
        dr.line([(x, y), (x, y - r * 0.9)], fill=fog(col("#4a3c2c"), f) + (255,), width=max(1, int(0.6 * s)))
        for j in range(5):
            ox, oy = rng.normal(0, 0.45) * r, -r * 1.2 + rng.normal(0, 0.35) * r
            rr = r * rng.uniform(0.55, 0.85)
            dr.ellipse([x + ox - rr, y + oy - rr * 0.85, x + ox + rr, y + oy + rr * 0.85], fill=fog(DARK if j < 2 else MID, f) + (255,))
        dr.ellipse([x - r * 0.7, y - r * 1.9, x + r * 0.1, y - r * 1.25], fill=fog(LIGHT, f) + (200,))
    elif k == "bush":
        r = rng.uniform(1.0, 2.2) * 1.4 * s
        dr.ellipse([x - r, y - r * 1.2, x + r, y], fill=fog(MID if rng.random() < 0.6 else DARK, f) + (230,))
    elif k == "mangrove":
        r = rng.uniform(2.0, 3.5) * 1.3 * s
        dr.ellipse([x - r * 1.3, y - r * 1.1, x + r * 1.3, y + r * 0.2], fill=fog(col("#2c4a30"), f) + (235,))

def place(lonlat_xy, zfix=None):
    X, Y = lonlat_xy; zg = h_at(X, Y) if zfix is None else zfix
    p = project(X, Y, max(zg, 0.3)); return (p[0] * SS, p[1] * SS, focal / p[2] * SS) if p else None
# chapel on Mount Mary (1640): small white church, tiled roof, cross
lm = gpd.read_file("data/derived/bombay_islands.gpkg", layer="landmarks")
mm = lm[lm["name"] == "Mount Mary"].geometry.iloc[0]
summit = max(((mm.x + dx, mm.y + dy) for dx in range(-250, 251, 25) for dy in range(-250, 251, 25)), key=lambda q: h_at(*q))
p = place(summit)
if p:
    x, y, s = p; w_, hh_ = 14 * s, 7 * s
    dr.rectangle([x - w_ / 2, y - hh_, x + w_ / 2, y], fill=fog(col("#efe8d8"), 1800) + (255,))
    dr.polygon([(x - w_ / 2 - s, y - hh_), (x + w_ / 2 + s, y - hh_), (x + w_ / 2 - 2 * s, y - hh_ - 4 * s), (x - w_ / 2 + 2 * s, y - hh_ - 4 * s)],
               fill=fog(col("#a35a3c"), 1800) + (255,))
    dr.rectangle([x + w_ / 2 - 3.5 * s, y - hh_ - 7 * s, x + w_ / 2, y - hh_], fill=fog(col("#efe8d8"), 1800) + (255,))
    dr.line([(x + w_ / 2 - 1.75 * s, y - hh_ - 7 * s), (x + w_ / 2 - 1.75 * s, y - hh_ - 10 * s)], fill=(60, 50, 40, 255), width=max(1, int(0.5 * s)))
    dr.line([(x + w_ / 2 - 2.8 * s, y - hh_ - 9 * s), (x + w_ / 2 - 0.7 * s, y - hh_ - 9 * s)], fill=(60, 50, 40, 255), width=max(1, int(0.5 * s)))
    dr.rectangle([x - 1.2 * s, y - 3 * s, x + 1.2 * s, y], fill=(90, 70, 55, 255))
# Castella de Aguada (1640) on the rocks at Land's End
ca = lm[lm["name"] == "Bandra (Castella de Aguada)"].geometry.iloc[0]
p = place((ca.x, ca.y), zfix=6)
if p:
    x, y, s = p; w_ = 26 * s
    dr.polygon([(x - w_ / 2, y), (x + w_ / 2, y), (x + w_ / 2 - 2 * s, y - 8 * s), (x - w_ / 2 + 2 * s, y - 8 * s)], fill=fog(col("#9a8a6c"), 2600) + (255,))
    for i in range(7):
        bx = x - w_ / 2 + 3 * s + i * (w_ - 6 * s) / 6
        dr.rectangle([bx - 0.9 * s, y - 10 * s, bx + 0.9 * s, y - 8 * s], fill=fog(col("#8a7a5c"), 2600) + (255,))
    dr.line([(x + 6 * s, y - 8 * s), (x + 6 * s, y - 20 * s)], fill=(70, 60, 50, 255), width=max(1, int(0.4 * s)))
    dr.polygon([(x + 6 * s, y - 20 * s), (x + 13 * s, y - 18 * s), (x + 6 * s, y - 16 * s)], fill=(150, 70, 60, 255))
# Koli boats with lateen sails on Mahim Bay and the sea
for k in range(9):
    sx_, sy_ = rng.uniform(0.05, 0.95) * W, horizon + rng.uniform(4, 0.35 * (H - horizon))
    iy, ix = int(sy_), int(sx_)
    if not (np.isfinite(zbuf[iy, ix]) and img[iy, ix, 2] > img[iy, ix, 0] + 0.02): continue
    s = max(0.6, (sy_ - horizon) / 40) * SS
    x, y = sx_ * SS, sy_ * SS
    dr.polygon([(x - 6 * s, y), (x + 6 * s, y), (x + 4 * s, y + 1.6 * s), (x - 4 * s, y + 1.6 * s)], fill=(70, 55, 45, 230))
    dr.polygon([(x - 1 * s, y), (x + 5 * s, y - 9 * s), (x - 7 * s, y - 2 * s)], fill=(236, 228, 210, 235))

# ---------- foreground: Pali Hill slope, a framing brab palm and shrubs (Wales's device) ----------
fg = Image.new("RGBA", canvas.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fg)
Wc, Hc = canvas.size
pts = [(0, Hc * 0.80)] + [(x, Hc * (0.80 + 0.10 * (x / Wc) ** 1.6 + 0.012 * math.sin(x / 70))) for x in range(0, int(Wc * 0.55), 8)] + [(Wc * 0.55, Hc), (0, Hc)]
fd.polygon(pts, fill=(52, 58, 34, 255))
for _ in range(220):
    x = rng.uniform(0, Wc * 0.55); yb = Hc * (0.80 + 0.10 * (x / Wc) ** 1.6) + rng.uniform(5, 140)
    r = rng.uniform(8, 26)
    fd.ellipse([x - r, yb - r * 0.8, x + r, yb + r * 0.4], fill=(40 + int(rng.uniform(0, 30)), 52 + int(rng.uniform(0, 30)), 28, 255))
bx, by = Wc * 0.90, Hc * 1.02
fd.line([(bx, by), (bx - 30, Hc * 0.10)], fill=(88, 72, 54, 255), width=14)
for a_ in np.linspace(-math.pi * 1.05, 0.2, 22):
    r = rng.uniform(110, 170)
    ex, ey = bx - 30 + r * math.cos(a_), Hc * 0.10 + r * 0.75 * math.sin(a_)
    fd.line([(bx - 30, Hc * 0.10), ((bx - 30 + ex) / 2, (Hc * 0.10 + ey) / 2 - 14), (ex, ey)], fill=(38, 58, 34, 255), width=6)
    for t in np.linspace(0.45, 1, 6):
        lx, ly = bx - 30 + (ex - bx + 30) * t, Hc * 0.10 + (ey - Hc * 0.10) * t
        fd.line([(lx, ly), (lx + 14 * math.cos(a_ + 0.5), ly + 14 * math.sin(a_ + 0.5))], fill=(48, 70, 40, 255), width=3)
fd.ellipse([bx - 52, Hc * 0.10 - 18, bx - 8, Hc * 0.10 + 18], fill=(36, 52, 30, 255))
for _ in range(60):
    x = rng.uniform(Wc * 0.72, Wc); yb = rng.uniform(Hc * 0.86, Hc)
    r = rng.uniform(14, 34); fd.ellipse([x - r, yb - r, x + r, yb + r * 0.6], fill=(34 + int(rng.uniform(0, 25)), 48 + int(rng.uniform(0, 25)), 26, 255))
# two small figures on the path, as Wales always placed people in his views
for fx, c in ((Wc * 0.33, (200, 190, 170)), (Wc * 0.345, (160, 60, 50))):
    fy = Hc * 0.875
    fd.ellipse([fx - 4, fy - 30, fx + 4, fy - 22], fill=(70, 50, 40, 255)); fd.polygon([(fx - 6, fy), (fx + 6, fy), (fx + 3, fy - 22), (fx - 3, fy - 22)], fill=c + (255,))
canvas = Image.alpha_composite(canvas.convert("RGBA"), fg.filter(ImageFilter.GaussianBlur(0.8))).convert("RGB")

# ---------- aquatint finish ----------
pic = canvas.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))
a = np.asarray(pic).astype("float32") / 255
g = a.mean(2, keepdims=True); a = g + (a - g) * 0.72                   # hand-colouring: muted
a = a * np.array([1.03, 1.0, 0.93]) + np.array([0.02, 0.015, 0.0])      # warm paper cast
grain = ndi.gaussian_filter(rng.standard_normal((H, W)), 0.7)
a *= (1 - 0.045 * grain[..., None])                                     # aquatint resin grain
yv, xv = np.mgrid[0:H, 0:W]; vig = 1 - 0.10 * (((xv - W / 2) / (W / 2)) ** 2 + ((yv - H / 2) / (H / 2)) ** 2)
a *= vig[..., None]
pic = Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8"))

M = 120; out = Image.new("RGB", (W + 2 * M, H + 2 * M + 70), (238, 232, 214))
pa = np.asarray(out).astype("float32"); pn = ndi.gaussian_filter(rng.standard_normal(pa.shape[:2]), 1.5)
out = Image.fromarray(np.clip(pa * (1 - 0.02 * pn[..., None]), 0, 255).astype("uint8"))
od = ImageDraw.Draw(out)
od.rectangle([M - 34, M - 34, M + W + 34, M + H + 64], outline=(214, 206, 186), width=3)   # plate mark
out.paste(pic, (M, M))
od.rectangle([M - 2, M - 2, M + W + 1, M + H + 1], outline=(40, 34, 28), width=2)
def font(sz, italic=False):
    for f in (["/System/Library/Fonts/Supplemental/Georgia Italic.ttf"] if italic else []) + ["/System/Library/Fonts/Supplemental/Georgia.ttf"]:
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
t1 = "V I E W   of   M O U N T   M A R Y   from   P A L I   H I L L"
t2 = "Island of Salsette, as it may have appeared about 1660, with the Jesuits' chapel and the Castella de Aguada"
f1, f2, f3 = font(26), font(19, True), font(14, True)
od.text((M + W / 2, M + H + 22), t1, font=f1, fill=(40, 34, 28), anchor="mm")
od.text((M + W / 2, M + H + 52), t2, font=f2, fill=(60, 52, 44), anchor="mm")
od.text((M, M + H + 22), "after Jaˢ. Wales, delᵗ et sculpᵗ", font=f3, fill=(70, 62, 52), anchor="lm")
od.text((M + W, M + H + 22), "Nº 13", font=f3, fill=(70, 62, 52), anchor="rm")
od.text((M + W / 2, M + H + 82), "Reconstructed from FABDEM elevation (heights ×3), the 1812-16 and 1954 surveys and the c.1660s habitat map; trees and figures are illustrative.",
        font=font(12, True), fill=(110, 100, 86), anchor="mm")
out.save("wales_mount_mary.png")
print("wrote wales_mount_mary.png", out.size, "| trees drawn:", len(draw_list))
