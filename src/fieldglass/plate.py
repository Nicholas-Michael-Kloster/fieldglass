"""Plate extraction, perspective deskew, illumination cleaning, SVG tracing, and 2x4 Braille rendering."""

from __future__ import annotations

from collections.abc import Sequence as AbcSequence
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import math
import numbers
import os
from pathlib import Path
import subprocess
import tempfile
import time
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy import ndimage

from .metrics import (
    a_tau as kloster_a_tau,
    luminance_to_8state,
    quartic_purity_m4,
    renyi_h2,
    shannon_h1,
)

# Standard Unicode Braille (U+2800..U+28FF) bit weights for (row 0..3, col 0..1)
DOT_BITS: tuple[tuple[int, int], ...] = (
    (0x01, 0x08),
    (0x02, 0x10),
    (0x04, 0x20),
    (0x40, 0x80),
)

BAYER_4X4 = np.array(
    [
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5],
    ],
    dtype=np.float32,
) / 16.0


def laplacian_sharpness(image: Image.Image) -> float:
    """Measure focus sharpness via variance of the discrete 2D Laplacian."""
    gray = image.convert("L")
    w, h = gray.size
    crop = gray.crop((int(w * 0.10), int(h * 0.12), int(w * 0.92), int(h * 0.88)))
    crop.thumbnail((720, 1280))
    arr = np.asarray(crop, dtype=np.float32)
    return float(ndimage.laplace(arr).var())


def extract_sharpest_frame(
    video_path: str | Path,
    out_png: str | Path,
    *,
    start_sec: float = 0.0,
    duration_sec: float = 2.0,
    sample_fps: int = 8,
) -> dict[str, Any]:
    """Scan [start_sec, start_sec + duration_sec] and extract the sharpest frame losslessly via ffmpeg."""
    src = Path(video_path).expanduser().resolve()
    dst = Path(out_png).expanduser().resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        cdir = Path(tmp)
        subprocess.run(
            [
                "ffmpeg", "-v", "error",
                "-ss", f"{start_sec:.3f}", "-t", f"{duration_sec:.3f}",
                "-i", str(src), "-vf", f"fps={sample_fps}", "-q:v", "2",
                str(cdir / "cand_%04d.jpg"),
            ],
            check=True,
        )
        cands = sorted(cdir.glob("cand_*.jpg"))
        if not cands:
            raise RuntimeError(f"No frames extracted from {src} at {start_sec}s+{duration_sec}s")
        scored = []
        for idx, p in enumerate(cands):
            with Image.open(p) as im:
                sc = laplacian_sharpness(im)
            scored.append((sc, start_sec + idx / float(sample_fps), p))
        best_sc, best_ts, _ = max(scored, key=lambda x: x[0])

    subprocess.run(
        [
            "ffmpeg", "-v", "error",
            "-ss", f"{best_ts:.3f}", "-i", str(src),
            "-frames:v", "1", "-y", str(dst),
        ],
        check=True,
    )
    with Image.open(dst) as final_im:
        size = list(final_im.size)
    return {
        "out_png": str(dst),
        "timestamp_sec": round(best_ts, 3),
        "sharpness": round(best_sc, 2),
        "size": size,
        "bytes": dst.stat().st_size,
    }


def _perspective_coeffs(
    dst_pts: Sequence[tuple[float, float]],
    src_pts: Sequence[tuple[float, float]],
) -> list[float]:
    matrix = []
    for (x, y), (u, v) in zip(dst_pts, src_pts):
        matrix.append([x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y])
        matrix.append([0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y])
    A = np.asarray(matrix, dtype=np.float64)
    B = np.asarray([c for pt in src_pts for c in pt], dtype=np.float64)
    try:
        solved = np.linalg.solve(A, B)
    except np.linalg.LinAlgError as exc:
        raise ValueError("corners_norm must form a non-degenerate quadrilateral") from exc
    if not np.all(np.isfinite(solved)):
        raise ValueError("corners_norm must form a non-degenerate quadrilateral")
    return [float(c) for c in solved]


def _contains_bool(obj: Any) -> bool:
    """Return True if obj is or contains a Python bool or numpy.bool_."""
    if isinstance(obj, (bool, np.bool_)):
        return True
    if isinstance(obj, np.ndarray):
        if obj.dtype == np.bool_:
            return True
        if obj.dtype == object:
            return any(_contains_bool(x) for x in obj.flat)
        return False
    if isinstance(obj, AbcSequence) and not isinstance(obj, (str, bytes, bytearray)):
        return any(_contains_bool(x) for x in obj)
    return False


