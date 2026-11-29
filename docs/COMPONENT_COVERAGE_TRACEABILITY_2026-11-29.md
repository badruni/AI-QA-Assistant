# Component Coverage & Registry Traceability

**Tanggal audit:** 29 November 2026
**Basis:** source ZIP AI-QA-Assistant_AUDIT_20261129_120343.zip; current source files in this working tree.
**Metode:** source/static registry inspection. Report ini bukan hasil browser execution.

## 1. Ringkasan

| Metrik | Hasil | Interpretasi |
|---|---:|---|
| Komponen source registry | 57 | 57 ID unik |
| Source status Implemented | 21 | Klasifikasi source, bukan test Pass |
| Source status Partial | 19 | Klasifikasi source, bukan test Fail |
| Source status Not Implemented | 17 | Klasifikasi source, bukan hasil target website |
| Fixed runtime scenarios | 15 | Skenario internal QA Playground |
| DOM inventory scans | 57 | Satu scan kandidat DOM per komponen |
| Total runtime scenarios | 72 | 15 fixed + 57 DOM scans; sesuai registry validator |
| Fixed scenarios dengan component_id eksplisit | 2 | Referensi eksplisit pada runtime registry |
| Fixed scenarios tanpa component_id | 13 | Skenario QA Playground umum; bukan otomatis gap test komponen |
| Browser E2E test methods terdefinisi | 16 | Definisi statis; bukan bukti test telah dijalankan |
| Planning scenarios | 22 | ID planning berbeda dari runtime IDs |

## 2. Interpretasi coverage yang benar

- Runtime registry berisi 57 component inventory scans (SCN-CMP-xxx-DOM), satu per komponen.
- SCN-CMP-xxx-DOM adalah **DOM candidate inventory scan**. Ia hanya mencari selector kandidat dan tidak membuktikan perilaku komponen berfungsi.
- Status source implemented/partial/not_implemented bukan Test Status Pass/Fail.
- Fixed runtime scenario hanya dianggap terkait komponen jika properti component_id terisi eksplisit di qaScenarios.
- Browser E2E test methods ada sebagai kode test, tetapi tidak semua dipetakan ke runtime scenario ID. Keberadaan metode bukan bukti eksekusi.
- 22 Planning IDs tidak dipetakan satu-ke-satu ke 72 runtime IDs. Hubungan tersebut tetap belum disahkan.
- Tidak ada hasil aktual, evidence, bug, atau status Pass yang dibuat oleh laporan ini.

## 3. Requirement coverage melalui Component Inventory

Requirement yang muncul pada kolom Requirement terkait di 57 baris component matrix dicatat sebagai relasi dokumentasi, bukan relasi runtime assertion.

| Requirement ID | Referenced by component rows | Status mapping |
|---|---:|---|
| FR-001 | 0 | No component-row mapping recorded |
| FR-002 | 57 | Mapped in component inventory |
| FR-003 | 0 | No component-row mapping recorded |
| FR-004 | 40 | Mapped in component inventory |
| FR-005 | 0 | No component-row mapping recorded |
| FR-006 | 17 | Mapped in component inventory |
| FR-007 | 0 | No component-row mapping recorded |
| FR-008 | 17 | Mapped in component inventory |
| FR-009 | 1 | Mapped in component inventory |
| FR-010 | 0 | No component-row mapping recorded |
| FR-011 | 0 | No component-row mapping recorded |
| FR-012 | 0 | No component-row mapping recorded |
| FR-013 | 0 | No component-row mapping recorded |
| FR-014 | 0 | No component-row mapping recorded |
| FR-015 | 0 | No component-row mapping recorded |
| FR-016 | 0 | No component-row mapping recorded |

Requirement yang tidak direferensikan oleh component rows bukan otomatis tidak diuji; sebagian requirement bersifat lintas sistem dan perlu relasi scenario/test eksplisit pada desain lanjutan.

## 4. Component-to-registry traceability

