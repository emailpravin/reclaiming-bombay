"""Naturalistic render of the islands as they looked before reclamation (c. 1660s), at 5 m, for the whole area.
No modern features: colours stand for what you would have seen - forest, mangrove, mudflat, sand, surf,
shallow and deep water - with relief, field plots, palm crowns, tidal channels and mangrove canopy.

Rendered in tiles so the whole 26 x 49 km area fits in memory. Everything that varies in space is tied to the
global grid, so tiles join without seams:
  - 30 m inputs are upsampled by sampling the global arrays at each 5 m pixel's exact position
  - textures come from global noise lattices; per-pixel randomness is a hash of the global row/column
  - shading is normalised to flat ground (not per tile); long-range gradients use global 30 m distances
  - neighbourhood operations (blurs, distances, drainage) run with a 600 m margin that is cropped off
Textures are illustrative (fixed seeds), not mapped detail.
Output: data/derived/natural_c1660.tif (RGB GeoTIFF, UTM 43N, 5 m)."""
import numpy as np, rasterio
from rasterio.transform import Affine
from rasterio.windows import Window
from scipy import ndimage as ndi

import sys
RES = float(sys.argv[sys.argv.index("--res") + 1]) if "--res" in sys.argv else 5.0
UP = int(round(30 / RES))                 # 30 m -> RES
TILE, MARGIN = 1400, int(600 / RES)       # px; margin = 600 m
PIX_M2 = RES * RES
PREHUMAN = "--prehuman" in sys.argv     # potential natural vegetation: no fields, groves, palms or villages
OUT = "data/derived/natural_prehuman.tif" if PREHUMAN else "data/derived/natural_c1660.tif"
px = lambda metres: max(1.0, metres / RES)

src = rasterio.open("data/derived/habitat.tif")
HAB = src.read(1); DEM = rasterio.open("data/derived/dem_utm.tif").read(1)
OPN = rasterio.open("data/derived/openness.tif").read(1)
crs, tr30 = src.crs, src.transform
GH, GW = HAB.shape[0] * UP, HAB.shape[1] * UP
TR = tr30 * Affine.scale(1 / UP)

# ---- global 30 m fields (cheap) ----
WATER30 = np.isin(HAB, (1, 2))
DW30 = ndi.distance_transform_edt(WATER30) * 30.0                     # distance offshore (water colour gradient)
MUDNEAR30 = ndi.gaussian_filter((HAB == 4).astype("float32"), 250 / 30)   # silt off muddy shores
DEM_S = ndi.gaussian_filter(DEM, 0.5)
CLS30 = {c: (HAB == c).astype("float32") for c in range(1, 11)}
SEVEN30 = np.isin(rasterio.open("data/derived/regions.tif").read(1), list(range(1, 8))).astype("float32")
# rivers and streams (OSM courses), drawn as water lines: rivers ~12 m wide, streams ~5 m
import geopandas as gpd
from rasterio.features import rasterize
from rasterio.transform import Affine as _A
_rv = gpd.read_file("data/derived/bombay_islands.gpkg", layer="rivers")
RIVERS = [(g.buffer(6), 2) for g in _rv[_rv.kind == "river"].geometry] + \
         [(g.buffer(2.5), 1) for g in _rv[_rv.kind != "river"].geometry]

# ---- global noise lattices (seamless across tiles) ----
LAT = {}
def lattice(scale_m, seed):
    k = (scale_m, seed)
    if k not in LAT:
        s = px(scale_m)
        LAT[k] = np.random.default_rng(seed).standard_normal((int(GH / s) + 4, int(GW / s) + 4)).astype("float32")
    return LAT[k], px(scale_m)
def noise(R, C, scales_m, weights, seed):
    n = np.zeros(R.shape, "float32")
    for i, (sm, w) in enumerate(zip(scales_m, weights)):
        lat, s = lattice(sm, seed * 100 + i)
        n += w * ndi.map_coordinates(lat, [R / s + 1, C / s + 1], order=3, mode="nearest")
    return n / 2.2                                                     # ~unit range, same scaling in every tile