def _require_finite_coord(val: Any, name: str) -> float:
    if isinstance(val, (bool, np.bool_)):
        raise ValueError(f"{name} must be a finite real number, not bool")
    if isinstance(val, np.ndarray):
        cur: Any = val
        seen: set[int] = set()
        while isinstance(cur, np.ndarray):
            obj_id = id(cur)
            if obj_id in seen:
                raise ValueError(f"{name} must be a scalar finite real number")
            seen.add(obj_id)
            if cur.ndim != 0:
                raise ValueError(f"{name} must be a scalar finite real number")
            if cur.dtype == np.bool_:
                raise ValueError(f"{name} must be a finite real number, not bool")
            if cur.dtype == object:
                cur = cur.item()
            else:
                break
        if isinstance(cur, (bool, np.bool_)):
            raise ValueError(f"{name} must be a finite real number, not bool")
    try:
        num = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite real number") from exc
    if not math.isfinite(num):
        raise ValueError(f"{name} must be finite")
    return num


def _require_positive_int_dim(val: Any, name: str) -> int:
    if isinstance(val, (bool, np.bool_)):
        raise ValueError(f"{name} must be a positive integer, not bool")
    if isinstance(val, np.ndarray):
        if val.ndim != 0:
            raise ValueError(f"{name} must be a scalar positive integer")
        if val.dtype == np.bool_:
            raise ValueError(f"{name} must be a positive integer, not bool")
        if val.dtype == object:
            cur: Any = val
            seen: set[int] = set()
            while isinstance(cur, np.ndarray):
                obj_id = id(cur)
                if obj_id in seen:
                    raise ValueError(f"{name} must be a scalar positive integer")
                seen.add(obj_id)
                if cur.ndim != 0:
                    raise ValueError(f"{name} must be a scalar positive integer")
                if cur.dtype == np.bool_:
                    raise ValueError(f"{name} must be a positive integer, not bool")
                if cur.dtype == object:
                    cur = cur.item()
                else:
                    break
            if isinstance(cur, (bool, np.bool_)):
                raise ValueError(f"{name} must be a positive integer, not bool")
            raise ValueError(f"{name} must be a positive integer")
        if not np.issubdtype(val.dtype, np.integer):
            raise ValueError(f"{name} must be a positive integer")
        iv = int(val)
    elif isinstance(val, numbers.Integral):
        iv = int(val)
    else:
        raise ValueError(f"{name} must be a positive integer")
    if iv <= 0:
        raise ValueError(f"{name} dimensions must be positive")
    return iv


def perspective_deskew(
    image: Image.Image,
    corners_norm: Sequence[tuple[float, float]],
    *,
    out_size: tuple[int, int] = (1500, 2250),
) -> Image.Image:
    """Warp a 4-corner quadrilateral (normalized 0..1 TL, TR, BR, BL) into a flat rectangular scan."""
    w, h = image.size
    if w <= 0 or h <= 0:
        raise ValueError("image dimensions must be positive")
    if (
        not isinstance(out_size, AbcSequence)
        or isinstance(out_size, (str, bytes, bytearray))
        or len(out_size) != 2
    ):
        raise ValueError("out_size must be a (width, height) pair")
    ow = _require_positive_int_dim(out_size[0], "out_size[0]")
    oh = _require_positive_int_dim(out_size[1], "out_size[1]")
    if len(corners_norm) != 4:
        raise ValueError("corners_norm must contain exactly 4 (x_frac, y_frac) points: TL, TR, BR, BL")
    src_pts: list[tuple[float, float]] = []
    for idx, corner in enumerate(corners_norm):
        if len(corner) != 2:
            raise ValueError(f"corners_norm[{idx}] must be an (x, y) pair")
        cx = _require_finite_coord(corner[0], f"corners_norm[{idx}][0]")
        cy = _require_finite_coord(corner[1], f"corners_norm[{idx}][1]")
        src_pts.append((cx * w, cy * h))
    dst_pts = [(0.0, 0.0), (float(ow), 0.0), (float(ow), float(oh)), (0.0, float(oh))]
    coeffs = _perspective_coeffs(dst_pts, src_pts)
    return image.transform((int(ow), int(oh)), Image.Transform.PERSPECTIVE, coeffs, resample=Image.Resampling.BICUBIC)


def load_oriented_rgb(image_path: str | Path) -> Image.Image:
    """Open an image and apply EXIF orientation transpose before converting to RGB."""
    with Image.open(Path(image_path).expanduser()) as im:
        oriented = ImageOps.exif_transpose(im)
        return oriented.convert("RGB")


