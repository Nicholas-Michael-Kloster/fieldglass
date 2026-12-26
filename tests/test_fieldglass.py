"""Unit & integration tests for Fieldglass."""

from __future__ import annotations

from http.server import ThreadingHTTPServer
from pathlib import Path
import threading
import urllib.request

import numpy as np
from PIL import Image, ImageDraw

from fieldglass.metrics import (
    TONAL_STATES,
    a_tau,
    causal_chiasm,
    luminance_to_8state,
    normalize_dist,
    persistent_filtration_tomography,
    quartic_purity_m4,
    renyi_h2,
    shannon_h1,
)
from fieldglass.overlay import write_chiasm_svg
from fieldglass.plate import (
    auto_orient_text,
    clean_illumination,
    compute_plate_signature,
    detect_adjacent_overlaps,
    ink_to_braille_lines,
    laplacian_sharpness,
    load_oriented_rgb,
    perspective_deskew,
    process_plate_batch,
    render_braille_preview_png,
    trace_ink_to_svg,
)
from fieldglass.showcase import make_range_handler


def test_kloster_metrics_strict_inequality():
    # Exact boundary p_i == tau must be EXCLUDED (strict > tau)
    p = np.array([0.5, 0.25, 0.15, 0.10])
    assert a_tau(p, 0.10) == 3
    assert a_tau(p, 0.15) == 2
    assert a_tau(p, 0.50) == 0
    assert abs(shannon_h1(np.array([0.5, 0.5])) - 1.0) < 1e-9
    assert abs(renyi_h2(np.array([0.5, 0.5])) - 1.0) < 1e-9
    assert quartic_purity_m4(np.array([1.0, 0.0])) == 1.0


def test_causal_chiasm_and_filtration_tomography():
    past = normalize_dist({s: 1.0 + i for i, s in enumerate(TONAL_STATES)})
    future = normalize_dist({s: 2.0 + (7 - i) for i, s in enumerate(TONAL_STATES)})
    assert abs(sum(past.values()) - 1.0) < 1e-12
    ch = causal_chiasm(past, future, tau=0.10, horizon=5)
    assert ch["executed"] is False
    assert ch["sentience_claimed"] is False
    assert ch["presence_glyph"] in ("^_^", "??", "~")
    assert ch["effective_information_bits"] is not None

    eps = [past, future, past]
    tomo = persistent_filtration_tomography(eps, invariant_tau=0.12)
    assert tomo["episode_count"] == 3
    assert len(tomo["filtration_surface"]) == 3
    assert len(tomo["structural_invariants"]) >= 1


def test_luminance_to_8state_sums_to_one():
    p256 = np.ones(256, dtype=np.float64) / 256.0
    d = luminance_to_8state(p256)
    assert set(d.keys()) == set(TONAL_STATES)
    assert abs(sum(d.values()) - 1.0) < 1e-12


def test_plate_pipeline_end_to_end(tmp_path: Path):
    # Synthesize a botanical-like test drawing with uneven illumination gradient
    img = Image.new("RGB", (320, 420), (220, 210, 190))
    arr = np.asarray(img, dtype=np.float32)
    grad = np.linspace(0.75, 1.05, 320)[None, :, None]
    img = Image.fromarray((arr * grad).clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.line([(160, 40), (160, 360)], fill=(25, 22, 20), width=5)
    d.ellipse([90, 140, 230, 240], outline=(25, 22, 20), width=4)

    assert laplacian_sharpness(img) > 0.0
    warped = perspective_deskew(img, [(0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95)], out_size=(240, 320))
    assert warped.size == (240, 320)

    ink, archival, bw = clean_illumination(warped, sigma=18.0)
    assert ink.shape == (320, 240)
    assert archival.size == (240, 320) and bw.size == (240, 320)
    assert float(ink.max()) > 0.5

    svg_p = trace_ink_to_svg(ink, tmp_path / "specimen.svg", title="TEST SPECIMEN", vec_width=180)
    assert svg_p.is_file() and "<svg" in svg_p.read_text(encoding="utf-8")

    lines = ink_to_braille_lines(ink, cols=32)
    assert len(lines) > 8
    assert all(len(r) == 32 for r in lines)
    assert any(ord(ch) > 0x2800 for r in lines for ch in r)

    prev_p = render_braille_preview_png(lines, tmp_path / "braille.png")
    assert prev_p.is_file() and prev_p.stat().st_size > 1000


def test_chiasm_svg_and_range_server(tmp_path: Path):
    past = normalize_dist({s: 1.0 for s in TONAL_STATES})
    ch = causal_chiasm(past, past, tau=0.10)
    tomo = persistent_filtration_tomography([past, past], invariant_tau=0.08)
    svg = write_chiasm_svg(
        tmp_path / "ch.svg",
        title="TEST CHIASM",
        subtitle="unit test",
        chiasm=ch,
        tomography=tomo,
        per_sec_a004=[80, 90],
        per_sec_a010=[15, 20],
        nexus_sec=1,
    )
    assert svg.is_file() and "<svg" in svg.read_text(encoding="utf-8")

    # Test HTTP 206 Partial Content Range response
    sample = tmp_path / "clip.bin"
    sample.write_bytes(bytes(range(256)) * 4)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_range_handler(tmp_path))
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/clip.bin", headers={"Range": "bytes=10-29"})
        with urllib.request.urlopen(req, timeout=3) as resp:
            assert resp.status == 206
            body = resp.read()
            assert len(body) == 20
            assert body == bytes(range(10, 30))
    finally:
        srv.shutdown()
        srv.server_close()


