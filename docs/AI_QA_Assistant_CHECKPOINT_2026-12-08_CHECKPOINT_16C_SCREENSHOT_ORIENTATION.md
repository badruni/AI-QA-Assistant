# AI QA Assistant — CHECKPOINT-16C — Screenshot Orientation & UAT Preview Readability

**Date and time:** 2026-12-08, 14:35 WIB (UTC+7)
**Phase / active task:** CHECKPOINT-16C — correct desktop/mobile screenshot presentation in the A4 print preview
**Status:** VERIFIED (unit + regression + full suite + real local smoke test)
**Related checkpoints:** `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16A_MENU12_NEWLINE_FIX.md`, `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16B_MENU10_OUTPUT.md`

## Objective and scope

- Objective: make evidence screenshots look correct in the document preview — desktop evidence landscape, mobile evidence portrait, aspect ratio preserved, and the preview large enough to actually read the QA screenshots.
- In scope: `core/document_viewer.py` (pagination + drawing of `image` blocks, preview window size) and its regression tests.
- Out of scope and untouched: scanner/capture logic, evidence file contents, QA report content/format, Word export (`core/docx_renderer.py`, `modules/documentation_generator.py`), Menu 10/Menu 12, DataRoot and client data, Git history.

## Audit performed before any change

1. **Capture side.** All browser sessions still use one desktop viewport:

   | File | Line | Viewport |
   |---|---|---|
   | `modules/frontend_scanner.py` | 310 | `{"width": 1365, "height": 768}` |
   | `modules/generic_uat_inspection.py` | 284 | `{"width": 1365, "height": 768}` |
   | `modules/website_discovery.py` | 215 | `{"width": 1365, "height": 768}` |
   | `modules/authentication_discovery.py` | 238 | `{"width": 1365, "height": 768}` |

   Screenshots are taken with `full_page=True` (`frontend_scanner.py:624`, `generic_uat_inspection.py:364`, `website_discovery.py:292`), so the saved PNG is usually taller than the viewport.

2. **Metadata actually stored.** Evidence is registered with `{"inspection": ...}` or `{"page_type": ...}` only (`frontend_scanner.py:632`, `generic_uat_inspection.py:167`, `website_discovery.py:125`). `core/evidence_manager.register_evidence()` accepts arbitrary `metadata`, but no capture writes viewport/device information today. No mobile capture path exists in the current code.

3. **Rendering side.** `DocumentViewer` reserved a fixed `image_height = 230` for every image and then drew it with `PhotoImage.subsample(factor)` where `factor = max(ceil(w/max_w), ceil(h/max_h))` — an integer-only downscale.

4. **Environment.** Pillow is not installed (`requirements.txt` has only `playwright`, `python-docx`), so smooth float resizing and `Image.thumbnail()` are unavailable. Tk's `subsample`/`zoom` accept integers only (probe: `zoom 0.47` → `TclError: expected integer but got "0.47"`).

## Root cause

Measured on the pre-change module (backup loaded as a separate module, real Tk drawing):

| Fixture | Source | Reserved slot | Actually drawn |
|---|---|---|---|
| desktop, viewport `1365x768` | 1365×768 | 642×230 | **342×192** (subsample 4) |
| mobile, viewport `390x844` | 390×844 | 642×230 | **98×211** (subsample 4) |
| desktop full page, viewport `1365x768` | 1365×2400 | 642×230 | **125×219** |
| portrait, no metadata | 800×1600 | 642×230 | **115×229** |

Three defects, all in the preview:

1. **No orientation awareness.** Orientation metadata was never read (and in practice is not stored), while the layout itself was orientation-blind: a 230 px tall slot for everything. Desktop evidence was therefore squeezed into a strip and mobile evidence into a tiny thumbnail.
2. **Integer-only scaling with a rounding tail.** `subsample()` can only divide by whole numbers, so a 1365 px wide screenshot was divided by 4 (→ 342 px) even though the column allows 642 px, and the smaller result was simply left in the corner of the 642×230 box.
3. **Fixed window.** `root.geometry("1100x850")` ignored the physical screen; on a 1366×768 laptop part of the preview sat below the screen edge with no way to see it.

## Design implemented

**Orientation resolution order** (nothing is invented):

1. Registered evidence metadata, if it really contains a viewport: `viewport` as `"1365x768"` / `"390 x 844"`, `{"width": .., "height": ..}`, or `(w, h)`; also `viewport_width` + `viewport_height`.
2. Otherwise the PNG `IHDR` dimensions (first 24 bytes only; the file is never decoded, rewritten or moved).
3. Equal width and height stays unclassified; malformed metadata (`"not-a-size"`, `"0x900"`, `(390,)`, non-dict) falls back to the dimensions rather than guessing a device.

**Layout and scaling:**

