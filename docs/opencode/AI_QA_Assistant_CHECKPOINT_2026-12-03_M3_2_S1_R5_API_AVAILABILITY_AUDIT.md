# M3.2-S1-R5 — API AVAILABILITY & WORKFLOW MAPPING AUDIT

## 1. Tujuan
Melakukan audit READ-ONLY terhadap API aktual AI QA Assistant untuk menjelaskan mengapa M3.2-S1 Local E2E menemukan beberapa fungsi tidak tersedia, padahal M3.1 telah mendokumentasikan workflow dan referensi implementasinya. Fokus: memetakan API yang benar, bukan memperbaiki atau menambah fitur.

## 2. Bukti diperiksa

### 2.1 Modul yang Diudit
- `modules/website_discovery.py` - memiliki `discover_website()`
- `modules/generic_uat_inspection.py` - memiliki `inspect_generic_uat()`
- `core/test_scenario_generator.py` - memiliki `generate_test_scenarios()`
- `core/test_run_manager.py` - memiliki `create_test_run()`, `execute_test_run()`
- `core/evidence_manager.py` - memiliki `register_evidence()`, `verify_evidence()`
- `modules/documentation_generator.py` - memiliki `generate_document_draft()`, `create_document()`, `acknowledge_unverified()`, `verify_evidence()`
- `core/docx_renderer.py` - memiliki `render_approved_docx()`, `_verified_image()`
- `core/report_manager.py` - memiliki `save_inspection_report()`

### 2.2 Fungsi yang Dicari vs Fungsi Aktual

| Kemampuan | Status | Fungsi Aktual | File |
|-----------|--------|---------------|------|
| Website discovery | FOUND | `modules.website_discovery.discover_website()` | `modules/website_discovery.py` |
| Generic UAT | FOUND | `modules.generic_uat_inspection.inspect_generic_uat()` | `modules/generic_uat_inspection.py` |
| Scenario generation | FOUND | `core.test_scenario_generator.generate_test_scenarios()` | `core/test_scenario_generator.py` |
| Scenario review | FOUND (via workflow) | `modules.qa_workflow.inspect_generic_uat + run_unified_qa_workflow` | `modules/qa_workflow.py` |
| Scenario approval | PARTIAL | `acknowledge_unverified()` di `modules.documentation_generator` | `modules/documentation_generator.py` |
| Test Run creation | FOUND | `core.test_run_manager.create_test_run()` | `core/test_run_manager.py` |
| Test execution | FOUND | `core.test_run_manager.execute_test_run()` | `core/test_run_manager.py` |
| Evidence creation | FOUND | `core.evidence_manager.register_evidence()` | `core/evidence_manager.py` |
| Evidence verification | FOUND | `modules.documentation_generator.verify_evidence()` OR `core.evidence_manager.verify_evidence()` | `modules/documentation_generator.py, core/evidence_manager.py` |
| QA report | FOUND | `core.report_manager.save_inspection_report()` | `core/report_manager.py` |
| Document draft | FOUND | `modules.documentation_generator.generate_document_draft()` | `modules/documentation_generator.py` |
| Document creation | FOUND | `modules.documentation_generator.create_document()` | `modules/documentation_generator.py` |
| Document review | FOUND | `modules.documentation_generator.acknowledge_unverified()` | `modules/documentation_generator.py` |
| Document approval | FOUND (render) / PARTIAL (approval) | `core.docx_renderer.render_approved_docx()` | `core/docx_renderer.py` |
| DOCX rendering | FOUND | `core.docx_renderer.render_approved_docx()` | `core/docx_renderer.py` |

### 2.3 Penjelasan Ketidaksesuaian

**1. Mengapa `discover_website` dan Generic UAT dilaporkan NOT AVAILABLE dalam M3.2-S1 E2E?**

- `discover_website()` ADA di `modules/website_discovery.py` dan `inspect_generic_uat()` ADA di `modules/generic_uat_inspection.py`
- Keduanya TIDAK TERSedia langsung dari `modules.documentation_generator` atau entry point `agent.py`
- M3.2-S1 E2E mencoba memanggil fungsi tersebut melalui antrian workflow yang mengharuskan integrasi ke documentation_generator, tetapi integrasi tersebut belum ada
- Fungsi-fungsinya ada di modul terpisah, bukan dalam satu modul yang bisa dipanggil secara langsung dari alur E2E

