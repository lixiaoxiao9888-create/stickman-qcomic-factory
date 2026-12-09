#!/usr/bin/env python3
"""Optional zero-typo batch signature overlay post-processor (signature only, no watermarks)."""

import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
]


def load_font(size: int, font_path: str | None = None):
    candidates = ([font_path] if font_path else []) + FONT_CANDIDATES
    for fp in candidates:
        if fp and Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except OSError:
                continue
    return ImageFont.load_default()


def process_image(img_path: Path, out_path: Path, signature: str, page_num: int, font_path: str | None = None) -> None:
    base = Image.open(img_path).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    sig_text = f"《{signature}》{page_num}"
    sig_font = load_font(max(20, int(w * 0.026)), font_path)
    bbox = draw.textbbox((0, 0), sig_text, font=sig_font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = int(w * 0.012), int(h * 0.006)
    bx2, by2 = w - int(w * 0.025), h - int(h * 0.022)
    bx1, by1 = bx2 - tw - pad_x * 2, by2 - th - pad_y * 2
    draw.rounded_rectangle([bx1, by1, bx2, by2], radius=6, fill=(255, 255, 255, 225), outline=(40, 40, 40, 180), width=2)
    draw.text((bx1 + pad_x, by1 + pad_y - bbox[1]), sig_text, font=sig_font, fill=(25, 25, 25, 255))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.alpha_composite(base, overlay).convert("RGB").save(out_path, quality=95)


def main() -> None:
    parser = argparse.ArgumentParser(description="Batch overlay bottom-right 《署名》N (no watermarks).")
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--signature", required=True)
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--font", default=None)
    args = parser.parse_args()

    in_dir, out_dir = Path(args.input_dir), Path(args.output_dir)
    files = sorted([p for p in in_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}])
    for idx, f in enumerate(files):
        page_num = args.start_page + idx
        if not (1 <= page_num <= 100):
            raise ValueError(f"Page number {page_num} out of 1-100 range.")
        process_image(f, out_dir / f.name, args.signature, page_num, args.font)
        print(f"[OK] {f.name} -> page {page_num}")


if __name__ == "__main__":
    main()
