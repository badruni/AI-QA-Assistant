# Checkpoint H — FR → Scenario → Runtime/E2E → Evidence Crosswalk

**Tanggal:** 29 November 2026
**Basis:** source ZIP `AI-QA-Assistant_AUDIT_20261129_152043.zip`.
**Metode:** source/static inspection. Ini bukan hasil browser execution dan bukan approval final atas kandidat mapping.

## 1. Ringkasan sumber

| Artefak | Jumlah | Interpretasi |
|---|---:|---|
| Functional Requirements | 16 | FR IDs dari Requirements Matrix |
| Planning Scenarios | 22 | Planning IDs dari Requirements Matrix |
| Fixed runtime scenarios | 15 | Literal IDs di `qaScenarios` |
| Component DOM inventory scans | 57 | Dibangkitkan dinamis satu per komponen |
| Total runtime scenarios | 72 | 15 fixed + 57 DOM scans; source validator menetapkan 72 |
| Browser E2E methods | 16 | Metode terdefinisi, bukan bukti eksekusi |
| Explicit E2E → runtime links | 3 | Literal scenario IDs yang ditemukan di tiga metode E2E |
| Actual evidence artifacts in ZIP | 0 identified | ZIP audit source tidak menyediakan bukti eksekusi per scenario |

## 2. Aturan interpretasi

- Kandidat FR ↔ Planning Scenario di bagian 3–4 adalah **usulan relevansi semantik untuk review manusia**, bukan relasi yang sudah disahkan dalam source.
- Tidak ada pemetaan Planning Scenario ↔ Runtime Scenario yang disahkan dalam source snapshot. Jangan menyamakan ID atau status antar-registry.
- E2E ↔ Runtime hanya dicatat sebagai eksplisit bila metode test menyebut Runtime ID secara literal.
- `Run safe checks` menjalankan 70 record (57 DOM inventory + 13 fixed non-security); ini bukan 72 scenario seluruhnya dan bukan bukti bahwa semua komponen berfungsi.
- Evidence minimum di planning matrix adalah kebutuhan evidence yang direncanakan. Itu bukan bukti evidence aktual telah direkam.
- Runtime scenario definitions memulai `actual_result`, `evidence_ref`, dan `last_verified` sebagai null serta `status` sebagai `not_run`.

## 3. Kandidat FR → Planning Scenario (perlu review)

| Requirement | Candidate Planning IDs | Status |
|---|---|---|
| FR-001 | `SCN-NAV-001`, `SCN-RESP-001` | Candidate — review required |
| FR-002 | `SCN-FORM-001`, `SCN-UPL-001`, `SCN-VID-001`, `SCN-LAZY-001`, `SCN-A11Y-001` | Candidate — review required |
| FR-003 | — | No candidate identified |
| FR-004 | `SCN-HDR-001`, `SCN-ALERT-001`, `SCN-LOAD-001`, `SCN-A11Y-001` | Candidate — review required |
| FR-005 | — | No candidate identified |
| FR-006 | `SCN-NAV-001`, `SCN-CAR-001`, `SCN-MOD-001`, `SCN-ACC-001`, `SCN-EXP-001`, `SCN-TAB-001`, `SCN-SRCH-001`, `SCN-SORT-001`, `SCN-VID-001`, `SCN-CONSENT-001` | Candidate — review required |
| FR-007 | `SCN-HDR-001`, `SCN-LAZY-001`, `SCN-RESP-001` | Candidate — review required |
| FR-008 | `SCN-CAR-001`, `SCN-MOD-001`, `SCN-ACC-001`, `SCN-EXP-001`, `SCN-TAB-001`, `SCN-FORM-001`, `SCN-ALERT-001`, `SCN-VID-001`, `SCN-A11Y-001` | Candidate — review required |
| FR-009 | `SCN-ACC-001`, `SCN-VAL-001`, `SCN-UPL-001`, `SCN-SRCH-001`, `SCN-SORT-001`, `SCN-LOAD-001`, `SCN-EMPTY-001`, `SCN-ERR-001`, `SCN-CONSENT-001` | Candidate — review required |
| FR-010 | — | No candidate identified |
| FR-011 | — | No candidate identified |
| FR-012 | — | No candidate identified |
| FR-013 | `SCN-CONSENT-001`, `SCN-SEC-001` | Candidate — review required |
| FR-014 | — | No candidate identified |
| FR-015 | — | No candidate identified |
| FR-016 | `SCN-SEC-001` | Candidate — review required |

