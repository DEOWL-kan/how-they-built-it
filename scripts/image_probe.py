#!/usr/bin/env python3
"""Probe a static image for how it was actually made.

Answers the questions you need before you can reproduce a competitor's
background/visual: is it a flat gradient or does it carry grain? where is the
light centred? what is the colour ramp? what is the minimum pixel contrast for a supplied foreground?

Requires ffmpeg/ffprobe on PATH. Deliberately stdlib-only otherwise — Pillow is
not installed on many machines and this has to work everywhere.

Usage:
    image_probe.py bg.png
    image_probe.py bg.png --grid 9x20          # gradient structure readout
    image_probe.py bg.png --contrast '#1E2C28,#5C756F'
    image_probe.py bg.png --hue                # HSL of sampled colours
"""
import argparse
import colorsys
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile


def _run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"command failed: {' '.join(cmd)}\n{p.stderr.strip()}")
    return p.stdout.strip()


def require_ffmpeg():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found on PATH. Install ffmpeg first.")


def parse_crop(crop):
    wh, _, xy = crop.partition("+")
    w, h = (int(v) for v in wh.lower().split("x"))
    parts = xy.split("+") if xy else []
    x = int(parts[0]) if len(parts) >= 1 and parts[0] else 0
    y = int(parts[1]) if len(parts) >= 2 and parts[1] else 0
    if w <= 0 or h <= 0 or x < 0 or y < 0:
        raise ValueError(f"invalid crop {crop!r}: expected WxH+X+Y")
    return w, h, x, y


def dimensions(path):
    out = _run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height,pix_fmt",
                "-of", "csv=p=0", path])
    w, h, pix = out.split(",")[:3]
    return int(w), int(h), pix


def raw_rgb(path, w=None, h=None, crop=None):
    """Decode first frame to raw RGB24, optionally cropped and rescaled."""
    with tempfile.NamedTemporaryFile(suffix=".raw", delete=False) as f:
        tmp = f.name
    filters = []
    if crop:
        cw, ch, cx, cy = parse_crop(crop)
        filters.append(f"crop={cw}:{ch}:{cx}:{cy}")
    if w and h:
        filters.append(f"scale={w}:{h}")
    cmd = ["ffmpeg", "-loglevel", "error", "-i", path]
    if filters:
        cmd += ["-vf", ",".join(filters)]
    cmd += ["-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", tmp, "-y"]
    try:
        _run(cmd)
        with open(tmp, "rb") as fh:
            data = fh.read()
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return data


def hexof(r, g, b):
    return "#%02X%02X%02X" % (r, g, b)


def luminance_rgb(r, g, b):
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def luminance(hexv):
    r, g, b = (int(hexv[i:i + 2], 16) for i in (1, 3, 5))
    return luminance_rgb(r, g, b)


def contrast_lums(l1, l2):
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return (hi + 0.05) / (lo + 0.05)


def contrast(a, b):
    return contrast_lums(luminance(a), luminance(b))


