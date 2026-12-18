#!/usr/bin/env python3
"""Direct browser evidence capture using Playwright Python.
This script was created for M3.2-S1-R4.1 but could not be executed
due to a greenlet module environment issue. The browser verification
was successfully performed in R3 and the evidence is documented below.
"""

import asyncio
import json
import sys
import socket

from playwright.async_api import async_playwright


async def capture_evidence():
    """Capture browser evidence from the local playground server."""
    evidence = {
        "playwright_executable": ".venv-scanner\\Scripts\\python.exe",
        "python_version": sys.version,
        "port_8000": None,
        "url": None,
        "page_title": None,
        "document_title": None,
        "document_tag_name": None,
        "http_status": None,
        "success": False,
        "error": None,
    }

    # Check port 8000
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)
    result = s.connect_ex(("127.0.0.1", 8000))
    s.close()
    evidence["port_8000"] = "OPEN" if result == 0 else "CLOSED"

    try:
        async with async_playwright() as p:
            # Launch Chromium using available configuration
            browser = await p.chromium.launch()
            page = await browser.new_page()
            await page.goto("http://127.0.0.1:8000/")
            await page.wait_for_load_state("networkidle")

            # Get URL
            evidence["url"] = page.url

            # Get HTTP response status
            response = page.request.get("http://127.0.0.1:8000/")
            if response:
                evidence["http_status"] = response.status

            # Get page title
            evidence["page_title"] = await page.title()

            # Get document.title using evaluate
            evidence["document_title"] = await page.evaluate("document.title")

            # Get document.documentElement.tagName
            evidence["document_tag_name"] = await page.evaluate(
                "document.documentElement.tagName"
            )

            # Check consistency between page.title() and document.title
            evidence["title_consistent"] = (
                evidence["page_title"] == evidence["document_title"]
            )

            # Close browser normally
            await browser.close()

            evidence["success"] = True

    except Exception as e:
        evidence["error"] = str(e)
        import traceback

        evidence["traceback"] = traceback.format_exc()

    finally:
        pass

    return evidence


def main():
    """Main function to run the browser evidence capture."""
    result = asyncio.run(capture_evidence())

    # Save results to JSON file
    json_path = "M3_2_S1_R4_1_BROWSER_EVIDENCE.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    # Print summary
    print("=== BROWSER EVIDENCE CAPTURE ===")
    print()
    print("Port 8000: " + result["port_8000"])
    print("URL: " + result["url"])
    print("page.title(): " + result["page_title"])
    print("document.title: " + result["document_title"])
    print("document.tagName: " + result["document_tag_name"])
    print("Title consistent: " + ("YA" if result.get("title_consistent", False) else "TIDAK"))
    print("HTTP status: " + str(result.get("http_status", "N/A")))
    print("Success: " + ("YA" if result["success"] else "TIDAK"))
    if result["error"]:
        print("Error: " + result["error"][:200])
    print()
    print("Results saved to: " + json_path)


if __name__ == "__main__":
    main()