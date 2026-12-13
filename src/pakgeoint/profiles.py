"""Cross-sections along a line (a road, a railway) from Sentinel-2.

A linear feature only a few pixels wide is easier to measure across than to
map: at regular steps along its centreline we take a short profile at right
angles to it. A new embankment shows as a bright bump in the middle of each
profile; undisturbed desert gives a flat profile.

    stations(line_lonlat, step)          points every `step` m along the line, with
                                         the direction at right angles
    sample(prefixes, st, offsets, ...)   pixel values at each station and offset
"""
from __future__ import annotations

import numpy as np
from rasterio.warp import transform as warp_xy

from . import s2

CRS = "EPSG:32642"   # UTM 42N: the Thar study area


def stations(line_lonlat, step=100.0, crs=CRS):
    """Points every `step` metres along a polyline, and unit normals.

    Returns dict with x, y (m), nx, ny (unit vector at right angles to the
    line, pointing left of the direction of travel), and km from the start.
    """
    lon, lat = zip(*line_lonlat)
    xs, ys = warp_xy("EPSG:4326", crs, list(lon), list(lat))
    xs, ys = np.array(xs), np.array(ys)
    seg = np.hypot(np.diff(xs), np.diff(ys))
    cum = np.concatenate([[0], np.cumsum(seg)])
    d = np.arange(0, cum[-1], step)
    x = np.interp(d, cum, xs)
    y = np.interp(d, cum, ys)
    # direction from neighbouring points, smoothed over ~500 m
    k = max(1, int(250 / step))
    dx = np.gradient(np.convolve(np.pad(x, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid"))
    dy = np.gradient(np.convolve(np.pad(y, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid"))
    n = np.hypot(dx, dy)
    return {"x": x, "y": y, "nx": -dy / n, "ny": dx / n, "km": d / 1000}


def to_lonlat(x, y, crs=CRS):
    lon, lat = warp_xy(crs, "EPSG:4326", list(x), list(y))
    return np.array(lon), np.array(lat)


def sample(prefixes, st, offsets, bands, res=10, chunk=50, crs=CRS):
    """Values of `bands` at every station and offset (m, along the normal).

    Reads the imagery in chunks of `chunk` stations so only boxes along the
    line are downloaded. Returns {band: array (n_stations, n_offsets)}; pixels
    outside the pass's coverage are 0.
    """
    offsets = np.asarray(offsets, float)
    n = len(st["x"])
    out = {b: np.zeros((n, len(offsets)), "uint16") for b in bands}
    pad = np.abs(offsets).max() + 3 * res
    for i0 in range(0, n, chunk):
        sl = slice(i0, min(n, i0 + chunk))
        px = st["x"][sl, None] + st["nx"][sl, None] * offsets[None]
        py = st["y"][sl, None] + st["ny"][sl, None] * offsets[None]
        w, s_, e, nn = px.min() - pad, py.min() - pad, px.max() + pad, py.max() + pad
        lon, lat = to_lonlat([w, e, w, e], [s_, s_, nn, nn], crs)
        bbox = (lon.min(), lat.min(), lon.max(), lat.max())
        data, tr, _ = s2.read_box(prefixes, bands, bbox, res, crs=crs)
        col, row = ~tr * (px, py)
        col = np.clip(col.astype(int), 0, data[bands[0]].shape[1] - 1)
        row = np.clip(row.astype(int), 0, data[bands[0]].shape[0] - 1)
        for b in bands:
            out[b][sl] = data[b][row, col]
    return out
