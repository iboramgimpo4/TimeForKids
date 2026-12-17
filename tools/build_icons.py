#!/usr/bin/env python3
"""Time for Kids 앱 아이콘 만들기 (2026-12-17 클래식 레드 TFK 아이콘).

원본 `downloads/tfk_icon_tfk1.png`는 빨간 둥근 사각형이 캔버스를 가득 채우고
바깥 네 모서리만 흰색이다. 그대로 줄이면 안드로이드 maskable·iOS 둥근 마스크에서
흰 모서리가 드러나므로, 모서리 바깥을 원본에서 샘플한 빨간색으로 채워
가장자리까지 빨간 정사각형 아이콘으로 만든다.

만드는 파일
  icons/icon-1024.png · icons/icon-512.png · icons/icon-192.png
  apple-touch-icon.png(180) · favicon.png(64) · favicon-32.png(32)

사용: python3 tools/build_icons.py [원본경로]
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else "/workspace/downloads/tfk_icon_tfk1.png"
SS = 4  # (예비)


def rounded_mask(w, h, radius):
    """모서리 반경 radius인 둥근 사각형 커버리지(0~1) 마스크 — 가장자리 1px 부드럽게."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    dx = np.maximum(np.abs(xx - cx) - (w / 2.0 - radius), 0.0)
    dy = np.maximum(np.abs(yy - cy) - (h / 2.0 - radius), 0.0)
    d = np.sqrt(dx * dx + dy * dy) - radius          # 바깥이면 양수
    alpha = np.clip(0.5 - d, 0.0, 1.0)
    return Image.fromarray((alpha * 255).astype(np.uint8), "L")


def build_master():
    """바깥 흰 모서리를 원본에서 샘플한 빨강으로 채운다.

    모서리 흰색은 이미지 가장자리와 맞닿은 흰 영역(둥근 사각형 바깥)뿐이므로,
    가장자리에 닿은 흰 덩어리만 골라 빨강으로 바꾸고, 그 옆의 분홍빛 안티에일리어싱도 함께 덮는다.
    아이콘 안의 흰 글자(TFK)는 빨간 영역에 둘러싸여 있어 건드리지 않는다.
    """
    im = Image.open(SRC).convert("RGB")
    a = np.asarray(im).astype(int)
    red = (a[:, :, 0] > 140) & (a[:, :, 1] < 110) & (a[:, :, 2] < 110)
    bg = tuple(int(v) for v in np.median(a[red], axis=0))

    white = a.min(axis=2) >= 195
    lab, n = ndimage.label(white)
    border = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
    border.discard(0)
    outside = np.isin(lab, sorted(border)) if border else np.zeros_like(white)

    out = a.copy()
    out[outside] = bg
    # 바깥 흰 영역에 붙은 흰빛·분홍빛 안티에일리어싱과 부드러운 경계 그림자를 빨강으로 덮는다.
    # 분홍빛(빨강+흰색 섞임)은 G와 B가 거의 같고, 금색 리본·종이(따뜻한 크림색)는 G-B가 크다.
    band = ndimage.binary_dilation(outside, iterations=20) & ~outside
    near_white = out.min(axis=2) >= 205
    pink = (out[:, :, 1] - out[:, :, 2] < 20) & (out[:, :, 1] > 33)
    out[band & (near_white | pink)] = bg

    master = Image.fromarray(out.astype(np.uint8), "RGB")
    return master, bg, int(round(a.shape[0] * 0.174))


def save_all(master):
    out = []
    for path, size in (("icons/icon-1024.png", 1024), ("icons/icon-512.png", 512), ("icons/icon-192.png", 192),
                       ("apple-touch-icon.png", 180), ("favicon.png", 64), ("favicon-32.png", 32)):
        img = master.resize((size, size), Image.LANCZOS) if master.size != (size, size) else master.copy()
        img.save(os.path.join(ROOT, path), optimize=True)
        out.append((path, size))
    return out


def save_maskable(master, bg, zone=0.80):
    """안드로이드 maskable용: 로고를 가운데 80% 안전 영역에 넣고 바깥은 빨강으로 채운다.
    원형·둥근 사각 마스크로 잘려도 글자가 테두리에 닿지 않는다."""
    made = []
    for path, size in (("icons/icon-512-maskable.png", 512), ("icons/icon-192-maskable.png", 192)):
        inner = int(round(size * zone))
        canvas = Image.new("RGB", (size, size), bg)
        canvas.paste(master.resize((inner, inner), Image.LANCZOS), ((size - inner) // 2, (size - inner) // 2))
        canvas.save(os.path.join(ROOT, path), optimize=True)
        made.append((path, size))
    return made


def check(path, size):
    im = Image.open(os.path.join(ROOT, path)).convert("RGB")
    a = np.asarray(im).astype(int)
    corners = [tuple(a[0, 0]), tuple(a[0, -1]), tuple(a[-1, 0]), tuple(a[-1, -1])]
    # 가장자리 한 줄(테두리)에 흰색(밝고 무채색) 픽셀이 있는지
    ring = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    whitish = int(((ring.min(axis=1) > 225)).sum())
    return {"size": im.size, "corners": corners, "ring_white_px": whitish}


def main():
    master, bg, radius = build_master()
    print("원본:", SRC, "빨간색(샘플):", bg, "모서리 반경:", radius)
    made = save_all(master)
    made += save_maskable(master, bg)
    for path, size in made:
        print(path, check(path, size))
    master.resize((256, 256), Image.LANCZOS).save("/workspace/downloads/tfk_icon_preview_256.png")


if __name__ == "__main__":
    main()