Kandidat dipilih dari tujuan/variasi/evidence yang tertulis pada planning scenario dan definisi FR. Tidak ada kandidat untuk FR yang sifatnya cross-cutting atau belum memiliki scenario yang jelas; hal tersebut merupakan gap yang perlu keputusan, bukan alasan untuk mengarang relasi.

## 4. Planning Scenario register dan kandidat requirement

| Planning ID | Candidate FR | QA Lab | Minimum evidence (planned) | Mapping status |
|---|---|---|---|---|
| `SCN-NAV-001` | FR-001, FR-006 | Normal, Responsive | URL sebelum/sesudah, screenshot | Candidate — review required |
| `SCN-HDR-001` | FR-004, FR-007 | Normal, Responsive | Screenshot sebelum/sesudah, computed position | Candidate — review required |
| `SCN-CAR-001` | FR-006, FR-008 | Normal, Accessibility, Responsive | Active slide/index, screenshot | Candidate — review required |
| `SCN-MOD-001` | FR-006, FR-008 | Normal, Accessibility, Negative | Screenshot, modal state, active element | Candidate — review required |
| `SCN-ACC-001` | FR-006, FR-008, FR-009 | Normal, Accessibility, Negative | aria-expanded, panel visibility, screenshot | Candidate — review required |
| `SCN-EXP-001` | FR-006, FR-008 | Normal, Accessibility | State sebelum/sesudah | Candidate — review required |
| `SCN-TAB-001` | FR-006, FR-008 | Normal, Accessibility | aria-selected, panel aktif | Candidate — review required |
| `SCN-FORM-001` | FR-002, FR-008, FR-009 | Normal, Negative, Accessibility | Metadata field, screenshot; nilai sensitif disamarkan | Candidate — review required |
| `SCN-VAL-001` | FR-009 | Normal, Negative | Pesan validasi, state field | Candidate — review required |
| `SCN-UPL-001` | FR-002, FR-009 | Normal, Negative | Metadata input/state; tanpa persistensi file tanpa izin | Candidate — review required |
| `SCN-SRCH-001` | FR-006, FR-009 | Normal, Negative | Query tersanitasi, jumlah hasil | Candidate — review required |
| `SCN-SORT-001` | FR-006, FR-009 | Normal, Negative | Urutan sebelum/sesudah | Candidate — review required |
| `SCN-ALERT-001` | FR-004, FR-008 | Normal, Accessibility | Role, teks tersanitasi, screenshot | Candidate — review required |
| `SCN-LOAD-001` | FR-004, FR-009 | Normal, Negative | State, timing, screenshot | Candidate — review required |
| `SCN-EMPTY-001` | FR-009 | Normal, Negative | Pesan dan state | Candidate — review required |
| `SCN-ERR-001` | FR-009 | Negative Test | Pesan, status komponen, screenshot | Candidate — review required |
| `SCN-VID-001` | FR-002, FR-006, FR-008 | Normal, Accessibility | Metadata kontrol dan state | Candidate — review required |
| `SCN-LAZY-001` | FR-002, FR-007 | Normal, Negative | Resource state, screenshot | Candidate — review required |
| `SCN-CONSENT-001` | FR-006, FR-009, FR-013 | Normal, Negative | State dialog dan tindakan terpilih | Candidate — review required |
| `SCN-RESP-001` | FR-001, FR-007 | Responsive Lab | Screenshot dan dimensi viewport | Candidate — review required |
| `SCN-A11Y-001` | FR-002, FR-004, FR-008 | Accessibility Lab | DOM snapshot terpilih, focus trace | Candidate — review required |
| `SCN-SEC-001` | FR-013, FR-016 | Security Behavior Lab | Request log tersanitasi, status, stop reason | Candidate — review required |

