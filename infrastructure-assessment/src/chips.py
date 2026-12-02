"""Before/after image chips around change clusters for visual verification."""
import sys
from pathlib import Path
import numpy as np, rasterio, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[1]

def chip(date, x, y, half):
    with rasterio.open(ROOT / f"data/raw/{date}.tif") as s:
        w = from_bounds(x - half, y - half, x + half, y + half, s.transform)
        a = s.read([3, 2, 1], window=w, boundless=True).astype("float32")
    lo, hi = np.percentile(a, 2), np.percentile(a, 98)
    return np.moveaxis(np.clip((a - lo) / (hi - lo + 1e-6), 0, 1), 0, -1)

def sheet(gpkg, t0, t1, out, ids=None, half=900, ncol=4):
    g = gpd.read_file(gpkg)
    g = g[g.cid.isin(ids)] if ids else g.head(16)
    n = len(g); nrow = int(np.ceil(n / ncol * 1.0))
    fig, axs = plt.subplots(nrow, ncol * 2, figsize=(ncol * 5, nrow * 2.7))
    axs = np.atleast_2d(axs)
    for ax in axs.flat: ax.set_axis_off()
    for i, (_, r) in enumerate(g.iterrows()):
        c = r.geometry.centroid
        ax0, ax1 = axs[i // ncol, (i % ncol) * 2], axs[i // ncol, (i % ncol) * 2 + 1]
        ax0.imshow(chip(t0, c.x, c.y, half)); ax1.imshow(chip(t1, c.x, c.y, half))
        gx = gpd.GeoSeries([r.geometry], crs=g.crs)
        for ax in (ax0, ax1):
            gx.boundary.plot(ax=ax, color="red", lw=0.6, transform=None) if False else None
        ax0.set_title(f"{r.cid} {t0}\n{r.lat},{r.lon}", fontsize=7)
        ax1.set_title(f"{r.type} {r.area_ha:.1f} ha\n{t1}", fontsize=7)
    fig.tight_layout(); fig.savefig(out, dpi=100)

if __name__ == "__main__":
    t0, t1, out = sys.argv[1], sys.argv[2], sys.argv[3]
    ids = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    sheet(ROOT / f"data/processed/change_{t0}_{t1}.gpkg", t0, t1, out, ids)