def hash01(R, C, salt):                                                # deterministic per-pixel uniform in [0,1)
    v = np.sin(R * 12.9898 + C * 78.233 + salt * 37.719) * 43758.5453
    return v - np.floor(v)
def up(arr30, R, C, order=1):                                          # sample a global 30 m array at 5 m pixels
    return ndi.map_coordinates(arr30, [(R + 0.5) / UP - 0.5, (C + 0.5) / UP - 0.5], order=order, mode="nearest")
def hexrgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], "float32") / 255
PAL = {3: "#36553a", 4: "#8a7a5c", 5: "#e3d2a2", 6: "#6d655c", 7: "#5f7f36",
       8: "#9c9d58", 9: "#6f7f42", 10: "#3a5a2c",
       # pre-human communities
       11: "#3d6436",   # littoral strand forest
       12: "#9da563",   # seasonal freshwater marsh & wet grassland
       13: "#4a7536",   # lowland mixed deciduous forest
       14: "#5f7134",   # dry deciduous hill forest (seven islands)
       15: "#4b7a3b"}   # lower-slope moist mixed deciduous forest
paddy, fallow, grove = hexrgb("#8e9b4f"), hexrgb("#ab9f69"), hexrgb("#5d7a38")
shallow, mid, deep = hexrgb("#6e9890"), hexrgb("#3a7189"), hexrgb("#1f4864")
FLAT_HS = 0.55 * np.sin(np.radians(40)) + 0.25 * np.sin(np.radians(55)) + 0.20 * np.sin(np.radians(60))