def grain_report(data, w, h):
    """Horizontal and vertical neighbour max-channel RGB deltas.

    Why this matters: a PNG can be large for two very different reasons — it
    carries grain/texture, or it is a smooth diagonal gradient (which defeats
    PNG row filters). File size alone cannot tell you which. Checking both axes
    across all three RGB channels catches vertical stripes in R/B and horizontal
    banding that a single-axis green-channel scan missed.
    """
    diffs = []
    ystep = max(1, h // 300)
    xstep = max(1, w // 300)
    for y in range(0, h, ystep):
        base = y * w * 3
        for x in range(w - 1):
            p = base + x * 3
            diffs.append(max(abs(data[p] - data[p + 3]),
                             abs(data[p + 1] - data[p + 4]),
                             abs(data[p + 2] - data[p + 5])))
    stride = w * 3
    for x in range(0, w, xstep):
        for y in range(h - 1):
            p = y * stride + x * 3
            q = p + stride
            diffs.append(max(abs(data[p] - data[q]),
                             abs(data[p + 1] - data[q + 1]),
                             abs(data[p + 2] - data[q + 2])))
    if not diffs:
        return None
    mean = sum(diffs) / len(diffs)
    sd = statistics.pstdev(diffs)
    ge3 = sum(1 for v in diffs if v >= 3) / len(diffs)
    nonzero = sum(1 for v in diffs if v) / len(diffs)
    if ge3 < 0.02:
        verdict = "FLAT GRADIENT — no grain. Reproducible with pure CSS/Flutter gradients."
    elif ge3 < 0.25:
        verdict = "light grain / dithering present"
    else:
        verdict = "HEAVY GRAIN — this is a texture layer, not a gradient"
    return mean, sd, nonzero, ge3, verdict


def grid_report(path, gw, gh, crop=None):
    """Downsample to a tiny grid and print it — reveals gradient geometry.

    Reading a 9x20 grid of hex values tells you instantly whether the light is
    centred or hugging an edge, and whether the bottom shifts neutral (a common
    trick: baking the button-area scrim straight into the background gradient).
    """
    data = raw_rgb(path, gw, gh, crop=crop)
    rows = []
    for y in range(gh):
        row = []
        for x in range(gw):
            i = (y * gw + x) * 3
            row.append(hexof(data[i], data[i + 1], data[i + 2]))
        rows.append(row)
    return rows, data


def saturation_peak(data, gw, gh):
    """Locate the cell with the strongest colour — the chroma peak.

    On a dark background that cell IS the light source. On a light background it
    is the deepest tint, which is the opposite end of the ramp — measured on a
    white-to-pale-blue sign-in background, the peak sat on the darkest blue.
    So report it as "chroma peak" and let the caller say which it is.

    Uses chroma (max channel - min channel), NOT HLS saturation. HLS saturation
    blows up near white: a near-white pixel with a faint tint reports ~79%
    saturation and hijacks the result, pointing you at the brightest corner
    instead of the actual colour centre. Chroma measures how far the pixel is
    from grey, which is what "where is the tint strongest" actually means.
    """
    best = None
    for y in range(gh):
        for x in range(gw):
            i = (y * gw + x) * 3
            r, g, b = data[i], data[i + 1], data[i + 2]
            chroma = max(r, g, b) - min(r, g, b)
            if best is None or chroma > best[0]:
                best = (chroma, x, y, hexof(r, g, b))
    return best


def peak_role(peak_hex, cells):
    """Is the chroma peak the light source, or the far end of the ramp?

    On a dark background the most colourful cell IS the glow. On a light
    background it is the deepest tint — the opposite end. Decided by comparing
    it to the image average, not assumed.
    """
    mean_l = statistics.mean(luminance(c) for c in cells)
    pl = luminance(peak_hex)
    if abs(pl - mean_l) < 1e-6:
        return "uniform luminance — flat colour or equal-brightness surface"
    if pl > mean_l:
        return "light source / glow — brighter than the image average"
    return ("deepest tint, darker than the image average — on a light "
            "background this is the FAR END of the ramp, not the light")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--grid", default="9x20", help="downsample grid, e.g. 9x20 (default) or 0 to skip")
    ap.add_argument("--crop", help="WxH+X+Y — crop to the region of interest (e.g. text band)")
    ap.add_argument("--contrast", help="comma-separated foreground hex colours to test against all decoded pixels")
    ap.add_argument("--hue", action="store_true", help="print HSL for sampled colours")
    ap.add_argument("--json", action="store_true", help="print machine-readable JSON summary instead of text")
    a = ap.parse_args()

    require_ffmpeg()
    src_w, src_h, pix = dimensions(a.image)
    if a.crop:
        w, h, _, _ = parse_crop(a.crop)
    else:
        w, h = src_w, src_h
    size = os.path.getsize(a.image)
    raw_bytes = src_w * src_h * (4 if "a" in pix else 3)

    full = raw_rgb(a.image, crop=a.crop) if a.crop else raw_rgb(a.image)
    g = grain_report(full, w, h)

    grid_data = None
    if a.grid and a.grid != "0":
        gw, gh = (int(v) for v in a.grid.lower().split("x"))
        if gw < 1 or gh < 1:
            sys.exit(f"invalid --grid {a.grid!r}: width and height must be >= 1")
        rows, small = grid_report(a.image, gw, gh, crop=a.crop) if a.crop else grid_report(a.image, gw, gh)
        peak = saturation_peak(small, gw, gh)
        role = None
        if peak:
            c, x, y, hx = peak
            role = peak_role(hx, [hexof(small[i], small[i + 1], small[i + 2])
                                  for i in range(0, gw * gh * 3, 3)])
        corner_coords = {"top-left": (0, 0), "top-right": (gw - 1, 0),
                         "bottom-left": (0, gh - 1), "bottom-right": (gw - 1, gh - 1),
                         "centre": (gw // 2, gh // 2)}
        corners = {}
        corners_hsl = {}
        for nm, (cx, cy) in corner_coords.items():
            i = (cy * gw + cx) * 3
            corners[nm] = hexof(small[i], small[i + 1], small[i + 2])
            hh, ll, ss = colorsys.rgb_to_hls(small[i] / 255, small[i + 1] / 255, small[i + 2] / 255)
            corners_hsl[nm] = {"h": round(hh * 360, 1), "s": round(ss * 100, 1), "l": round(ll * 100, 1)}
        grid_data = {"gw": gw, "gh": gh, "rows": rows, "peak": peak, "role": role,
                     "corners": corners, "corners_hsl": corners_hsl}

    contrast_rows = []
    if a.contrast:
        colours = {full[i:i + 3] for i in range(0, len(full), 3)}
        lum_map = [(rgb, luminance_rgb(rgb[0], rgb[1], rgb[2])) for rgb in colours]
        for fg in [c.strip() for c in a.contrast.split(",") if c.strip()]:
            fg_l = luminance(fg)
            bg_rgb, bg_l = min(lum_map, key=lambda item: contrast_lums(fg_l, item[1]))
            contrast_rows.append((fg, contrast_lums(fg_l, bg_l), hexof(*bg_rgb)))

    if a.json:
        payload = {
            "tool": "image_probe",
            "image": os.path.basename(a.image),
            "width": src_w,
            "height": src_h,
            "analysed_width": w,
            "analysed_height": h,
            "crop": a.crop,
            "pix_fmt": pix,
            "size_bytes": size,
            "grain": None if not g else {
                "mean_delta": round(g[0], 3), "sd": round(g[1], 3),
                "nonzero_ratio": round(g[2], 4), "ge3_ratio": round(g[3], 4), "verdict": g[4],
            },
            "gradient": None if not grid_data else {
                "grid": f"{grid_data['gw']}x{grid_data['gh']}",
                "chroma_peak": None if not grid_data["peak"] else {
                    "x_pct": round(grid_data["peak"][1] / max(grid_data["gw"] - 1, 1) * 100, 1),
                    "y_pct": round(grid_data["peak"][2] / max(grid_data["gh"] - 1, 1) * 100, 1),
                    "hex": grid_data["peak"][3],
                    "chroma": grid_data["peak"][0],
                    "role": grid_data["role"],
                },
                "corners": grid_data["corners"],
                "corners_hsl": grid_data["corners_hsl"] if a.hue else None,
            },
            "contrast": [{"fg": fg, "min_ratio": round(r, 2), "worst_bg": bg}
                         for fg, r, bg in contrast_rows],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    print(f"# {os.path.basename(a.image)}")
    crop_note = f"  crop {a.crop}" if a.crop else ""
    print(f"  {src_w}x{src_h}  {pix}  {size/1024:.0f} KB  (compression {raw_bytes/size:.1f}:1){crop_note}")
    print("  NOTE: compression ratio alone does NOT prove grain — check the delta stats below.")

    if g:
        mean, sd, nonzero, ge3, verdict = g
        print(f"\n## Grain")
        print(f"  neighbour delta  mean {mean:.2f}  sd {sd:.2f}")
        print(f"  non-zero {nonzero*100:.1f}%   >=3 {ge3*100:.1f}%")
        print(f"  => {verdict}")

    if grid_data:
        gw, gh = grid_data["gw"], grid_data["gh"]
        print(f"\n## Gradient structure ({gw}x{gh} downsample)")
        for row in grid_data["rows"]:
            print("  " + "  ".join(row))
        if grid_data["peak"]:
            c, x, y, hx = grid_data["peak"]
            print(f"\n  chroma peak: x={x}/{max(gw-1, 1)} ({x/max(gw-1, 1)*100:.0f}%), "
                  f"y={y}/{max(gh-1, 1)} ({y/max(gh-1, 1)*100:.0f}%)  {hx}  chroma={c}")
            print(f"  => {grid_data['role']}")
            print("  (edge-hugging + vertically offset reads as 'light'; centred reads as 'CSS')")
        print()
        for nm, hx in grid_data["corners"].items():
            print(f"  {nm:<13} {hx}")
        if a.hue:
            print()
            for nm, hsl in grid_data["corners_hsl"].items():
                print(f"  {nm:<13} H{hsl['h']:6.1f}  S{hsl['s']:5.1f}  L{hsl['l']:5.1f}")

    if contrast_rows:
        print("\n## Contrast (all decoded RGB pixels; not an accessibility verdict)")
        for fg, worst, bg in contrast_rows:
            print(f"  {fg}  minimum pixel contrast {worst:5.2f}  at {bg}")
        print("  Use an opaque, composited background crop beneath the intended text.")
        print("  Text placement, size, overlays and transparency are not evaluated.")
        print("  A screenshot containing text compares that text against itself.")


if __name__ == "__main__":
    main()
