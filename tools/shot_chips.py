#!/usr/bin/env python3
"""구간 선택 칩 색상 확인용 스크린샷 (데스크톱·모바일 터치).

- 로컬 서버 + 가짜 Supabase로 학생(minji1) 화면을 띄운다.
- 모르는 단어 55개를 체크해 5구간으로 나눈 뒤 1구간 칩을 눌러(모바일은 실제 터치 이벤트)
  선택 색이 채워진 화면을 찍는다. 누르는 순간(:active)도 함께 찍는다.
- 완료 구간(1구간 ✓) 선택의 초록 채움은 tools/test_app.py의 구간 시험이
  12k2·54c 스크린샷과 계산된 색(rgb(31,138,76))으로 확인한다.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_app as T  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402


def prepare(page, n=55):
    page.wait_for_selector("#studentView:not([hidden])", timeout=8000)
    page.wait_for_selector("#readerImg")
    page.wait_for_timeout(500)
    page.click("#tabs button[data-tab='vocab']")
    page.wait_for_selector("#vocabBody .word-row")
    page.wait_for_timeout(300)
    for i in range(1, n + 1):
        page.locator("#vocabBody .word-row").nth(i).click()
        page.wait_for_timeout(12)
    page.wait_for_timeout(400)
    page.evaluate("""() => {
      var el = document.querySelector('#vocabChunks');
      window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 220, behavior: 'instant' });
    }""")
    page.wait_for_timeout(400)
    box = page.locator("#vocabChunks").bounding_box()
    print("chips box:", box, "viewport:", page.viewport_size)


def chip_center(page, i):
    b = page.locator(".chunk-chip[data-chunk='%d']" % i).bounding_box()
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def main():
    server = T.start_server()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()

            # ── 데스크톱 ──
            c = T.Ctx(browser, T.BASE, T.S1)
            page = c.goto()
            prepare(page)
            T.shot(page, "70_chip_list_before_desktop.png")
            page.click(".chunk-chip[data-chunk='2']"); page.wait_for_timeout(300)
            print("desktop 3구간:", page.locator(".chunk-chip.on").all_inner_texts(), T.chip_style(page, ".chunk-chip.on"))
            T.shot(page, "72_chip_third_selected_desktop.png")
            page.click(".chunk-chip[data-chunk='0']"); page.wait_for_timeout(300)
            T.shot(page, "71_chip_selected_desktop.png")
            page.locator("#vocabChunks").screenshot(path=os.path.join(T.SHOTS, "71b_chip_selected_desktop_bar.png"))
            print("desktop chip:", T.chip_style(page, ".chunk-chip.on"))
            c.close()

            # ── 모바일(실제 터치) ──
            m = T.Ctx(browser, T.BASE, T.S1, viewport={"width": 390, "height": 844}, mobile=True)
            mp = m.goto()
            prepare(mp)
            # 먼저 3구간을 눌러 1구간을 선택 해제한 뒤, 1구간을 실제 터치로 선택한다
            tx, ty = chip_center(mp, 2)
            cdp = m.ctx.new_cdp_session(mp)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": tx, "y": ty}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            mp.wait_for_timeout(350)
            print("3구간 선택:", mp.locator(".chunk-chip.on").all_inner_texts())
            T.shot(mp, "73_chip_before_tap_mobile.png")
            tx, ty = chip_center(mp, 0)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": tx, "y": ty}]})
            mp.wait_for_timeout(140)
            print("누르는 중 1구간:", T.chip_style(mp, ".chunk-chip[data-chunk='0']"))
            T.shot(mp, "74_chip_pressed_mobile.png")
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            mp.wait_for_timeout(400)
            T.shot(mp, "75_chip_selected_mobile.png")
            mp.locator("#vocabChunks").screenshot(path=os.path.join(T.SHOTS, "75b_chip_selected_mobile_bar.png"))
            print("mobile chip:", T.chip_style(mp, ".chunk-chip.on"))
            print("mobile overflow:", mp.evaluate("document.documentElement.scrollWidth - window.innerWidth"))
            print("mobile errors:", m.errors[:3])
            # 헤더 로고(새 아이콘)
            mp.locator(".topbar .brand").screenshot(path=os.path.join(T.SHOTS, "76_mobile_header_logo.png"))
            m.close()

            # 로그인 화면 아이콘(데스크톱)
            c2 = T.Ctx(browser, T.BASE, None, init="window.__AUTH = {signedIn: false, user: null};")
            lp = c2.goto()
            lp.wait_for_selector("#loginScreen:not([hidden])", timeout=8000)
            lp.wait_for_timeout(400)
            T.shot(lp, "77_login_icon_desktop.png")
            lp.locator(".login-icon").screenshot(path=os.path.join(T.SHOTS, "77b_login_icon.png"))
            c2.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