def test_fast_bg_illumination_parity_and_exif_transpose(tmp_path: Path):
    # Synthetic 1280x960 page with shadow gradient + crisp dark bars
    h, w = 960, 1280
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    grad = 185.0 + 45.0 * (xx / w) - 20.0 * (yy / h)
    grad[200:260, 150:1100] = 35.0
    grad[450:520, 300:950] = 40.0
    rgb = np.stack([grad, grad, grad], axis=-1).clip(0, 255).astype(np.uint8)
    img = Image.fromarray(rgb)

    ink_fast, _, _ = clean_illumination(img, sigma=45.0, fast_bg=True)
    ink_full, _, _ = clean_illumination(img, sigma=45.0, fast_bg=False)
    mae = float(np.mean(np.abs(ink_fast - ink_full)))
    assert mae < 0.015, f"fast_bg MAE too high: {mae}"

    # Verify EXIF orientation tag 6 (rotate 90 deg CW -> portrait becomes landscape)
    rot_path = tmp_path / "exif_rot.jpg"
    rect = Image.new("RGB", (200, 100), (240, 235, 220))
    exif = rect.getexif()
    exif[274] = 6  # Orientation = 90 deg CW
    rect.save(rot_path, exif=exif)
    oriented = load_oriented_rgb(rot_path)
    assert oriented.size == (100, 200)


def test_vishkin_csr_parallel_batch_processing(tmp_path: Path):
    # Create 3 images of different sizes (skewed work) to verify CSR prefix + deterministic order
    imgs = []
    for idx, (w, h) in enumerate([(240, 180), (480, 360), (320, 240)], 1):
        im = Image.new("RGB", (w, h), (242, 236, 222))
        d = ImageDraw.Draw(im)
        d.rectangle([20, 20, w - 20, 48], fill=(20, 18, 16))
        d.line([(20, 80), (w - 20, h - 30)], fill=(25, 25, 25), width=4)
        p = tmp_path / f"cap_{idx:02d}.png"
        im.save(p)
        imgs.append(p)

    out_dir = tmp_path / "batch_out"
    manifest = process_plate_batch(imgs, out_dir, title_prefix="TEST CSR", cols=32, workers=2)
    assert manifest["count"] == 3
    assert manifest["schedule_policy"] == "vishkin_csr_heaviest_first"
    assert manifest["csr_pixel_prefix"] == [0, 240 * 180, 240 * 180 + 480 * 360, 240 * 180 + 480 * 360 + 320 * 240]
    assert [item["index"] for item in manifest["items"]] == [1, 2, 3]
    assert (out_dir / "batch_manifest.json").is_file()
    for item in manifest["items"]:
        assert Path(item["archival"]).is_file()
        assert Path(item["svg"]).is_file()
        assert item["a_tau_008"] >= 1
    assert manifest["output_slot_prefix"] == [0, 1, 2, 3]
    assert manifest["fepia_robustness_radius"]["min_radius_pixels"] > 0.0
    assert manifest["stnt_slack_summary"]["total_worker_cpu_sec"] >= 0.0


def test_auto_orient_text_and_sliding_window_overlap(tmp_path: Path):
    # Synthesize a crisp printed text-line page (horizontal lines of word-like blocks)
    page = Image.new("RGB", (640, 480), (244, 238, 224))
    d = ImageDraw.Draw(page)
    for y in range(44, 440, 22):
        for x in range(44, 590, 22):
            if (x + y) % 5 != 0:
                d.rectangle([x, y, x + 16, y + 6], fill=(24, 22, 20))

    upright_out, upright_meta = auto_orient_text(page)
    assert upright_meta["rotated_ccw_90"] is False
    assert upright_out.size == (640, 480)
    assert upright_meta["close_ratio"] > 1.0

    # Rotate 90 degrees CW (simulating Pixel flat-book capture with upright gravity EXIF)
    sideways = page.transpose(Image.Transpose.ROTATE_270)
    assert sideways.size == (480, 640)
    fixed_out, fixed_meta = auto_orient_text(sideways)
    assert fixed_meta["rotated_ccw_90"] is True
    assert fixed_out.size == (640, 480)
    assert fixed_meta["close_ratio"] < 0.62

    # Sliding-window overlap check: identical + shifted copy should warn; distinct page should not
    shifted = Image.new("RGB", (640, 480), (244, 238, 224))
    shifted.paste(page, (24, 0))
    distinct = Image.new("RGB", (640, 480), (244, 238, 224))
    dd = ImageDraw.Draw(distinct)
    for y in range(60, 420, 45):
        dd.ellipse([120, y - 10, 520, y + 14], outline=(24, 22, 20), width=4)

    sigs = [
        {"index": 1, "file": "p1.png", **compute_plate_signature(page)},
        {"index": 2, "file": "p2_dup.png", **compute_plate_signature(page)},
        {"index": 3, "file": "p3_shift.png", **compute_plate_signature(shifted)},
        {"index": 4, "file": "p4_distinct.png", **compute_plate_signature(distinct)},
    ]
    pairs, warns = detect_adjacent_overlaps(sigs)
    assert len(pairs) == 3
    assert pairs[0]["overlap_detected"] is True and pairs[0]["dhash_hamming"] == 0
    assert pairs[1]["overlap_detected"] is True and pairs[1]["poc_z"] >= 10.5
    assert pairs[2]["overlap_detected"] is False
    assert len(warns) == 2