## 5. Runtime Scenario → Browser E2E links (explicit only)

| E2E method | Runtime ID literal in method | Mapping status |
|---|---|---|
| `test_threshold_scenario_checks_boundary_values` | `SCN-X-002` | Explicit source reference |
| `test_checkpoint_e_accessibility_scenario_and_export_metadata` | `SCN-A-003` | Explicit source reference |
| `test_checkpoint_e_functional_tab_scenario_exports_as_behavioral` | `SCN-N-003` | Explicit source reference |

Metode E2E lainnya tidak menyebut Runtime ID secara literal. Ini tidak berarti tidak ada cakupan yang relevan; hanya berarti belum ada relasi ID eksplisit di source.

Broad test coverage yang bukan one-to-one link:
- `test_safe_checks_and_export_schema` menunggu 70 safe-check records dan memvalidasi export schema/counts; metode ini tidak mencantumkan 70 Runtime IDs individual.
- `test_catalog_search_scan_and_clear_lifecycle` menjalankan lifecycle DOM inventory scan dan memeriksa count 57; ini bukan assertion perilaku fungsional setiap komponen.

## 6. Evidence crosswalk dan ketersediaan

| Layer | Evidence expected/available | Current status in source snapshot |
|---|---|---|
| Planning scenario | Minimum evidence tercantum pada Requirements Matrix | Planned only; no actual result attached |
| Runtime scenario definition | `actual_result`, `evidence_ref`, `last_verified`, `status` | Initial defaults null / `not_run` |
| Browser E2E | Browser assertions dan optional exported metadata | Test code exists; execution on user Windows not established by ZIP |
| Persisted screenshot / trace / export | Evidence artifact dengan path terverifikasi | No actual execution evidence artifact identified in ZIP |

Jangan mengarang evidence path. Setelah real run, lampirkan exact generated evidence reference dan catat execution ID, timestamp, viewport, sanitized URL, result, dan scanner version. Redact sensitive values sebelum persistensi.

## 7. Crosswalk gaps requiring human decision

1. Review dan approve/reject setiap Candidate FR ↔ Planning Scenario di bagian 3–4.
2. Definisikan Planning Scenario → Runtime Scenario atau E2E Test hanya setelah langkah dan expected result terbukti ekuivalen.
3. Tambahkan Runtime Scenario IDs ke E2E test hanya jika test benar-benar menjalankan scenario tersebut.
4. Definisikan evidence storage dan reference format menggunakan actual generated paths; jangan menebak path.
5. FR-003 (classification), FR-005 (confidence), FR-010 (scenario generation), FR-011 (result separation), FR-012 (evidence/report), FR-014 (client isolation), dan FR-015 (regression) memerlukan desain verifikasi cross-cutting karena belum memiliki kandidat planning scenario khusus di crosswalk ini.

## 8. Safety and scope boundaries

- Security Behavior scenarios hanya dijalankan terhadap local fixtures yang diizinkan; jangan bypass CAPTCHA, Cloudflare, WAF, atau kontrol lain.
- Pertahankan allowlist, rate limits, redirect policy, dan configured 403 stop threshold.
- Jangan simpan password, token, cookie, authorization header, atau nilai input sensitif di log/evidence.
- Pertahankan isolasi data klien; jangan ubah data klien dalam crosswalk dokumentasi ini.
- `Blocked` bukan `Fail`; `N/A` wajib disertai alasan; `Pass` memerlukan actual result yang diperiksa.

## 9. Next review checkpoint

Checkpoint H menghasilkan baseline crosswalk untuk direview. Langkah berikutnya adalah review manusia atas kandidat link dan persetujuan konvensi evidence reference sebelum menambahkan mapping runtime/E2E lebih lanjut.

## 10. Script Batch Storage Policy

Script sekali pakai disimpan di `C:\Users\ASUS\Projects\Script_batch`, bukan Downloads atau root repository. Backup disimpan di `C:\Users\ASUS\AI_QA_Assistant_Backups`. Jika berpindah laptop, verifikasi dan sesuaikan kedua lokasi tersebut.