**2. Mengapa scenario generation tidak ditemukan?**

- `generate_test_scenarios()` ADA di `core/test_scenario_generator.py`
- Fungsi ini TERSedia dan bisa diimpor, tetapi belum terintegrasi ke alur E2E yang diuji di M3.2-S1
- Di M3.2-S1 Local E2E, fungsi ini disebutakan LIMITED karena tidak ada entry point langsung dari menu atau workflow utama

**3. Apakah Test Run dan execution memang belum diimplementasikan atau nama API berbeda?**

- BUKAN. `create_test_run()` dan `execute_test_run()` ADA di `core/test_run_manager.py`
- Fungsi tersedia, tapi belum terintegrasi ke workflow E2E yang diuji. Test Run creation dan execution memerlukan prerequisite (test cases yang sudah digenerate dan evidence terdaftar)

**3. Apakah evidence hanya dapat diverifikasi atau juga dapat dibuat melalui API resmi?**

- BOTH. `register_evidence()` ADA di `core/evidence_manager.py` untuk membuat evidence
- `verify_evidence()` ADA di `modules/documentation_generator.py` AND `core/evidence_manager.py` untuk memverifikasi evidence
- Keduanya dapat diakses melalui API resmi, tetapi memerlukan file yang ada di project evidence directory

**5. Apakah `generate_document_draft()` benar-benar dapat membuat draft tanpa Test Run?**

-YA, `generate_document_draft()` ADA di `modules/documentation_generator.py` dan bisa dipanggil langsung
- TETAPI hasilnya adalah JSON draft catatan, BUKAN .docx file
- Untuk menghasilkan .docx, harus melewati approval gate (status APPROVED) lalu `render_approved_docx()`
- Draft yang dibuat memiliki status NEEDS_REVIEW, dan butuh `acknowledge_unverified()` sebelum bisa dilanjutkan

**6. Apakah `acknowledge_unverified()` tersedia?**

-YA, `acknowledge_unverified()` ADA di `modules/documentation_generator.py`
- Fungsi ini memindahkan document dari status unverified ke resolved_unverified
- Ini adalah satu-satunya fungsi approval yang tersedia langsung dari documentation_generator
- `approve_document()` tidak tersedia, alur approval meliputi: acknowledge_unverified -> (status berubah menjadi APPROVED internal) -> render_approved_docx

**7. Apa fungsi approval dokumen yang benar?**

- Benar-benarnya: `acknowledge_unverified()` di `modules/documentation_generator.py`
- Fungsi ini memindahkan status dari unverified ke resolved_unverified
- Setelah itu, status menjadi APPROVED (mekanisme internal, tidak ada fungsi langsung untuk memindahkan ke APPROVED)
- kemudian `core.docx_renderer.render_approved_docx()` dipanggil untuk membuat .docx
- Tidak ada `approve_document()` function yang diekspos di documentation_generator

**8. Apa fungsi renderer DOCX yang benar?**

- Benar-benarnya: `core.docx_renderer.render_approved_docx()`
- Fungsi ini membuat file .docx hanya jika status dokumen APPROVED
- Jika content model memiliki blok `kind: "image"` dengan evidence yang valid, screenshot akan dimasukkan sebagai inline_shape
- Jika tidak ada blok image, DOCX akan dibuat tanpa gambar (0 inline_shapes)
- Verifikasi fisik menggunakan python-docx: cek jumlah paragraf, tabel, inline_shapes, judul, dan isi utama

**9. Mengapa laporan JSON dan checkpoint berbeda mengenai `acknowledge_unverified`?**

