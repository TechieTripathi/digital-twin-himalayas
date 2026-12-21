"""Render a 3D 'digital twin' view of Gangotri Glacier from real open data.

Sentinel-2 L2A true colour (Earth Search STAC, AWS open data) draped on Copernicus DEM GLO-30.
Usage: python twin_render.py <out_dir>
"""
import json, sys, urllib.request
import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_bounds, reproject, Resampling
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = sys.argv[1]
BBOX = [79.03, 30.72, 79.33, 30.95]   # lon/lat: Gangotri Glacier from Gaumukh to the upper basin

# ---- 1. find a clear post-monsoon Sentinel-2 scene
body = {
    "collections": ["sentinel-2-l2a"], "bbox": BBOX, "limit": 50,
    "datetime": "2021-10-01T00:00:00Z/2024-11-30T23:59:59Z",
    "query": {"eo:cloud_cover": {"lt": 3}},
}
req = urllib.request.Request("https://earth-search.aws.element84.com/v1/search",
                             data=json.dumps(body).encode(), headers={"Content-Type": "application/json",
                                                                      "User-Agent": "deck-figure/1.0"})
items = json.load(urllib.request.urlopen(req, timeout=60))["features"]
# prefer October-November (least seasonal snow), then lowest cloud
def score(it):
    m = int(it["properties"]["datetime"][5:7])
    return (0 if m in (10, 11) else 1, it["properties"]["eo:cloud_cover"])
items.sort(key=score)
print("candidates:", [(i["id"], i["properties"]["eo:cloud_cover"]) for i in items[:6]])

def read_scene(it, shape=(640, 730)):
    out = []
    for band in ("red", "green", "blue"):
        a = it["assets"][band]
        rb = (a.get("raster:bands") or [{}])[0]
        scale, offset = rb.get("scale", 1e-4), rb.get("offset", -0.1)
        with rasterio.open(a["href"]) as src:
            b = transform_bounds("EPSG:4326", src.crs, *BBOX)
            win = from_bounds(*b, transform=src.transform)
            dn = src.read(1, window=win, out_shape=shape, resampling=Resampling.average).astype("float32")
            tr = src.window_transform(win) * rasterio.Affine.scale(win.width / shape[1], win.height / shape[0])
            crs = src.crs
        out.append(np.where(dn > 0, np.maximum(dn * scale + offset, 0.001), np.nan))
    return np.stack(out), tr, crs

chosen = None
for it in items[:8]:
    rgb, tr, crs = read_scene(it)
    nodata_frac = float(np.isnan(rgb).any(0).mean())
    print(it["id"], "nodata", round(nodata_frac, 3))
    if nodata_frac < 0.01:
        chosen = it
        break
assert chosen, "no full-coverage scene"
date = chosen["properties"]["datetime"][:10]
print("using", chosen["id"], date)

# ---- 2. Copernicus DEM on the same grid
dem_url = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N30_00_E079_00_DEM/"
           "Copernicus_DSM_COG_10_N30_00_E079_00_DEM.tif")
dem = np.zeros(rgb.shape[1:], dtype="float32")
with rasterio.open(dem_url) as src:
    reproject(rasterio.band(src, 1), dem, dst_transform=tr, dst_crs=crs, resampling=Resampling.bilinear)
print("elevation range", dem.min(), dem.max())

# ---- 3. 3D drape
refl = np.clip(np.nan_to_num(rgb).transpose(1, 2, 0) / 0.95, 0, 1)
img = refl ** (1 / 1.9)                                     # keep snow texture, lift rock and shadow
# hillshade from the DEM (sun from the south-west) for depth
gy, gx = np.gradient(dem, abs(tr.e), abs(tr.a))
slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
az, alt = np.radians(225), np.radians(40)
hs = np.clip(np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect), 0, 1)
img = np.clip(img * (0.62 + 0.38 * hs[..., None]), 0, 1)
h, w = dem.shape
px = abs(tr.a)
x = np.arange(w) * px / 1000.0
y = (h - np.arange(h)) * px / 1000.0                        # north up
X, Y = np.meshgrid(x, y)
Z = dem / 1000.0

fig = plt.figure(figsize=(16, 9), dpi=150)
fig.patch.set_alpha(0)
ax = fig.add_axes([-0.12, -0.18, 1.24, 1.36], projection="3d")
ax.plot_surface(X, Y, Z, facecolors=img, rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False)
ax.set_box_aspect((x.max(), y.max(), (Z.max() - Z.min()) * 1.6))
ax.view_init(elev=40, azim=-58)
ax.set_axis_off()
ax.set_facecolor((0, 0, 0, 0))
fig.savefig(f"{OUT}/twin_3d.png", transparent=True)
plt.close(fig)

# ---- 4. flat true-colour map with 500 m elevation bands (the melt model's units)
levels = np.arange(3500, 7001, 500)
cmap = matplotlib.colormaps["YlGnBu"]
cols = [cmap(0.25 + 0.7 * i / (len(levels) - 2)) for i in range(len(levels) - 1)]
fig = plt.figure(figsize=(w / 100, h / 100), dpi=200)
ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(img)
ax.contourf(dem, levels=levels, colors=cols, alpha=0.38)
ax.contour(dem, levels=levels, colors="#14243A", linewidths=0.6, alpha=0.7)
ax.set_axis_off()
fig.savefig(f"{OUT}/twin_bands.png")
plt.close(fig)
legend = [{"from": int(levels[i]), "to": int(levels[i + 1]),
           "color": matplotlib.colors.to_hex(cols[i])} for i in range(len(cols))]

json.dump({"scene": chosen["id"], "date": date, "elev_min": float(dem.min()), "elev_max": float(dem.max()),
           "pixel_m": px, "legend": legend}, open(f"{OUT}/twin_meta.json", "w"))
print("done")
