from __future__ import annotations

import json
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent
SITE_ROOT = PROJECT_ROOT / "local_test_site" / "playground"

if not (SITE_ROOT / "index.html").is_file():
    raise SystemExit(
        "ERROR: Folder website tidak ditemukan. Letakkan file ini di folder utama "
        "AI-QA-Assistant dan pastikan local_test_site\\playground\\index.html tersedia."
    )

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def main() -> int:
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        lambda *args, **kwargs: QuietHandler(*args, directory=str(SITE_ROOT), **kwargs),
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()

    results: list[dict] = []
    page_errors: list[str] = []

    def record(name: str, passed: bool, detail: str = "") -> None:
        results.append({"test": name, "result": "PASS" if passed else "FAIL", "detail": detail})
        print(f"[{ 'PASS' if passed else 'FAIL' }] {name}" + (f" — {detail}" if detail else ""))

    def active_slide(page) -> int:
        return page.locator("#heroCarousel .dot").evaluate_all(
            "dots => dots.findIndex(dot => dot.getAttribute('aria-current') === 'true')"
        )

    def wait_slide(page, expected: int) -> bool:
        try:
            page.wait_for_function(
                "expected => [...document.querySelectorAll('#heroCarousel .dot')].findIndex"
                "(dot => dot.getAttribute('aria-current') === 'true') === expected",
                arg=expected,
                timeout=5000,
            )
            page.wait_for_function(
                "() => { const img=document.querySelector('#heroSlideImage');"
                " return img && img.complete && img.naturalWidth > 0; }",
                timeout=5000,
            )
            return True
        except Exception:
            return False

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/", wait_until="networkidle")
            page.locator("#heroSlideImage").wait_for(state="visible")
            page.wait_for_timeout(300)

            # Baseline and HTML fix
            draggable = page.locator("#heroSlideImage").evaluate("el => el.draggable")
            record("Image native drag disabled", draggable is False, f"draggable={draggable}")
            record("Initial carousel state", active_slide(page) == 0, f"active slide index={active_slide(page)}")

            # Mouse swipe
            box = page.locator("#heroCarousel").bounding_box()
            sx, ex, y = box["x"] + box["width"] * 0.78, box["x"] + box["width"] * 0.22, box["y"] + box["height"] / 2
            page.evaluate("window.__cmp010Events=[]; const c=document.querySelector('#heroCarousel');"
                          "['pointerdown','pointerup','pointercancel','dragstart'].forEach(t=>"
                          "c.addEventListener(t,e=>window.__cmp010Events.push(t),true));")
            page.mouse.move(sx, y)
            page.mouse.down()
            page.mouse.move(ex, y, steps=8)
            page.mouse.up()
            mouse_ok = wait_slide(page, 1)
            events = page.evaluate("window.__cmp010Events")
            record("Mouse horizontal swipe changes slide", mouse_ok, f"active={active_slide(page)}, events={events}")
            record("Mouse swipe does not start native drag", "dragstart" not in events and "pointercancel" not in events, f"events={events}")

            # Next and previous arrows
            page.locator("#heroCarousel .hero-arrow-next").click()
            next_ok = wait_slide(page, 2)
            record("Next arrow", next_ok, f"active={active_slide(page)}")
            page.locator("#heroCarousel .hero-arrow-prev").click()
            prev_ok = wait_slide(page, 1)
            record("Previous arrow", prev_ok, f"active={active_slide(page)}")

            # Dots
            dots = page.locator("#heroCarousel .dot")
            dot_count = dots.count()
            if dot_count >= 4:
                dots.nth(3).click()
                dots_ok = wait_slide(page, 3)
            else:
                dots_ok = False
            record("Carousel dots select matching slide", dots_ok, f"dot count={dot_count}, active={active_slide(page)}")

            # Keyboard
            page.locator("#heroCarousel").focus()
            page.keyboard.press("ArrowRight")
            key_right_ok = wait_slide(page, 0)
            page.keyboard.press("ArrowLeft")
            key_left_ok = wait_slide(page, 3)
            record("Keyboard ArrowRight and ArrowLeft", key_right_ok and key_left_ok,
                   f"after right={0 if key_right_ok else active_slide(page)}, after left={active_slide(page)}")
            # Mobile touch gesture using Chromium DevTools touch input.
            mobile_context = browser.new_context(
                viewport={"width": 390, "height": 844},
                device_scale_factor=1,
                is_mobile=True,
                has_touch=True,
            )
            mobile_page = mobile_context.new_page()
            mobile_page.on("pageerror", lambda error: page_errors.append(str(error)))
            mobile_page.goto(f"http://127.0.0.1:{server.server_port}/", wait_until="networkidle")
            mobile_page.locator("#heroSlideImage").wait_for(state="visible")
            mobile_box = mobile_page.locator("#heroCarousel").bounding_box()
            msx = mobile_box["x"] + mobile_box["width"] * 0.78
            mex = mobile_box["x"] + mobile_box["width"] * 0.22
            my = mobile_box["y"] + mobile_box["height"] / 2
            cdp = mobile_context.new_cdp_session(mobile_page)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": msx, "y": my, "id": 1}]})
            for step in range(1, 9):
                x = msx + (mex - msx) * step / 8
                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": my, "id": 1}]})
                time.sleep(0.025)
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
            touch_ok = wait_slide(mobile_page, 1)
            touch_action = mobile_page.locator("#heroCarousel").evaluate("el => getComputedStyle(el).touchAction")
            record("Mobile horizontal touch swipe", touch_ok, f"active={active_slide(mobile_page)}")
            record("Mobile vertical page pan remains allowed", "pan-y" in touch_action, f"touch-action={touch_action}")
            mobile_context.close()
            browser.close()

        record("No uncaught JavaScript page errors", not page_errors,
               "none" if not page_errors else " | ".join(page_errors))

    except Exception as exc:
        record("Test runner execution", False, f"{type(exc).__name__}: {exc}")
    finally:
        server.shutdown()
        server.server_close()

    passed = sum(item["result"] == "PASS" for item in results)
    failed = sum(item["result"] == "FAIL" for item in results)
    report = {
        "suite": "CMP010 Carousel Regression",
        "site_root": str(SITE_ROOT),
        "passed": passed,
        "failed": failed,
        "results": results,
    }
    report_path = PROJECT_ROOT / "backups" / "CMP010_regression_result.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n=== CMP010 SUMMARY ===")
    print(f"PASS: {passed} | FAIL: {failed}")
    print(f"REPORT: {report_path}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
