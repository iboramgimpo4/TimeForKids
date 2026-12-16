#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""스캔 PDF(16쪽 = 2챕터 × 8쪽)에서 웹용 타임지 쪽 이미지를 만든다.

- 각 쪽에 박혀 있는 원본 스캔 이미지(2456×3483)를 꺼내 가로 1400px JPEG(q80, progressive)로 압축한다.
- 결과: assets/pages/{chapter}/page-01.jpg ... page-08.jpg
  (챕터 id 예: 2026-12-1 = 2026년 12월 타임지 1챕터)

사용:
  python3 tools/build_pages.py \
      "attachments/2026-12-16/2026년 12월 타임지-....pdf:2026-12-1:2026-12-2" \
      "attachments/2026-12-16/TFK202611K34-....pdf:2026-11-1:2026-11-2"
(경로는 워크스페이스 기준. 각 PDF의 앞 8쪽 → 첫 챕터, 뒤 8쪽 → 두 번째 챕터)
"""
import io
import os
import sys

import pymupdf
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(os.path.dirname(ROOT))  # /workspace


def build(pdf_path, chapter_ids, width=1400, quality=80):
    doc = pymupdf.open(pdf_path)
    for ci, cid in enumerate(chapter_ids):
        out_dir = os.path.join(ROOT, "assets", "pages", cid)
        os.makedirs(out_dir, exist_ok=True)
        for n in range(8):
            page = doc[ci * 8 + n]
            imgs = page.get_images(full=True)
            if not imgs:
                raise RuntimeError(f"{pdf_path} {ci * 8 + n + 1}쪽에 그림이 없습니다")
            raw = doc.extract_image(imgs[0][0])["image"]
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            h = round(im.height * width / im.width)
            im = im.resize((width, h), Image.LANCZOS)
            out = os.path.join(out_dir, f"page-{n + 1:02d}.jpg")
            im.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
            print("wrote", os.path.relpath(out, ROOT), os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        pdf, *cids = spec.split(":")
        build(pdf if os.path.isabs(pdf) else os.path.join(WS, pdf), cids)
