#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""스캔 PDF(16쪽 = 2챕터 × 8쪽)에서 웹용 타임지 쪽 이미지를 만든다.

- 각 쪽에 박혀 있는 원본 스캔 이미지(2456×3483, A4 스캔)를 꺼내
  실제 잡지 본판(대략 3:4)만 남기도록 오른쪽·아래쪽의 스캔 여백(흰 여백·회색 띠·그림자)을 잘라낸다.
- 여백 경계(SCAN_CROPS)는 2456×3483 스캔 좌표에서 페이지 본판이 가장 바깥으로 나가는 지점을
  기준으로 잡아(보수적으로) 콘텐츠·바닥글·표지 테두리가 1px도 잘리지 않게 했다.
- 잘라낸 이미지를 가로 1400px progressive JPEG(q82)로 압축한다.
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

# (챕터 id, 쪽 번호 1..8) -> (자를 오른쪽 x, 자를 아래쪽 y)  [원본 스캔 2456×3483 기준, 좌상단 원점]
# 왼쪽·위쪽은 스캔에 페이지가 붙어 있어 그대로 두고, 스캔 여백·외곽 회색 띠·그림자가 있는 오른쪽/아래쪽만 자른다.
SCAN_CROPS = {
    ("2026-12-1", 1): (2360, 3154), ("2026-12-1", 2): (2340, 3158), ("2026-12-1", 3): (2368, 3152), ("2026-12-1", 4): (2354, 3145),
    ("2026-12-1", 5): (2376, 3154), ("2026-12-1", 6): (2334, 3182), ("2026-12-1", 7): (2384, 3170), ("2026-12-1", 8): (2398, 3156),
    ("2026-12-2", 1): (2378, 3154), ("2026-12-2", 2): (2372, 3153), ("2026-12-2", 3): (2396, 3158), ("2026-12-2", 4): (2416, 3155),
    ("2026-12-2", 5): (2396, 3164), ("2026-12-2", 6): (2356, 3175), ("2026-12-2", 7): (2382, 3162), ("2026-12-2", 8): (2372, 3158),
    ("2026-11-1", 1): (2372, 3152), ("2026-11-1", 2): (2404, 3162), ("2026-11-1", 3): (2407, 3160), ("2026-11-1", 4): (2408, 3150),
    ("2026-11-1", 5): (2388, 3170), ("2026-11-1", 6): (2398, 3156), ("2026-11-1", 7): (2358, 3161), ("2026-11-1", 8): (2408, 3150),
    ("2026-11-2", 1): (2378, 3162), ("2026-11-2", 2): (2350, 3156), ("2026-11-2", 3): (2422, 3160), ("2026-11-2", 4): (2390, 3155),
    ("2026-11-2", 5): (2396, 3164), ("2026-11-2", 6): (2368, 3156), ("2026-11-2", 7): (2377, 3164), ("2026-11-2", 8): (2379, 3164),
}


def build(pdf_path, chapter_ids, width=1400, quality=82):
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
            box = SCAN_CROPS.get((cid, n + 1))
            if box:
                im = im.crop((0, 0, min(box[0], im.width), min(box[1], im.height)))
            h = round(im.height * width / im.width)
            im = im.resize((width, h), Image.LANCZOS)
            out = os.path.join(out_dir, f"page-{n + 1:02d}.jpg")
            im.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
            print("wrote", os.path.relpath(out, ROOT), im.size, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        pdf, *cids = spec.split(":")
        build(pdf if os.path.isabs(pdf) else os.path.join(WS, pdf), cids)
