"""Export the Gangotri 3D model data for the web page: heights (heights.json), textures and label positions.
Same sources as twin_render.py: Sentinel-2 L2A scene from twin_meta.json, Copernicus DEM GLO-30.
Usage: python twin_export.py <out_dir>
"""
import json, sys, urllib.request
import numpy as np, rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds, reproject, Resampling, transform as wtransform
from PIL import Image

OUT = sys.argv[1]
BBOX = [79.03, 30.72, 79.33, 30.95]
TEX = (1280, 1460)      # rows, cols of texture (~20 m)
MESH = (320, 365)       # rows, cols of height grid (~80 m)
meta = json.load(open("twin/twin_meta.json"))
it = json.load(urllib.request.urlopen(
    f"https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/{meta['scene']}", timeout=60))

def grid(shape):
    with rasterio.open(it["assets"]["red"]["href"]) as src:
        b = transform_bounds("EPSG:4326", src.crs, *BBOX)
        win = from_bounds(*b, transform=src.transform)
        tr = src.window_transform(win) * rasterio.Affine.scale(win.width / shape[1], win.height / shape[0])
        return win, tr, src.crs

bands = []
for name in ("red", "green", "blue"):
    a = it["assets"][name]
    rb = (a.get("raster:bands") or [{}])[0]
    scale, offset = rb.get("scale", 1e-4), rb.get("offset", -0.1)
    with rasterio.open(a["href"]) as src:
        b = transform_bounds("EPSG:4326", src.crs, *BBOX)
        win = from_bounds(*b, transform=src.transform)
        dn = src.read(1, window=win, out_shape=TEX, resampling=Resampling.average).astype("float32")
    bands.append(np.where(dn > 0, np.maximum(dn * scale + offset, 0.001), 0.001))
refl = np.clip(np.stack(bands, -1) / 0.95, 0, 1)
_, trT, crs = grid(TEX)
_, trM, _ = grid(MESH)

DEM = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N30_00_E079_00_DEM/"
       "Copernicus_DSM_COG_10_N30_00_E079_00_DEM.tif")
demT = np.zeros(TEX, "float32"); demM = np.zeros(MESH, "float32")
with rasterio.open(DEM) as src:
    reproject(rasterio.band(src, 1), demT, dst_transform=trT, dst_crs=crs, resampling=Resampling.bilinear)
    reproject(rasterio.band(src, 1), demM, dst_transform=trM, dst_crs=crs, resampling=Resampling.average)

# satellite texture: gamma lift plus a light baked hillshade for fine relief
gy, gx = np.gradient(demT, abs(trT.e), abs(trT.a))
slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
az, alt = np.radians(225), np.radians(40)
hs = np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)
img = np.clip(refl ** (1 / 1.9) * (0.78 + 0.22 * hs[..., None]), 0, 1)
Image.fromarray((img * 255).astype("uint8")).save(f"{OUT}/texture.jpg", quality=84, optimize=True)

# elevation-band texture: 500 m bands tinted over the image, with band edges drawn
levels = np.arange(3500, 7001, 500)
cols = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in [l["color"] for l in meta["legend"]]], "float32") / 255
idx = np.clip(np.digitize(demT, levels) - 1, 0, len(cols) - 1)
tint = cols[idx]
bimg = img * 0.55 + tint * 0.45
edge = (np.diff(idx, axis=0, prepend=idx[:1]) != 0) | (np.diff(idx, axis=1, prepend=idx[:, :1]) != 0)
bimg[edge] = [0.08, 0.14, 0.23]
Image.fromarray((np.clip(bimg, 0, 1) * 255).astype("uint8")).save(f"{OUT}/bands.jpg", quality=84, optimize=True)

# heights (metres, one row per line, row 0 = north)
with open(f"{OUT}/heights.json", "w") as f:
    f.write("[\n" + ",\n".join(json.dumps(r) for r in np.round(demM).astype(int).tolist()) + "\n]\n")

def to_grid(lon, lat):
    xs, ys = wtransform("EPSG:4326", crs, [lon], [lat])
    c, r = ~trM * (xs[0], ys[0])
    return c / MESH[1], r / MESH[0]

gu, gv = to_grid(79.082, 30.926)
r, c = np.unravel_index(np.argmax(demM), demM.shape)
labels = [
    {"id": "gaumukh", "name": "Gaumukh", "note": "snout of Gangotri Glacier, source of the Bhagirathi", "u": gu, "v": gv},
    {"id": "trunk", "name": "Gangotri Glacier", "note": "main glacier trunk", "u": 240 / 730, "v": 325 / 640},
    {"id": "high", "name": f"{int(round(float(demM.max()))):,} m", "note": "highest point in this view",
     "u": (c + 0.5) / MESH[1], "v": (r + 0.5) / MESH[0]},
]
json.dump({
    "scene": meta["scene"], "date": meta["date"], "rows": MESH[0], "cols": MESH[1],
    "width_m": abs(trM.a) * MESH[1], "height_m": abs(trM.e) * MESH[0],
    "elev_min": float(demM.min()), "elev_max": float(demM.max()),
    "bbox": BBOX, "legend": meta["legend"], "labels": labels,
}, open(f"{OUT}/model.json", "w"), indent=1)
print("done", MESH, demM.min(), demM.max(), labels)