- Landscape (desktop) evidence uses the full content column (642 px); portrait (mobile) evidence is bounded to a 470 px wide column and stays vertically centred, so mobile screenshots read at their natural width instead of being shrunk to a stamp.
- Maximum image height is `CONTENT_BOTTOM - MARGIN_TOP - 28` (951 px on A4) — one evidence image per page at most, with room left for its caption.
- Images are only ever **downscaled**, by a rational factor `zoom / subsample` (denominator ≤ 16). The factor is the largest one that fits the box; among near-equal factors the one with the least rounding distortion of the original aspect ratio wins. No crop, no stretch, no upscaling of small images.
- `image_layout()` computes the page slot, and `_draw_page()` applies the same function to the on-screen box, so the drawn image fills exactly the reserved slot at 100% and stays proportional at 60–150% zoom.

**Preview window:** size is clamped to the physical screen (`min(1100, screen_w-80) × min(850, screen_h-120)`, floor 640×480), and the starting zoom is chosen so the whole A4 page width is visible (60–100%). The zoom buttons keep their previous 60–150% range.

## Files changed

| File | Change |
|---|---|
| `core/document_viewer.py` | Added `_png_dimensions()`, `_viewport_dimensions()`, `_orientation()`, `_fitted_subsample_zoom()`, `image_layout()`; pagination now reserves the real per-image slot (centred, with caption reserve); drawing uses the rational fit; added `CAPTION_RESERVE`/`IMAGE_BOX_H`/`PORTRAIT_IMAGE_W`; adaptive window size and fit-to-width starting zoom. +199 / −14 lines. |
| `tests/test_document_viewer_screenshot_layout.py` | New module, 18 tests: orientation, metadata parsing, fallback, aspect ratio, page box, no upscaling, caption room, window/zoom fit, real preview slot/drawing, zoom proportionality, evidence immutability, document immutability, missing evidence. |
| `docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16C_SCREENSHOT_ORIENTATION.md` | This record (new file). |

No other file was modified in this checkpoint.

## Backup and manifest