def render(r0, c0, h, w):
    """Render rows r0..r0+h, cols c0..c0+w (global 5 m pixels) including margins; returns RGB float."""
    R, C = np.mgrid[r0:r0 + h, c0:c0 + w].astype("float32")
    # smooth class boundaries
    edge_noise = noise(R, C, (60, 200), (0.6, 0.4), 1)
    best = np.full((h, w), -1.0, "float32"); cls = np.zeros((h, w), "uint8")
    for c in range(1, 11):
        ind = up(CLS30[c], R, C)
        ind = ndi.gaussian_filter(ind, px(22 if c in (5, 6) else 45)) + 0.18 * edge_noise
        m = ind > best; best[m] = ind[m]; cls[m] = c
    water = np.isin(cls, (1, 2)); land = ~np.isin(cls, (1, 2, 3, 4))
    # terrain; hills redrawn from fine terrain
    z = ndi.gaussian_filter(up(DEM_S, R, C, order=3), px(15))
    z = np.where(land | (cls == 3), np.maximum(z, 0.5), 0)
    gy_, gx_ = np.gradient(z, RES); slope_f = np.degrees(np.arctan(np.hypot(gx_, gy_)))
    zz = z + 4 * edge_noise
    hill = land & ((zz >= 25) | (slope_f >= 8))
    cls[land & np.isin(cls, (9, 10)) & ~hill] = 8; cls[hill] = 9; cls[land & (zz >= 80)] = 10
    if PREHUMAN:   # take away farming: groves -> strand forest; fields -> marsh or forest; scrub -> forest
        tid = np.isin(cls, (3, 4)); near_t = ndi.distance_transform_edt(~tid) * RES < 400
        marshy = ((zz < 7) & (slope_f < 2)) | ((zz < 10) & near_t)
        sev = up(SEVEN30, R, C) > 0.5
        cls[cls == 7] = 11
        cls[(cls == 8) & marshy] = 12; cls[cls == 8] = 13
        cls[(cls == 9) & sev] = 14; cls[cls == 9] = 15
    # relief: strong on the low island hills, gentler above 60 m so the Salsette range isn't overblown
    ze = np.where(z < 60, z * 3.2, 192 + (z - 60) * 1.6)
    def shade(az, alt):
        gy, gx = np.gradient(ze, RES); sl = np.arctan(np.hypot(gx, gy)); asp = np.arctan2(-gx, gy)
        return np.sin(alt) * np.cos(sl) + np.cos(alt) * np.sin(sl) * np.cos(az - asp)
    hs = (0.55 * shade(np.radians(315), np.radians(40)) + 0.25 * shade(np.radians(270), np.radians(55))
          + 0.20 * shade(np.radians(0), np.radians(60))) / FLAT_HS
    hs = np.clip(hs, 0.30, 1.30)
    canopy = noise(R, C, (30, 80, 300), (0.5, 0.35, 0.15), 2)
    broad = noise(R, C, (600, 2000), (0.6, 0.4), 3)
    img = np.zeros((h, w, 3), "float32")
    for c, hx in PAL.items():
        img[cls == c] = hexrgb(hx)
    # water
    t = np.clip(up(DW30, R, C) / 6000, 0, 1) ** 0.75
    wcol = np.where(t[..., None] < 0.35, shallow + (mid - shallow) * (t[..., None] / 0.35),
                    mid + (deep - mid) * ((t[..., None] - 0.35) / 0.65))
    mn = up(MUDNEAR30, R, C)[..., None]
    wcol = wcol * (1 - 0.35 * mn) + hexrgb("#8c8566") * 0.35 * mn
    img[water] = wcol[water] * (1 + 0.07 * broad[water])[:, None]
    # vegetation, fields
    veg = np.isin(cls, (3, 7, 9, 10, 11, 13, 14, 15)); img[veg] *= (1 + 0.22 * canopy[veg])[:, None]
    forest = np.isin(cls, (10, 11, 13, 14, 15))
    if PREHUMAN and forest.any():   # closed canopy: individual crowns (~12 m) lit and shaded
        fc = forest & (hash01(R, C, 41) < 0.006 * PIX_M2)
        kf = max(2, int(round(12 / RES)))
        disk = np.hypot(*np.mgrid[-kf:kf + 1, -kf:kf + 1]) <= kf * 0.6
        lit = ndi.gaussian_filter(ndi.binary_dilation(fc, structure=disk).astype("float32"), 0.8)
        shade_ = ndi.gaussian_filter(np.roll(np.roll(lit, kf // 2, 0), kf // 2, 1), 0.8)
        f3 = forest[..., None]
        img *= np.where(f3, (1 + 0.16 * lit - 0.14 * np.clip(shade_ - lit, 0, 1))[..., None], 1)
    marsh = cls == 12
    if marsh.any():   # wet grassland: tussocks, monsoon pools, scattered wild date palms and swamp trees
        img[marsh] *= (1 + 0.10 * broad[marsh] + 0.08 * canopy[marsh])[:, None]
        pool = marsh & (noise(R, C, (60, 200), (0.6, 0.4), 6) > 0.32)
        img[pool] = img[pool] * 0.4 + hexrgb("#6f8f8a") * 0.6
        wd = marsh & ~pool & (hash01(R, C, 43) < 0.0003 * PIX_M2)
        wd = ndi.binary_dilation(wd, structure=np.ones((max(2, int(round(7 / RES))),) * 2, bool))
        img[wd] = img[wd] * 0.4 + hexrgb("#3f6a2c") * 0.6
    low = cls == 8
    fields = noise(R, C, (120, 300, 700), (0.35, 0.4, 0.25), 4)
    f = fields[low]; u = np.clip((f + 0.6) / 1.2, 0, 1)[:, None]
    col = paddy * (1 - u) + fallow * u
    g = np.clip((f - 0.35) / 0.25, 0, 1)[:, None] * 0.8
    img[low] = (col * (1 - g) + grove * g) * (1 + 0.06 * canopy[low])[:, None]
    # field plots: Voronoi cells around hashed seeds (~95 m), faint bunds
    seeds = hash01(R, C, 11) < 1.0 / px(95) ** 2
    if seeds.any() and low.any():
        _, (iy, ix) = ndi.distance_transform_edt(~seeds, return_indices=True)
        gr, gc = R[iy, ix], C[iy, ix]
        tone = hash01(gr, gc, 12)
        pcol = np.where((tone < 0.55)[..., None], paddy, np.where((tone < 0.85)[..., None], fallow, grove))
        pcol = pcol * (0.94 + 0.12 * hash01(gr, gc, 13))[..., None]
        img[low] = img[low] * 0.72 + pcol[low] * 0.28
        pid = iy * w + ix
        bund = (pid != np.roll(pid, 1, 0)) | (pid != np.roll(pid, 1, 1))
        img[low & bund] *= 0.96
    hi = np.clip((z - 40) / 400, 0, 1)
    img[land] = img[land] * (1 - 0.25 * hi[land])[:, None] + hexrgb("#2b4a33") * (0.25 * hi[land])[:, None]
    # mudflats and tidal channels
    dw = ndi.distance_transform_edt(~water) * RES
    wet = np.clip(1 - dw / 250, 0, 1); mud = cls == 4
    # at high tide the flats are under water: water blue tinted with silt, with a brown dash hatch (the survey symbol
    # for a drying flat), so the islands do not read as joined by land
    img[mud] = (wcol[mud] * 0.72 + hexrgb("#8a7a5c") * 0.28) * (1 + 0.06 * broad[mud])[:, None]
    HS = 24.0
    hrow = (R * RES / HS); hcol = (C * RES + 13 * (np.floor(hrow) % 2)) / 26.0
    hatch = mud & ((hrow - np.floor(hrow)) * HS < 4.5) & ((hcol - np.floor(hcol)) < 0.62)
    img[hatch] = img[hatch] * 0.35 + hexrgb("#7a6440") * 0.65
    tidal = np.isin(cls, (3, 4))
    if tidal.any():
        F = dw + 60 * noise(R, C, (80, 250), (0.6, 0.4), 5); F[~tidal] = -1
        ys, xs = np.nonzero(tidal); o = np.argsort(-F[ys, xs]); ys, xs = ys[o], xs[o]
        Fp = np.pad(F, 1, constant_values=-1)
        bestv = np.full(len(ys), np.inf); dy = np.zeros(len(ys), int); dx = np.zeros(len(ys), int)
        for oy, ox in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
            v = Fp[ys + 1 + oy, xs + 1 + ox]; m = v < bestv; bestv[m] = v[m]; dy[m] = oy; dx[m] = ox
        ty, tx = ys + dy, xs + dx
        ok = (ty >= 0) & (ty < h) & (tx >= 0) & (tx < w)
        acc = np.ones(h * w, "float32")
        src_i = (ys * w + xs)[ok]; dst_i = (ty * w + tx)[ok]
        for i in range(len(src_i)):                                    # downstream accumulation (in drainage order)
            acc[dst_i[i]] += acc[src_i[i]]
        flow = np.where(tidal, acc.reshape(h, w), 0) * RES * RES
        chan = tidal & (flow > 1.2e4)
        chan |= tidal & ndi.binary_dilation(tidal & (flow > 1.2e5), iterations=1)
        img[chan] = img[chan] * 0.15 + wcol[chan] * 0.85
    # sand that the tide covers: shallow water drawn over with brown stipple (as surveyors draw a drying foreshore);
    # dots thicken towards the land, and a narrow dry berm above high water is solid sand
    sd = cls == 5
    if sd.any():
        dry = ndi.binary_opening(land & ~np.isin(cls, (5, 6)), iterations=max(1, int(12 / RES)))   # drop specks of edge noise
        dland = ndi.distance_transform_edt(~dry) * RES
        img[sd] = wcol[sd] * (1 + 0.07 * broad[sd])[:, None]          # the same water blue as the sea
        SP = 28.0                                                      # dot spacing (m), offset rows: legible on the printed maps
        gy = R * RES / SP; gx = C * RES / SP + 0.5 * (np.floor(gy) % 2)
        jit = 0.18 * (hash01(np.floor(gy), np.floor(gx), 51) - 0.5)
        rr = np.hypot(gy - np.floor(gy) - 0.5 + jit, gx - np.floor(gx) - 0.5 - jit) * SP
        dens = np.clip(1.15 - dland / 110, 0.35, 1)                    # sparser out towards low water
        dot = sd & (rr < 4.0 + 3.0 * dens) & (hash01(np.floor(gy), np.floor(gx), 52) < dens)
        img[dot] = hexrgb("#8a6838")
        berm = sd & (dland < 14)
        img[berm] = hexrgb(PAL[5]) * (1 + 0.04 * canopy[berm])[:, None]
    # mangrove canopy
    mg = cls == 3
    if mg.any():
        inner = ndi.distance_transform_edt(mg) * RES
        cr = mg & (hash01(R, C, 21) < np.clip(inner / 40, 0.25, 1) * 0.0088 * PIX_M2)
        km = max(2, int(round(8 / RES)))
        cr = ndi.binary_dilation(cr, structure=np.ones((km, km), bool)) & mg
        img[cr] *= 1.25
        img[mg & ~cr & (hash01(R, C, 22) < 0.3)] *= 0.85
        fray = mud & (ndi.distance_transform_edt(~mg) * RES < 25) & (hash01(R, C, 23) < 0.25)
        img[fray] = img[fray] * 0.5 + hexrgb("#36553a") * 0.5
    # relief
    lt = (land & (cls != 5)) | (cls == 3); img[lt] *= hs[lt][:, None]   # tidal sand and mud are water at high tide: no relief shading
    # palm crowns in the groves and along the beach ridges
    near_sand = ndi.distance_transform_edt(cls != 5) * RES < 350
    zone = (cls == 7) | (low & near_sand)
    pc = zone & (hash01(R, C, 31) < np.where(cls == 7, 0.0014, 0.00048) * PIX_M2)
    ks = max(2, int(round(9 / RES)))                                     # ~9 m crowns
    crowns = ndi.binary_dilation(pc, structure=np.ones((ks, ks), bool))
    so = max(1, int(round(5 / RES)))
    shadow = np.roll(np.roll(crowns, so, 0), so, 1) & ~crowns & zone
    img[shadow] *= 0.72
    img[crowns] = img[crowns] * 0.45 + hexrgb("#4f7a2c") * 0.55
    if not PREHUMAN:   # brab (palmyra) palms scattered over the hills and fields of the seven islands:
        # James Wales's views from Belmont (1791-92) show them standing everywhere on slopes and paddy
        sev = up(SEVEN30, R, C) > 0.5
        bz = sev & np.isin(cls, (8, 9))
        bp = bz & (hash01(R, C, 51) < 0.00008 * PIX_M2)
        kb = max(2, int(round(10 / RES)))
        bc = ndi.binary_dilation(bp, structure=np.hypot(*np.mgrid[-kb:kb + 1, -kb:kb + 1]) <= kb * 0.55)
        bs = np.roll(np.roll(bc, max(1, kb // 2), 0), max(1, kb // 2), 1) & ~bc & bz
        img[bs] *= 0.75
        img[bc] = img[bc] * 0.35 + hexrgb("#3d5f2a") * 0.65
    # surf on swell-exposed shores
    wat = water | (cls == 5)                                           # tidal sand counts as sea: foam breaks on the beach
    d = ndi.distance_transform_edt(wat) * RES
    opn = up(OPN, R, C)
    surf = wat & (d < 60) & (opn > 0.3)
    fade = np.clip(1 - d / 60, 0, 1) * np.clip((opn - 0.3) / 0.4, 0, 1) * (0.55 + 0.45 * np.abs(canopy))
    img += (1 - img) * (0.75 * fade * surf)[..., None]
    edge = ndi.binary_dilation(wat, iterations=1) & ~wat
    img[edge] *= 0.85
    # rivers & streams on land and mud (modern OSM courses; channelised in the lowlands today)
    ttr = TR * _A.translation(c0, r0)
    rv = rasterize(RIVERS, out_shape=(h, w), transform=ttr, fill=0, all_touched=True)
    on = (rv > 0) & ~water
    if on.any():
        a = np.where(rv[on] == 2, 0.85, 0.6)[:, None]
        img[on] = img[on] * (1 - a) + wcol[on] * a
        bank = ndi.binary_dilation(rv > 0, iterations=1) & ~(rv > 0) & ~water
        img[bank] *= 0.9
    return img

if "--test" in sys.argv:        # render one tile over Bandra/Mahim for a quick look
    from pyproj import Transformer
    from PIL import Image
    x, y = Transformer.from_crs(4326, crs, always_xy=True).transform(float(__import__('os').environ.get('TLON',72.835)), float(__import__('os').environ.get('TLAT',19.045)))
    cc, rr = ~TR * (x, y); rr, cc = int(rr) - TILE // 2, int(cc) - TILE // 2
    img = render(rr - MARGIN, cc - MARGIN, TILE + 2 * MARGIN, TILE + 2 * MARGIN)[MARGIN:-MARGIN, MARGIN:-MARGIN]
    Image.fromarray(np.clip(img * 255, 0, 255).astype("uint8")).save(sys.argv[sys.argv.index("--test") + 1]); sys.exit()
prof = dict(driver="GTiff", height=GH, width=GW, count=3, dtype="uint8", crs=crs, transform=TR,
            compress="deflate", tiled=True, blockxsize=512, blockysize=512, photometric="RGB", BIGTIFF="IF_SAFER")
n_t = ((GH + TILE - 1) // TILE) * ((GW + TILE - 1) // TILE); k = 0
PATCH = None
if "--patch" in sys.argv:   # re-render only the tiles touching lon0,lat0,lon1,lat1 into the existing output
    from pyproj import Transformer
    lo0, la0, lo1, la1 = map(float, sys.argv[sys.argv.index("--patch") + 1].split(","))
    _T = Transformer.from_crs(4326, crs, always_xy=True)
    (px0, py0), (px1, py1) = _T.transform(lo0, la0), _T.transform(lo1, la1)
    (pc0, pr1), (pc1, pr0) = ~TR * (px0, py0), ~TR * (px1, py1)
    PATCH = (pr0, pr1, pc0, pc1)
with rasterio.open(OUT, "r+" if PATCH else "w", **({} if PATCH else prof)) as o:
    for r in range(0, GH, TILE):
        for c in range(0, GW, TILE):
            k += 1
            if PATCH and (r + TILE < PATCH[0] or r > PATCH[1] or c + TILE < PATCH[2] or c > PATCH[3]): continue
            h_, w_ = min(TILE, GH - r), min(TILE, GW - c)
            r0, c0 = max(r - MARGIN, 0), max(c - MARGIN, 0)
            r1, c1 = min(r + h_ + MARGIN, GH), min(c + w_ + MARGIN, GW)
            img = render(r0, c0, r1 - r0, c1 - c0)
            core = img[r - r0:r - r0 + h_, c - c0:c - c0 + w_]
            out = np.clip(core * 255, 0, 255).astype("uint8")
            for i in range(3):
                o.write(out[..., i], i + 1, window=Window(c, r, w_, h_))
            print(f"tile {k}/{n_t}", flush=True)
with rasterio.open(OUT, "r+") as o:
    o.build_overviews([2, 4, 8, 16, 32], rasterio.enums.Resampling.average)
print("wrote", OUT, GW, "x", GH, f"({RES:g} m)")
