"""Generic media packer: encode rendered PNG sequence into H.264 MP4 and a 4x3 PNG storyboard."""
from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PHASE_LABELS = [
    (0.35, "Phase 1: Rim Ring"),
    (2.05, "Phase 2: Petal Bloom"),
    (2.75, "Phase 3: Fade Out"),
    (9.99, "Phase 4: Return"),
]


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg  # type: ignore

    return imageio_ffmpeg.get_ffmpeg_exe()


def phase_name(t: float) -> str:
    for limit, label in PHASE_LABELS:
        if t < limit:
            return label
    return PHASE_LABELS[-1][1]


def build_mp4(frames_dir: Path, out_mp4: Path, fps: int = 30) -> None:
    ffmpeg = find_ffmpeg()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "20",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    print(f"ENCODED_MP4: {out_mp4.name} bytes={out_mp4.stat().st_size}")


def build_storyboard(frames_dir: Path, out_png: Path, fps: int = 30) -> None:
    sample_frames = [1, 10, 19, 28, 37, 46, 55, 64, 73, 82, 91, 102]
    cols, rows = 4, 3
    cell_w, cell_h = 460, 259
    pad = 14
    header_h = 54
    sheet_w = pad + cols * (cell_w + pad)
    sheet_h = header_h + pad + rows * (cell_h + pad)
    sheet = Image.new("RGB", (sheet_w, sheet_h), (24, 32, 38))
    draw = ImageDraw.Draw(sheet)

    try:
        font_title = ImageFont.truetype("arial.ttf", 22)
        font_lbl = ImageFont.truetype("arial.ttf", 14)
    except OSError:
        font_title = ImageFont.load_default()
        font_lbl = ImageFont.load_default()

    draw.text((pad, 14), "Patriot Art Showcase — Decorative Lid Preview Storyboard (3.4 s, 30 fps)", fill=(230, 244, 246), font=font_title)

    for idx, f in enumerate(sample_frames):
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell_w + pad)
        y = header_h + pad + r * (cell_h + pad)
        img = Image.open(frames_dir / f"frame_{f:04d}.png").convert("RGB").resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(img, (x, y))
        t = (f - 1) / fps
        caption = f"f{f:03d}  t={t:.2f}s  {phase_name(t)}"
        draw.rectangle((x + 6, y + 6, x + 292, y + 30), fill=(18, 28, 34))
        draw.text((x + 12, y + 10), caption, fill=(214, 246, 238), font=font_lbl)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    print(f"BUILT_STORYBOARD: {out_png.name} bytes={out_png.stat().st_size}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames-dir", required=True)
    parser.add_argument("--mp4", required=True)
    parser.add_argument("--storyboard", required=True)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()
    fdir = Path(args.frames_dir)
    build_mp4(fdir, Path(args.mp4), args.fps)
    build_storyboard(fdir, Path(args.storyboard), args.fps)


if __name__ == "__main__":
    main()