| Component ID | Component | Source status | Requirement refs | Planning test dimensions | Runtime DOM scan | Fixed runtime component link |
|---|---|---|---|---|---|---|
| CMP-001 | Header | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-001-DOM` | SCN-A-001 |
| CMP-002 | Logo | implemented | FR-002, FR-004 | Normal | `SCN-CMP-002-DOM` | No explicit fixed link |
| CMP-003 | Hamburger Menu | implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-003-DOM` | No explicit fixed link |
| CMP-004 | Expandable Sidebar | not_implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-004-DOM` | No explicit fixed link |
| CMP-005 | Overlay Navigation | partial | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-005-DOM` | No explicit fixed link |
| CMP-006 | Bottom Navigation | not_implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-006-DOM` | No explicit fixed link |
| CMP-007 | Footer | implemented | FR-002, FR-004 | Normal | `SCN-CMP-007-DOM` | No explicit fixed link |
| CMP-008 | Floating Go to Top | partial | FR-002, FR-004 | Normal | `SCN-CMP-008-DOM` | No explicit fixed link |
| CMP-009 | Hero Banner | implemented | FR-002, FR-004 | Normal | `SCN-CMP-009-DOM` | No explicit fixed link |
| CMP-010 | Image Carousel / Slider | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-010-DOM` | No explicit fixed link |
| CMP-011 | Carousel Indicator | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-011-DOM` | No explicit fixed link |
| CMP-012 | CTA Button | implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-012-DOM` | No explicit fixed link |
| CMP-013 | What's On Section | implemented | FR-002, FR-004 | Normal | `SCN-CMP-013-DOM` | No explicit fixed link |
| CMP-014 | Event Card | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-014-DOM` | No explicit fixed link |
| CMP-015 | Winner Table | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-015-DOM` | No explicit fixed link |
| CMP-016 | Horizontal Carousel | not_implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-016-DOM` | No explicit fixed link |
| CMP-017 | Highlights Section | implemented | FR-002, FR-004 | Normal | `SCN-CMP-017-DOM` | No explicit fixed link |
| CMP-018 | Category Card | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-018-DOM` | No explicit fixed link |
| CMP-019 | Latest Discussions | implemented | FR-002, FR-004 | Normal | `SCN-CMP-019-DOM` | No explicit fixed link |
| CMP-020 | Discussion Card | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-020-DOM` | No explicit fixed link |
| CMP-021 | Comment Input | not_implemented | FR-002, FR-006, FR-008, FR-009 | Normal, Negative, Accessibility | `SCN-CMP-021-DOM` | No explicit fixed link |
| CMP-022 | Comment Thread | not_implemented | FR-002, FR-004 | Normal | `SCN-CMP-022-DOM` | No explicit fixed link |
| CMP-023 | Nested Comments | not_implemented | FR-002, FR-004 | Normal | `SCN-CMP-023-DOM` | No explicit fixed link |
| CMP-024 | Like Button | not_implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-024-DOM` | No explicit fixed link |
| CMP-025 | Comment Counter | partial | FR-002, FR-004 | Normal | `SCN-CMP-025-DOM` | No explicit fixed link |
| CMP-026 | View Counter | partial | FR-002, FR-004 | Normal | `SCN-CMP-026-DOM` | No explicit fixed link |
| CMP-027 | Reels Section | partial | FR-002, FR-004 | Normal | `SCN-CMP-027-DOM` | No explicit fixed link |
| CMP-028 | Video Card | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-028-DOM` | No explicit fixed link |
| CMP-029 | Video Play Button | partial | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-029-DOM` | No explicit fixed link |
| CMP-030 | Gallery Section | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-030-DOM` | No explicit fixed link |
| CMP-031 | Masonry Grid | not_implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-031-DOM` | No explicit fixed link |
| CMP-032 | Infinite Scroll | not_implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-032-DOM` | No explicit fixed link |
| CMP-033 | Hover Interaction | implemented | FR-002, FR-004 | Normal | `SCN-CMP-033-DOM` | No explicit fixed link |
| CMP-034 | Tooltip | not_implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-034-DOM` | No explicit fixed link |
| CMP-035 | Expand / Collapse | partial | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-035-DOM` | No explicit fixed link |
| CMP-036 | Scrollable Container | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-036-DOM` | No explicit fixed link |
| CMP-037 | Horizontal Scroll | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-037-DOM` | No explicit fixed link |
| CMP-038 | Vertical Scroll | not_implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-038-DOM` | No explicit fixed link |
| CMP-039 | Modal / Popup | implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-039-DOM` | SCN-N-005 |
| CMP-040 | Floating Button | partial | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-040-DOM` | No explicit fixed link |
| CMP-041 | Loading Indicator | not_implemented | FR-002, FR-004 | Normal | `SCN-CMP-041-DOM` | No explicit fixed link |
| CMP-042 | Category Label | partial | FR-002, FR-004 | Normal | `SCN-CMP-042-DOM` | No explicit fixed link |
| CMP-043 | Article Card | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-043-DOM` | No explicit fixed link |
| CMP-044 | Content Thumbnail | implemented | FR-002, FR-004 | Normal | `SCN-CMP-044-DOM` | No explicit fixed link |
| CMP-045 | Content Grid | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-045-DOM` | No explicit fixed link |
| CMP-046 | Pagination | not_implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-046-DOM` | No explicit fixed link |
| CMP-047 | Load More / More Threads | not_implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-047-DOM` | No explicit fixed link |
| CMP-048 | Gallery Image Viewer | implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-048-DOM` | No explicit fixed link |
| CMP-049 | Responsive Header | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-049-DOM` | No explicit fixed link |
| CMP-050 | Responsive Sidebar | not_implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-050-DOM` | No explicit fixed link |
| CMP-051 | Responsive Bottom Navigation | not_implemented | FR-002, FR-006, FR-008 | Normal, Accessibility, Responsive | `SCN-CMP-051-DOM` | No explicit fixed link |
| CMP-052 | Responsive Grid | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-052-DOM` | No explicit fixed link |
| CMP-053 | Responsive Carousel | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-053-DOM` | No explicit fixed link |
| CMP-054 | Responsive Card | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-054-DOM` | No explicit fixed link |
| CMP-055 | Responsive Table | partial | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-055-DOM` | No explicit fixed link |
| CMP-056 | Responsive Gallery | implemented | FR-002, FR-004 | Normal, Responsive, Accessibility | `SCN-CMP-056-DOM` | No explicit fixed link |
| CMP-057 | Accordion | not_implemented | FR-002, FR-006, FR-008 | Normal, Negative, Accessibility, Responsive | `SCN-CMP-057-DOM` | No explicit fixed link |

## 5. Fixed runtime scenarios

| Runtime ID | Lab | Component reference | Purpose |
|---|---|---|---|
| SCN-N-001 | normal | — | Check homepage route and root container; record selector and ready state. |
| SCN-N-002 | normal | — | Check QA Lab section and route target. |
| SCN-N-003 | normal | — | Record initial tab/pane, switch to catalog, and verify restoration of the initial pane. |
| SCN-N-004 | normal | — | Verify theme changes and root theme, storage, and theme-color metadata are restored. |
| SCN-N-005 | normal | CMP-039 | Verify dialog opens, focus moves to close, closes, and returns to opener. |
| SCN-X-001 | negative | — | Use a non-empty probe query, test empty input, and verify probe plus initial UI state restoration. |
| SCN-X-002 | negative | — | Threshold outside configured range must be clamped. |
| SCN-X-003 | negative | — | Simulation must not create network requests. |
| SCN-A-001 | accessibility | CMP-001 | Check navigation landmark label. |
| SCN-A-002 | accessibility | — | Check tab buttons and selected state. |
| SCN-A-003 | accessibility | — | Check search, buttons, and labels. |
| SCN-R-001 | responsive | — | Compare scroll width with viewport width. |
| SCN-R-002 | responsive | — | Check workbench bounding box against viewport. |
| SCN-S-001 | security | — | No external request is sent by the simulator. |
| SCN-S-002 | security | — | Local simulation stops at configured threshold. |

## 6. Browser E2E test method inventory

Metode berikut ditemukan secara statis di `tests/test_qa_playground_browser_e2e.py`. Daftar ini tidak menyatakan bahwa test dijalankan atau lulus.

- test_footer_hash_target_and_internal_hash_links
- test_theme_toggle_persists_and_restores
- test_hero_carousel_next_and_dot_state
- test_gallery_dialog_focus_and_restore
- test_mobile_drawer_focus_escape_and_restore
- test_workbench_tabs_support_arrow_keyboard
- test_threshold_scenario_checks_boundary_values
- test_safe_checks_and_export_schema
- test_responsive_viewport_matrix_records_geometry
- test_homepage_and_qa_lab_hash_navigation
- test_catalog_search_scan_and_clear_lifecycle
- test_403_simulation_stays_local_and_reports_limit
- test_reduced_motion_preference_is_respected
- test_no_uncaught_page_errors_during_core_flows
- test_checkpoint_e_accessibility_scenario_and_export_metadata
- test_checkpoint_e_functional_tab_scenario_exports_as_behavioral

## 7. QA Lab dimension

Komponen menyimpan `relevant_labs` pada source registry. DOM inventory scan runtime dibuat dengan lab `normal`; pemilihan lab tidak berarti semua behavior pada dimensi tersebut telah dieksekusi.

| QA Lab | Komponen yang mencantumkan lab |
|---|---:|
| Normal Scenarios | 57 |
| Negative Test Lab | 42 |
| Accessibility Lab | 48 |
| Responsive Lab | 50 |
| Security Behavior Lab | 0 |

## 8. Gap dan batas interpretasi

1. Hanya fixed runtime scenarios yang memiliki `component_id` eksplisit yang dihitung sebagai fixed component link. Link yang ditemukan: 2 dari 15 fixed scenarios.
2. Semua 57 komponen memiliki satu DOM scan candidate. Ini inventory coverage, bukan functional behavior coverage.
3. Hubungan antara 22 planning scenarios dan runtime scenarios belum disahkan; jangan mengarang crosswalk.
4. Component matrix memetakan requirement secara parsial. Requirement lintas sistem perlu test-case mapping tersendiri.
5. E2E test methods perlu dijalankan pada Windows/Chromium lokal dan hasilnya dicatat; definisi test saja bukan hasil.
6. Tidak ada komponen yang dinaikkan status implementasinya dan tidak ada extension yang dipromosikan ke baseline.

## 9. Rekomendasi tahap berikutnya

- Buat crosswalk yang disetujui manusia untuk `FR → Planning Scenario → Runtime Scenario / E2E Test → Evidence`.
- Untuk tiap komponen, bedakan `DOM inventory`, `behavior assertion`, `keyboard/accessibility assertion`, dan `responsive assertion`.
- Tambahkan runtime component links hanya setelah langkah dan expected result benar-benar sesuai.
- Pertahankan safety guard, client isolation, 403 stop threshold, dan larangan bypass CAPTCHA/WAF/Cloudflare.

## 10. Script Batch Storage Policy

Script sekali pakai disimpan di `C:\Users\ASUS\Projects\Script_batch`, bukan Downloads atau root repository. Backup disimpan di `C:\Users\ASUS\AI_QA_Assistant_Backups`. Jika berpindah laptop, sesuaikan dan dokumentasikan lokasi tersebut.