- Folder: `C:\Users\rbz-01-pc\AI_QA_Assistant_Backups\CHECKPOINT-16C_20261208_142316\`
- Files: `core\document_viewer.py` (the only file changed; the new test module did not exist before)
- Manifest: `BACKUP_MANIFEST_SHA256.csv` — 1/1 **VERIFIED** (size and SHA-256 identical)
- Before: `e8069c2ac3081d0a45316845a02ce2d6e908f384d7f897c5333cee426d90eecd` (17,734 B, 373 lines)
- After: `7cf4997e2b4b9e3d1bffe1365ba8feedeb920aeb66092d901eeca973f211adf6` (25,180 B, 559 lines)
- New test module: `e1d76530e9ea2dd04ec91fae56740cd7427b05f300114e02ef32df1adf56dd8e` (13,922 B, 341 lines)
- Encoding: UTF-8 without BOM, CRLF only (559/0 and 341/0 CRLF/bare-LF), final newline present, no trailing whitespace.
- No dependency was added; only the standard library (`struct`, `re`, `math`) and Tk are used.

## Tests executed and actual results

```text
.venv-scanner\Scripts\python.exe -m py_compile core\document_viewer.py tests\test_document_viewer_screenshot_layout.py
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_document_viewer_screenshot_layout
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_document_viewer_screenshot_layout tests.test_document_content_model tests.test_evidence_manager tests.test_evidence_viewer tests.test_evidence_viewer_open tests.test_demo_output_quality tests.test_documentation_generator
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py tests.test_agent_menu_and_restriction tests.test_document_generator
.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py
```

| Run | Result |
|---|---|
| `py_compile` on both files | exit 0 |
| New module (18 tests) | **OK**, 18 tests |
| Related suites (content model, evidence, documentation) | **OK**, 68 tests |
| Menu 10/12 regression + document generator | **OK**, 32 tests |
| Full isolated suite | **658 tests, 3 errors**, 1 skipped |

The 3 errors are the same pre-existing `tests/test_document_generator.py` DataRoot-isolation errors recorded in CHECKPOINT-16A/16B (658 = 640 baseline + 18 new tests). They are untouched by this checkpoint.

Regression coverage added (all passing):

1. Desktop viewport → landscape slot wider than tall, ≥ 600 px.
2. Mobile viewport (`dict`, tuple, string, `viewport_width`/`height`) → portrait slot.
3. Missing metadata → falls back to image dimensions, and equals the metadata result for the same landscape image.
4. Malformed metadata → no invented device, falls back to dimensions.
5. Square image → unclassified, not resized.
6. Aspect ratio preserved for all fixtures (< 1% error; measured worst case 0.47%).
7. Slot never exceeds the content box.
8. Small images are not upscaled.
9. Tall evidence still leaves room for its caption.
10. Preview window/zoom fits 640/780/900 px wide screens.
11. Real `DocumentViewer`: reserved slot equals drawn bbox at 100% for desktop, mobile and full-page evidence.
12. 150% preview zoom keeps the image proportional.
13. Evidence PNG SHA-256 values unchanged after previewing.
14. Document version/content unchanged after previewing.
15. Missing evidence still renders its placeholder.

## Smoke test

**Real rendering (performed):** the demo project `SMOKE16B` created in the CHECKPOINT-16B smoke run (local `local_test_site/playground`, throwaway DataRoot `%TEMP%\smoke16b_dataroot_*`) was regenerated as a real `UAT_Web` draft with `generate_document_draft()` and opened in the real `DocumentViewer`.

- 2 image blocks (1365×1040 full-page screenshots, metadata `{"page_type": ...}` / `{"inspection": ...}` — no viewport recorded, i.e. the fallback path).
- Before: both images on one page, slot 642×230, drawn **273×208** each.
- After: one image per page (pages 6 and 7), slot **630×480**, drawn **630×480** each — aspect 1.3125 preserved exactly, 2.3× larger in each dimension.
- `CONTENT_SHA_STABLE True`, `REPORTS_UNCHANGED True` (1 report), `EVIDENCE_UNCHANGED True` (5 PNGs), report JSON still parses.
- Before/after measured on the same document by loading the backup module and the current module side by side: same page count (7), same content hash, only the image presentation changed.

Synthetic fixtures (real Tk drawing, 100% zoom):

| Fixture | Source | Before slot | Before drawn | After slot | After drawn |
|---|---|---|---|---|---|
| desktop, viewport 1365×768 | 1365×768 | 642×230 | 342×192 | 625×350 | 625×350 |
| mobile, viewport 390×844 | 390×844 | 642×230 | 98×211 | 390×844 | 390×844 |
| desktop full page, viewport 1365×768 | 1365×2400 | 642×230 | 125×219 | 525×925 | 525×925 |
| portrait, no metadata | 800×1600 | 642×230 | 115×229 | 445×890 | 445×890 |

No client DataRoot, no client data, and no external network were used.

## Regression status and risks

- UAT preview: PASS — unit, real-window drawing, and the demo smoke test.
- Menu 10 and Menu 12: untouched. `agent.py` and `tests/test_agent_menu_and_restriction.py` were last written at 14:04/14:05 (16B work); their diffs are identical to the 16B state and their 32 related tests pass.
- Word export and QA report content: untouched (`core/docx_renderer.py`, `modules/documentation_generator.py` not modified); smoke confirmed report JSON bytes unchanged.
- Evidence originals: never written. The preview reads a 24-byte PNG header for sizing and renders the file read-only; SHA-256 verified unchanged after previewing.
- Scanner behaviour: untouched (no capture module changed). Consequence: new captures still store no viewport metadata, so orientation is decided by image dimensions.
- Known limit: a full-page desktop capture without viewport metadata is taller than wide and is therefore presented in the portrait (mobile) slot — 455×800 instead of 525×925 for 1365×2400. It is neither cropped nor distorted, and it disappears as soon as captures store their viewport. Recording `{"viewport": "1365x768"}` at capture time is the recommended follow-up, deliberately not done here because scanner logic was out of scope.
- Not verified this session: interactive use on a physical high-DPI monitor (Tk `scaling`), and real client evidence (DataRoot not accessed). All measurements come from real Tk rendering of local demo/synthetic evidence.
- Pre-existing, out of scope: `test_document_generator` isolation defect on full-suite runs (backlog, not fixed here).

## Git status

```text
 M agent.py                                  (16A/16B, unchanged in 16C)
 M core/document_viewer.py                   (this checkpoint)
 M tests/test_agent_menu_and_restriction.py  (16A/16B, unchanged in 16C)
?? tests/test_document_viewer_screenshot_layout.py   (this checkpoint)
?? docs/AI_QA_Assistant_CHECKPOINT_2026-12-08_CHECKPOINT_16C_SCREENSHOT_ORIENTATION.md
```

- Modified: 3 · Deleted: 36 (untouched `docs/opencode/*`) · Staged: 0 · Untracked: 146 (144 pre-existing + new test module + this checkpoint)
- `HEAD` = `origin/master` = `0641514a2497f9f52e9277ede9d1ab819f8ee4ae`
- No `git add/commit/push/fetch/pull/merge/rebase`, no `git clean/reset/restore`, no file deleted or moved.

## Next work (recommendations, not done)

1. Persist `{"viewport": "1365x768", "device": "desktop"}` (or the real per-session size) in `_register_screenshot_evidence()` so new evidence carries orientation explicitly; then mobile capture can be added without touching the preview.
2. Repair the pre-existing `test_document_generator` DataRoot isolation defect so the full suite is clean.
3. Apply the 16B compact progress renderer to Menu 4, or unify both menus on one renderer, after deciding the desired Menu 4 behaviour.