def auto_orient_text(
    image: Image.Image,
    *,
    close_ratio_threshold: float = 0.62,
    var_ratio_threshold: float = 0.65,
    max_dim: int = 1024,
) -> tuple[Image.Image, dict[str, Any]]:
    """Detect 90-degree sideways printed text and rotate upright (0 cloud tokens).

    Uses 4-quadrant interior sampling (avoiding central book spines/gutters) with
    directional morphological closing (1x11 horizontal vs. 11x1 vertical) and
    orthogonal projection variance. Rotates 90 degrees CCW only when both ratios
    indicate vertical text baselines below their calibrated hysteresis bounds.
    """
    gray_im = image.convert("L")
    w, h = gray_im.size
    if min(w, h) < 64:
        return image, {
            "rotated_ccw_90": False,
            "close_ratio": 1.0,
            "var_ratio": 1.0,
            "quadrants_used": 0,
        }

    scale = min(1.0, float(max_dim) / float(max(w, h)))
    sw = max(64, int(round(w * scale)))
    sh = max(64, int(round(h * scale)))
    small = np.asarray(gray_im.resize((sw, sh), Image.Resampling.BILINEAR), dtype=np.float32)
    sigma = max(4.0, 18.0 * (max(sw, sh) / 1024.0))
    bg = ndimage.gaussian_filter(small, sigma=sigma)
    ink = np.clip((0.92 - small / np.maximum(bg, 15.0)) / 0.45, 0.0, 1.0)

    qh, qw = sh // 2, sw // 2
    my, mx = max(2, sh // 12), max(2, sw // 12)
    quads = [
        ink[my : max(my + 8, qh - my), mx : max(mx + 8, qw - mx)],
        ink[my : max(my + 8, qh - my), min(sw - 8, qw + mx) : max(sw - mx, min(sw, qw + mx + 8))],
        ink[min(sh - 8, qh + my) : max(sh - my, min(sh, qh + my + 8)), mx : max(mx + 8, qw - mx)],
        ink[
            min(sh - 8, qh + my) : max(sh - my, min(sh, qh + my + 8)),
            min(sw - 8, qw + mx) : max(sw - mx, min(sw, qw + mx + 8)),
        ],
    ]

    h_vars: list[float] = []
    v_vars: list[float] = []
    h_gains: list[float] = []
    v_gains: list[float] = []
    struct_len = max(9, min(13, int(round(11.0 * (max(sw, sh) / 1024.0)))))
    h_struct = np.ones((1, struct_len), dtype=bool)
    v_struct = np.ones((struct_len, 1), dtype=bool)

    for q in quads:
        if q.size == 0 or min(q.shape) < struct_len + 2:
            continue
        b = q > 0.25
        if float(b.mean()) < 0.005:
            continue
        h_vars.append(float(np.var(b.mean(axis=1))))
        v_vars.append(float(np.var(b.mean(axis=0))))
        base = max(1, int(b.sum()))
        hc = ndimage.binary_closing(b, structure=h_struct)
        vc = ndimage.binary_closing(b, structure=v_struct)
        # Count strictly newly bridged inter-character gap pixels (immune to border erosion)
        h_gains.append(float(int((hc & ~b).sum())) / float(base))
        v_gains.append(float(int((vc & ~b).sum())) / float(base))

    if not h_vars:
        return image, {
            "rotated_ccw_90": False,
            "close_ratio": 1.0,
            "var_ratio": 1.0,
            "quadrants_used": 0,
        }

    var_ratio = float((sum(h_vars) + 1e-9) / (sum(v_vars) + 1e-9))
    close_ratio = float((sum(h_gains) + 1e-6) / (sum(v_gains) + 1e-6))
    should_rotate = (close_ratio < close_ratio_threshold) and (var_ratio < var_ratio_threshold)
    out_im = image.transpose(Image.Transpose.ROTATE_90) if should_rotate else image
    return out_im, {
        "rotated_ccw_90": bool(should_rotate),
        "close_ratio": round(close_ratio, 4),
        "var_ratio": round(var_ratio, 4),
        "quadrants_used": len(h_vars),
    }


def compute_plate_signature(
    image: Image.Image,
    *,
    grid_size: int = 192,
) -> dict[str, Any]:
    """Compute illumination-invariant 64-bit dHash and Hann-windowed ink grid for Ch. 6 overlap checks."""
    g = int(max(32, grid_size))
    gray = image.convert("L")
    small = np.asarray(gray.resize((g, g), Image.Resampling.BILINEAR), dtype=np.float32)
    bg = ndimage.gaussian_filter(small, sigma=max(2.0, g / 32.0))
    ink = np.clip((0.92 - small / np.maximum(bg, 15.0)) / 0.45, 0.0, 1.0)

    # 64-bit cleaned-ink dHash
    dh_arr = np.asarray(
        Image.fromarray((ink * 255.0).clip(0, 255).astype(np.uint8)).resize((9, 8), Image.Resampling.BOX),
        dtype=np.float32,
    )
    bits = (dh_arr[:, 1:] > dh_arr[:, :-1]).ravel()
    dhash_int = 0
    for b in bits:
        dhash_int = (dhash_int << 1) | int(b)

    # Interior Hann-windowed unit-norm grid (strips 12.5% outer frame/table border)
    margin = max(2, g // 8)
    inner = ink[margin : g - margin, margin : g - margin]
    wy = np.hanning(inner.shape[0])[:, None]
    wx = np.hanning(inner.shape[1])[None, :]
    win = (inner - float(inner.mean())) * (wy * wx)
    norm = float(np.linalg.norm(win))
    norm_grid = (win / max(1e-6, norm)).astype(np.float32)
    return {
        "dhash_int": int(dhash_int),
        "dhash_hex": f"{dhash_int:016x}",
        "grid": norm_grid,
    }


def detect_adjacent_overlaps(
    signatures: Sequence[dict[str, Any]],
    *,
    dhash_max_hamming: int = 10,
    poc_z_min: float = 10.5,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Ch. 6 O(1) sliding-window (Z_i, Z_{i+1}) overlap detector across ordered plates."""
    pairs: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    if len(signatures) < 2:
        return pairs, warnings

    for i in range(len(signatures) - 1):
        s1 = signatures[i]
        s2 = signatures[i + 1]
        ham = int((int(s1["dhash_int"]) ^ int(s2["dhash_int"])).bit_count())
        g1 = np.asarray(s1["grid"], dtype=np.float32)
        g2 = np.asarray(s2["grid"], dtype=np.float32)
        if g1.shape == g2.shape and g1.size > 0:
            fa = np.fft.rfft2(g1)
            fb = np.fft.rfft2(g2)
            cps = fa * np.conj(fb)
            poc = np.fft.irfft2(cps / np.maximum(np.abs(cps), 1e-6), s=g1.shape)
            peak = float(np.max(poc))
            poc_z = float((peak - float(poc.mean())) / max(1e-6, float(poc.std())))
            idx = int(np.argmax(poc))
            py, px = divmod(idx, g1.shape[1])
            h, w = g1.shape
            dy = py if py <= h // 2 else py - h
            dx = px if px <= w // 2 else px - w
        else:
            peak, poc_z, dy, dx = 0.0, 0.0, 0, 0

        overlap = (ham <= int(dhash_max_hamming)) or (poc_z >= float(poc_z_min))
        rec = {
            "left_index": int(s1.get("index", i + 1)),
            "right_index": int(s2.get("index", i + 2)),
            "left_file": str(s1.get("file", "")),
            "right_file": str(s2.get("file", "")),
            "dhash_hamming": ham,
            "poc_peak": round(peak, 4),
            "poc_z": round(poc_z, 3),
            "shift_yx": [int(dy), int(dx)],
            "overlap_detected": bool(overlap),
        }
        pairs.append(rec)
        if overlap:
            warnings.append(rec)
    return pairs, warnings


def clean_illumination(
    image: Image.Image,
    *,
    sigma: float = 45.0,
    paper_cutoff: float = 0.925,
    ink_floor: float = 0.36,
    gamma: float = 1.18,
    fast_bg: bool = True,
) -> tuple[np.ndarray, Image.Image, Image.Image]:
    """Divide grayscale image by smooth Gaussian background to erase lamp shadows & isolate ink.

    Returns (ink_strength_0_to_1, archival_parchment_img, pure_bw_img).
    """
    gray_im = image.convert("L")
    gray = np.asarray(gray_im, dtype=np.float32)
    h, w = gray.shape
    if fast_bg and max(h, w) >= 1200 and sigma >= 16.0:
        scale = 4
        sw = max(32, w // scale)
        sh = max(32, h // scale)
        small = np.asarray(gray_im.resize((sw, sh), Image.Resampling.BILINEAR), dtype=np.float32)
        bg_small = ndimage.gaussian_filter(small, sigma=sigma / float(scale))
        bg = np.asarray(
            Image.fromarray(bg_small, mode="F").resize((w, h), Image.Resampling.BICUBIC),
            dtype=np.float32,
        )
    else:
        bg = ndimage.gaussian_filter(gray, sigma=sigma)
    norm = np.clip(gray / np.maximum(bg, 15.0), 0.0, 1.15)
    ink = np.clip((paper_cutoff - norm) / max(1e-3, paper_cutoff - ink_floor), 0.0, 1.0)
    ink = np.power(ink, gamma)

    paper_rgb = np.array([246.0, 241.0, 228.0], dtype=np.float32)
    ink_rgb = np.array([26.0, 24.0, 21.0], dtype=np.float32)
    archival = (paper_rgb * (1.0 - ink[..., None]) + ink_rgb * ink[..., None]).clip(0, 255).astype(np.uint8)
    bw = ((1.0 - ink) * 255.0).clip(0, 255).astype(np.uint8)
    return ink, Image.fromarray(archival), Image.fromarray(bw)


def _validate_ink_map_2d(ink_map: Any) -> np.ndarray:
    """Validate a non-empty, finite, non-boolean 2D numeric ink map."""
    if _contains_bool(ink_map):
        raise ValueError("ink_map must be a 2D finite numeric array, not bool")
    raw = np.asarray(ink_map)
    if raw.dtype == np.bool_ or (raw.dtype == object and any(_contains_bool(x) for x in raw.flat)):
        raise ValueError("ink_map must be a 2D finite numeric array, not bool")
    try:
        arr = np.asarray(raw, dtype=np.float32)
    except (TypeError, ValueError) as exc:
        raise ValueError("ink_map must be a 2D finite numeric array") from exc
    if arr.ndim != 2 or arr.size == 0:
        raise ValueError("ink_map must be a non-empty 2D array")
    if not np.all(np.isfinite(arr)):
        raise ValueError("ink_map must contain only finite values")
    return arr


def trace_ink_to_svg(
    ink_map: np.ndarray,
    svg_path: str | Path,
    *,
    title: str = "FIELDGLASS SPECIMEN",
    subtitle: str = "Contour-traced botanical ink vector",
    vec_width: int = 680,
    levels: tuple[float, float, float] = (0.075, 0.21, 1.2),
) -> Path:
    """Trace a cleaned [0..1] ink field into a framed two-tone archival vector SVG."""
    arr = _validate_ink_map_2d(ink_map)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dst = Path(svg_path).expanduser().resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    # Remove tiny isolated dust specks (< 4 px) in O(N) via vectorized bincount
    mask = arr > 0.16
    labeled, n_comp = ndimage.label(mask)
    if n_comp > 0:
        counts = np.bincount(labeled.ravel())
        keep = counts >= 4
        keep[0] = False
        cleaned = np.where(keep[labeled], arr, 0.0)
    else:
        cleaned = arr

    ah, aw = cleaned.shape
    vec_h = max(16, int(round(ah * (vec_width / max(1, aw)))))
    small = np.asarray(
        Image.fromarray((cleaned * 255.0).clip(0, 255).astype(np.uint8)).resize(
            (vec_width, vec_h), Image.Resampling.BOX
        ),
        dtype=np.float32,
    ) / 255.0
    smooth = ndimage.gaussian_filter(small, sigma=0.55)

    fig = plt.figure(figsize=(8.0, 11.2), dpi=100, facecolor="#f6f1e4")
    ax = fig.add_axes([0.05, 0.10, 0.90, 0.85], facecolor="#f6f1e4")
    # Default origin="lower" + inverted ylim renders right-side-up in SVG coordinates!
    ax.contourf(smooth, levels=list(levels), colors=["#786f5f", "#1b1916"])
    ax.set_xlim(0, vec_width - 1)
    ax.set_ylim(vec_h - 1, 0)
    ax.set_aspect("equal")
    ax.axis("off")

    fig.patches.append(
        plt.Rectangle((0.028, 0.022), 0.944, 0.956, fill=False, edgecolor="#8c7f68", linewidth=1.2, transform=fig.transFigure)
    )
    fig.patches.append(
        plt.Rectangle((0.036, 0.029), 0.928, 0.942, fill=False, edgecolor="#c4b89f", linewidth=0.6, transform=fig.transFigure)
    )
    fig.text(0.5, 0.064, title, ha="center", va="center", fontsize=11.5, fontweight="bold", family="serif", color="#1b1916")
    fig.text(0.5, 0.042, subtitle, ha="center", va="center", fontsize=8.2, style="italic", family="serif", color="#524a3d")
    fig.savefig(dst, format="svg", facecolor=fig.get_facecolor())
    plt.close(fig)
    return dst


def ink_to_braille_lines(ink_map: np.ndarray, *, cols: int = 72) -> list[str]:
    """Convert a [0..1] ink strength array into crisp 2x4 Unicode Braille lines (U+2800..U+28FF)."""
    arr = _validate_ink_map_2d(ink_map)
    cols = max(16, min(120, int(cols)))
    ah, aw = arr.shape
    w_px = cols * 2
    h_px = max(8, (int(round(w_px * (ah / max(1, aw)))) // 4) * 4)

    if max(ah, aw) > 1024:
        pre_w = min(aw, w_px * 4)
        pre_h = min(ah, h_px * 4)
        mid = np.asarray(
            Image.fromarray((arr * 255.0).clip(0, 255).astype(np.uint8)).resize(
                (pre_w, pre_h), Image.Resampling.BOX
            ),
            dtype=np.float32,
        ) / 255.0
        boosted = ndimage.grey_dilation(mid, size=(3, 3))
    else:
        boosted = ndimage.grey_dilation(arr, size=(3, 3))
    small = np.asarray(
        Image.fromarray((boosted * 255.0).clip(0, 255).astype(np.uint8)).resize(
            (w_px, h_px), Image.Resampling.BOX
        ),
        dtype=np.float32,
    ) / 255.0

    rows: list[str] = []
    for cy in range(0, h_px, 4):
        chars: list[str] = []
        for cx in range(0, w_px, 2):
            mask = 0
            for dy in range(4):
                for dx in range(2):
                    v = float(small[cy + dy, cx + dx])
                    on = (v > 0.24) or (v > 0.09 and v > 0.09 + 0.18 * BAYER_4X4[(cy + dy) & 3, (cx + dx) & 3])
                    if on:
                        mask |= DOT_BITS[dy][dx]
            chars.append(chr(0x2800 + mask))
        rows.append("".join(chars))
    return rows


def image_to_braille(image_path: str | Path, *, cols: int = 72, invert: bool = False) -> list[str]:
    """Convert any PNG/JPG image directly into 2x4 Unicode Braille lines (EXIF-oriented)."""
    im = load_oriented_rgb(image_path)
    ink, _, _ = clean_illumination(im)
    if invert:
        ink = 1.0 - ink
    return ink_to_braille_lines(ink, cols=cols)


def _process_single_batch_item(payload: dict[str, Any]) -> dict[str, Any]:
    """Worker entrypoint for Vishkin CSR parallel batch plate extraction."""
    t0 = time.perf_counter()
    idx = int(payload["index"])
    src = Path(payload["src"])
    out_dir = Path(payload["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    title = str(payload["title"])
    subtitle = str(payload["subtitle"])
    cols = int(payload["cols"])
    emit_svg = bool(payload["emit_svg"])
    emit_braille = bool(payload["emit_braille"])
    auto_orient = bool(payload.get("auto_orient", True))

    work = load_oriented_rgb(src)
    orient_info: dict[str, Any] = {
        "rotated_ccw_90": False,
        "close_ratio": 1.0,
        "var_ratio": 1.0,
        "quadrants_used": 0,
    }
    if auto_orient:
        work, orient_info = auto_orient_text(work)

    sharp = round(laplacian_sharpness(work), 2)
    gray_u8 = np.asarray(work.convert("L"), dtype=np.uint8)
    hist256 = np.bincount(gray_u8.ravel(), minlength=256).astype(np.float64)
    hist256 /= max(1.0, float(hist256.sum()))
    dist8_map = luminance_to_8state(hist256)
    dist8 = np.asarray(list(dist8_map.values()), dtype=np.float64) if isinstance(dist8_map, dict) else np.asarray(dist8_map, dtype=np.float64)
    a008 = int(kloster_a_tau(dist8, 0.08))
    h1 = round(float(shannon_h1(dist8)), 4)
    h2 = round(float(renyi_h2(dist8)), 4)
    m4 = round(float(quartic_purity_m4(dist8)), 4)

    sig = compute_plate_signature(work, grid_size=192)
    ink, archival, bw = clean_illumination(work, fast_bg=True)
    stem = src.stem
    arch_path = out_dir / f"{stem}_archival.png"
    bw_path = out_dir / f"{stem}_ink_bw.png"
    archival.save(arch_path)
    bw.save(bw_path)

    svg_path: str | None = None
    if emit_svg:
        svg_path = str(trace_ink_to_svg(ink, out_dir / f"{stem}.svg", title=title, subtitle=subtitle))

    braille_info: dict[str, str] | None = None
    if emit_braille:
        lines = ink_to_braille_lines(ink, cols=cols)
        braille_info = save_braille_bundle(lines, out_dir, stem, title=title, subtitle=subtitle)

    return {
        "index": idx,
        "file": src.name,
        "size": list(work.size),
        "pixels": int(work.size[0] * work.size[1]),
        "orientation": orient_info,
        "dhash_hex": sig["dhash_hex"],
        "_sig": {
            "index": idx,
            "file": src.name,
            "dhash_int": sig["dhash_int"],
            "grid": sig["grid"],
        },
        "sharpness": sharp,
        "a_tau_008": a008,
        "h1_bits": h1,
        "h2_bits": h2,
        "m4_root": m4,
        "archival": str(arch_path),
        "ink_bw": str(bw_path),
        "svg": svg_path,
        "braille": braille_info,
        "elapsed_sec": round(time.perf_counter() - t0, 3),
    }


def process_plate_batch(
    images: Sequence[str | Path],
    out_dir: str | Path,
    *,
    title_prefix: str = "FIELDGLASS BATCH",
    cols: int = 64,
    workers: int | None = None,
    emit_svg: bool = True,
    emit_braille: bool = True,
    auto_orient: bool = True,
    fepia_tau: float = 1.25,
) -> dict[str, Any]:
    """Process a batch of photos using Vishkin CSR pixel-work estimation & heaviest-first priority.

    Pre-reads header dimensions (zero pixel decode) to form a CSR work estimate vector,
    sorts heaviest pages first (Sec. 5.9.4 skewed-degree hazard mitigation), optionally
    auto-orients 90-degree sideways text spreads, runs Ch. 6 sliding-window (Z_i, Z_{i+1})
    overlap detection, and records Ch. 5/40/41 LSRTM, STNT slack, and FePIA makespan
    robustness radius in batch_manifest.json.
    """
    t0 = time.perf_counter()
    root = Path(out_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    paths = [Path(p).expanduser().resolve() for p in images]
    if not paths:
        raise ValueError("process_plate_batch requires at least one image path")

    # CSR-style work estimation (header pixel counts before spawning workers)
    jobs: list[tuple[int, dict[str, Any]]] = []
    csr_work_prefix = [0]
    output_slot_prefix = [0]
    for idx, src in enumerate(paths, 1):
        with Image.open(src) as im:
            w, h = im.size
        pix = int(w * h)
        csr_work_prefix.append(csr_work_prefix[-1] + pix)
        output_slot_prefix.append(output_slot_prefix[-1] + 1)
        sub_out = root / f"page_{idx:02d}_{src.stem}"
        jobs.append(
            (
                pix,
                {
                    "index": idx,
                    "src": str(src),
                    "out_dir": str(sub_out),
                    "title": f"{title_prefix} {idx:02d}",
                    "subtitle": src.name,
                    "cols": int(cols),
                    "emit_svg": bool(emit_svg),
                    "emit_braille": bool(emit_braille),
                    "auto_orient": bool(auto_orient),
                },
            )
        )

    # Skewed-degree heaviest-first priority schedule (Vishkin Ch. 5 Sec. 5.9.4)
    prioritized_pairs = sorted(jobs, key=lambda pair: (-pair[0], pair[1]["index"]))
    prioritized = [job for _, job in prioritized_pairs]
    n_workers = max(1, int(workers)) if workers is not None else min(len(prioritized), max(1, os.cpu_count() or 4))
    n_workers = min(n_workers, len(prioritized))

    # Ch. 41 Eq. 41.4 FePIA Euclidean makespan robustness radius on estimated pixel workloads
    est_loads = [0.0] * n_workers
    est_counts = [0] * n_workers
    for pix, _ in prioritized_pairs:
        wid = min(range(n_workers), key=lambda k: est_loads[k])
        est_loads[wid] += float(pix)
        est_counts[wid] += 1
    m_orig = max(est_loads) if est_loads else 1.0
    tau_bound = max(1.01, float(fepia_tau)) * m_orig
    machine_radii = [
        (tau_bound - est_loads[k]) / math.sqrt(float(max(1, est_counts[k])))
        for k in range(n_workers)
    ]
    fepia_radius = min(machine_radii) if machine_radii else 0.0

    results: list[dict[str, Any]] = []
    if n_workers <= 1:
        for job in prioritized:
            results.append(_process_single_batch_item(job))
    else:
        with ProcessPoolExecutor(max_workers=n_workers) as pool:
            futs = [pool.submit(_process_single_batch_item, job) for job in prioritized]
            for fut in as_completed(futs):
                results.append(fut.result())

    # Deterministic scatter back into original input order
    results.sort(key=lambda r: int(r["index"]))
    sigs = [r.pop("_sig") for r in results]
    adjacent_pairs, overlap_warnings = detect_adjacent_overlaps(sigs)

    # Ch. 40 Algorithm 1 STNT slack summary across measured worker item times
    elapsed_list = [float(r["elapsed_sec"]) for r in results]
    total_cpu_sec = sum(elapsed_list)
    wall_sec = round(time.perf_counter() - t0, 3)
    stnt_loads = [0.0] * n_workers
    for dur in sorted(elapsed_list, reverse=True):
        wid = min(range(n_workers), key=lambda k: stnt_loads[k])
        stnt_loads[wid] += dur
    stnt_max = max(stnt_loads) if stnt_loads else 0.0
    stnt_min = min(stnt_loads) if stnt_loads else 0.0
    auto_rotated_count = sum(1 for r in results if r.get("orientation", {}).get("rotated_ccw_90"))

    manifest = {
        "count": len(results),
        "workers": n_workers,
        "schedule_policy": "vishkin_csr_heaviest_first",
        "auto_orient_enabled": bool(auto_orient),
        "auto_rotated_count": int(auto_rotated_count),
        "csr_pixel_prefix": csr_work_prefix,
        "output_slot_prefix": output_slot_prefix,
        "lsrtm_stages": 3 if emit_svg or emit_braille else 2,
        "qd_contention_events": 0,
        "fepia_robustness_radius": {
            "tau": round(tau_bound / max(1.0, m_orig), 4),
            "m_orig_pixels": round(m_orig, 2),
            "min_radius_pixels": round(fepia_radius, 2),
            "normalized_radius": round(fepia_radius / max(1.0, m_orig), 6),
        },
        "stnt_slack_summary": {
            "total_worker_cpu_sec": round(total_cpu_sec, 3),
            "effective_parallel_speedup": round(total_cpu_sec / max(1e-3, wall_sec), 3),
            "stnt_max_lane_sec": round(stnt_max, 3),
            "stnt_min_lane_sec": round(stnt_min, 3),
            "stnt_reclaimable_slack_sec": round(max(0.0, stnt_max - stnt_min), 3),
        },
        "overlap_warning_count": len(overlap_warnings),
        "overlap_warnings": overlap_warnings,
        "adjacent_pairs": adjacent_pairs,
        "wall_sec": wall_sec,
        "items": results,
    }
    manifest_path = root / "batch_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest


def render_braille_preview_png(
    braille_lines: Sequence[str],
    out_png: str | Path,
    *,
    title: str = "FIELDGLASS - 2x4 UNICODE BRAILLE SPECIMEN",
    subtitle: str = "",
) -> Path:
    """Render Unicode Braille lines as crisp glowing dots on dark obsidian (zero font glyph gaps)."""
    dst = Path(out_png).expanduser().resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    cols = max((len(r) for r in braille_lines), default=40)

    def _font(size: int, bold: bool = False):
        p = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        return ImageFont.truetype(p, size) if Path(p).is_file() else ImageFont.load_default()

    title_font = _font(16, bold=True)
    sub_font = _font(13, bold=False)

    dot_step = 4
    cell_w = dot_step * 2 + 2
    cell_h = dot_step * 4 + 3
    pad_x, pad_y = 36, 32
    header_h = 58
    img_w = max(800, cols * cell_w + pad_x * 2)
    img_h = len(braille_lines) * cell_h + header_h + pad_y * 2

    img = Image.new("RGB", (img_w, img_h), (11, 15, 23))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 12, img_w - 12, img_h - 12], radius=12, fill=(14, 19, 29), outline=(72, 98, 132), width=2)
    d.text((pad_x, pad_y - 2), title, fill=(242, 196, 92), font=title_font)
    sub_text = subtitle or f"{cols}x{len(braille_lines)} Unicode Braille cells ({cols*2}x{len(braille_lines)*4} sub-pixels)"
    d.text((pad_x, pad_y + 22), sub_text, fill=(94, 218, 238), font=sub_font)

    ox0 = (img_w - cols * cell_w) // 2
    oy0 = pad_y + header_h
    for r_idx, row_s in enumerate(braille_lines):
        cy = oy0 + r_idx * cell_h
        for c_idx, ch in enumerate(row_s):
            mask = ord(ch) - 0x2800
            if mask <= 0:
                continue
            cx = ox0 + c_idx * cell_w
            for dy in range(4):
                for dx in range(2):
                    if mask & DOT_BITS[dy][dx]:
                        px = cx + dx * dot_step + 1
                        py = cy + dy * dot_step + 1
                        d.ellipse([px, py, px + 2, py + 2], fill=(242, 236, 214))

    img.save(dst)
    return dst


def save_braille_bundle(
    braille_lines: Sequence[str],
    out_dir: str | Path,
    stem: str,
    *,
    title: str,
    subtitle: str = "",
) -> dict[str, str]:
    """Write .txt, .json, and dot-rendered preview PNG for a Braille specimen."""
    root = Path(out_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    cols = max((len(r) for r in braille_lines), default=0)

    txt_path = root / f"{stem}_braille.txt"
    txt_path.write_text(
        "\n".join([title, subtitle or f"2x4 Unicode Braille ({cols}x{len(braille_lines)} cells)", "", *braille_lines]) + "\n",
        encoding="utf-8",
    )
    json_path = root / f"{stem}_braille.json"
    json_path.write_text(
        json.dumps(
            {
                "id": stem,
                "title": title,
                "subtitle": subtitle,
                "cols": cols,
                "rows": len(braille_lines),
                "subpixels": [cols * 2, len(braille_lines) * 4],
                "lines": list(braille_lines),
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    png_path = render_braille_preview_png(braille_lines, root / f"{stem}_braille_preview.png", title=title, subtitle=subtitle)
    return {"txt": str(txt_path), "json": str(json_path), "preview_png": str(png_path)}