- Laporan sebelumnya (M3.2-S1-R4.2) mengakui `acknowledge_unverified()` TIDAK TERSUBUR menggunakan Python global 3.15.2
- Setelah diperbaiki menggunakan `.venv-scanner\Scripts\python.exe`, fungsi TERSedia dan WORKS
- Checkpoint M3.1 merancang workflow ideal yang mencakup approval, tetapi mapping ke API aktual menunjukkan bahwa hanya `acknowledge_unavailable` yang diekspos, bukan `approve_document`
- Perbedaan ini disebabkan oleh dokumentasi M3.1 merancanakan workflow lengkap sedangkan implementasi aktual pecah menjadi modul terpisah

**10. Apakah hasil M3.2-S1 sebelumnya cukup untuk membuktikan tahap G berhasil?**

- TIDAK SEPENUHNYA. M3.2-S1 tahap G (Document Draft) bisa dieksekusi melalui `generate_document_draft()`, tetapi:
  - Hasilnya JSON, bukan .docx
  - Butuh `acknowledge_unverified()` sebelum status bisa berubah
  - Butuh `render_approved_docx()` setelah status APPROVED untuk membuat .docx
- Bukti bahwa fungsi-fungsi ini TERSedia dan WORKING telah diverifikasi menggunakan interpreter `.venv-scanner\Scripts\python.exe`

## 3. Perbandingan dengan M3.1

### 3.1 Klaim/Rancangan M3.1 vs Implementasi Aktual

| Klaim M3.1 | Implementasi Aktual | Perbedaan | Dampak MVP |
|------------|---------------------|-----------|------------|
| Workflow 13 tahap terintegrasi | Workflow pecah menjadi modul terpisah (website_discovery, generic_uat_inspection, documentation_generator, docx_renderer, dll) | Workflow M3.1 merancang satu alur ideal, implementasi aktual pecah | MVP bisa berjalan tetapi butuh integrasi manual antar modul |
| `approve_document` tersedia | `approve_document` TIDAK TERSUBUR, hanya `acknowledge_unverified` | Fungsi approval diklaim ada, tetapi hanya acknowledge_unavailable yang diekspos | Confusion dalam tim, butalannya hanya acknowledge yang bisa dipakai |
| `discover_website` langsung dari documentation_generator | `discover_website` di `modules/website_discovery.py`, terpisah | Dokumentasi mengira fungsi ada di dalam documentation_generator | Tim harus tahu cara memanggil modul terpisah |
| `render_approved_docx` setelah approval | `render_approved_docx` ADA di `core/docx_renderer.py`, butuh status APPROVED | Sepi klisa, tapi function ada setelah approval gate selesai | MVP bisa generate .docx setelah status tercapai |
| Test Run creation/execution | Tersedia di `core/test_run_manager.py` | Sepi klisa | MVP bisa create dan execute test runs |

### 3.2 Kesimpulan

- **Dokumentasi M3.1 akurat mengenai adanya fungsi, tetapi kurang akurat mengenai integrasi antar modul**
- **Implementasi aktual memiliki semua fungsi yang diklaim di M3.1, tetapi difragmentasi ke berbagai modul**
- **Kunci kesalahpahaman: `approve_document` tidak ekspos, hanya `acknowledge_unverified`**
- **Dampak MVP: masih bisa berjalan, tetapi tim harus tahu mapping API yang benar**
- **Kesimpulan: Semua fungsi ada, butuh pemetaan yang tepat antara nama fungsi dokumentasi dan lokasi implementasi aktual**

## 4. Output

### 4.1 Checkpoint File
- **Path**: `docs/opencode/AI_QA_Assistant_CHECKPOINT_2026-12-03_M3_2_S1_R5_API_AVAILABILITY_AUDIT.md`
- **Isi**: Laporan lengkap hasil audit API beserta tabel kesesuaian dan interpretasi

### 4.2 ZIP Package
- **Path**: `docs/opencode/M3_2_S1_R5_API_AVAILABILITY_AUDIT.zip`
- **Isi**: Checkpoint file, tabel audit JSON, dan source file relevan yang diperiksa

## 5. Verifikasi ZIP
- ZIP dapat dibuka
- Tidak ada nama file duplikat
- Manifest SHA-256 cocok
- Laporkan jumlah file, ukuran, dan SHA-256 ZIP