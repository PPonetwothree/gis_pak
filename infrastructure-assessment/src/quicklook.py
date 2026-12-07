"""True-colour quicklook with a lon/lat grid, used to locate features."""
import sys
import numpy as np, rasterio, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rasterio.warp import transform

def rgb(path, bbox=None):
    with rasterio.open(path) as s:
        win = None
        if bbox:
            from rasterio.warp import transform_bounds
            from rasterio.windows import from_bounds
            win = from_bounds(*transform_bounds("EPSG:4326", s.crs, *bbox), s.transform)
        a = s.read([3, 2, 1], window=win).astype("float32")
        t = s.window_transform(win) if win else s.transform
        crs = s.crs
    a = np.clip(a / 2800.0, 0, 1) ** 0.8
    return np.moveaxis(a, 0, -1), t, crs

def plot(path, out, bbox=None, step=0.05):
    img, t, crs = rgb(path, bbox)
    h, w = img.shape[:2]
    fig, ax = plt.subplots(figsize=(14, 14 * h / w))
    ax.imshow(img)
    # grid lines
    xs, ys = [t.c, t.c + w * t.a], [t.f, t.f + h * t.e]
    lons, lats = transform(crs, "EPSG:4326", xs, ys)
    for lon in np.arange(np.ceil(min(lons) / step) * step, max(lons), step):
        for lat in np.arange(np.ceil(min(lats) / step) * step, max(lats), step):
            X, Y = transform("EPSG:4326", crs, [lon], [lat])
            c, r = ~t * (X[0], Y[0])
            ax.plot(c, r, "y+", ms=10)
            ax.text(c + 5, r - 5, f"{lat:.2f},{lon:.2f}", color="yellow", fontsize=7)
    ax.set_axis_off(); fig.savefig(out, dpi=110, bbox_inches="tight")

if __name__ == "__main__":
    bbox = tuple(map(float, sys.argv[3].split(","))) if len(sys.argv) > 3 else None
    step = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
    plot(sys.argv[1], sys.argv[2], bbox, step)
