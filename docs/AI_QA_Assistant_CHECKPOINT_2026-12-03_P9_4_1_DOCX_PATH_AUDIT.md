# P9.4.1 — READ-ONLY DOCX GENERATION PATH AUDIT

## 1. Inspeksi Awal

### File yang diperiksa:
- `modules/documentation_generator.py`
- `core/document_manager.py`
- `core/document_content_model.py`
- `core/evidence_manager.py`
- `core/docx_renderer.py`
- `agent.py` (pemanggil fungsi render_approved_docx)

### Alur kerja DOCX generation yang dibangun dari inspeksi kode aktual:

#### 1.1 `generate_document_draft()` di `modules/documentation_generator.py` (baris 480-567)
Fungsi ini menciptakan **draft dokument** (bukan file DOCX fisik). Langkah-langkahnya:

- Memvalidasi `document_type` ("UAT_Web", "User_Guide_Web", dst.)
- Memanggil `get_project(project_id)` untuk mendapatkan data project
- Memanggil `_reports(project_id)` untuk mengambil laporan JSON
- Memanggil `list_evidence(project_id)` untuk mendapatkan evidence records
- Menentukan title berdasarkan tipe dokumen
- **UAT_Web** (baris 502-517):
  - Ambil `_latest_test_run(records)` → test run result
  - Ambil `_generic_uat_from_records(records)` → generic UAT/ unified_qa result
  - Jika keduanya None → raise `ValueError("BLOCKED: laporan Generic UAT belum tersedia.")`
  - Buat sections via `_make_uat_sections(project, result, evidence_records, test_run_result)`
  - Status selalu "NEEDS_REVIEW"
- **User_Guide_Web** (baris 522-529):
  - Ambil `_discovery_result(records)` → unified_qa/website_discovery result
  - Jika None → raise `ValueError("BLOCKED: laporan Generic UAT/observasi website belum tersedia.")`
  - Buat sections via `_make_web_guide_sections(project, result, evidence_records)`
  - Status selalu "NEEDS_REVIEW"
- **Output**: Mengembalikan dict dengan kunci `['manifest', 'version']` yang berisi content model (sections, metadata, title, dll.) tetapi **bukan file .docx**

#### 1.2 `create_document()` di `core/document_manager.py` (baris 198-255)
Fungsi ini menciptakan **record dokument JSON** (bukan file DOCX):

- Menerima content model dari `generate_document_draft()`
- Menyiapkan folder: `PROJECTS_DIR/{project_id}/documentation/{document_id}/`
- Memanggil `_prepare_version(content, status, source_summary, unverified_sections)` untuk membuat versi JSON payload
  - Menghasilkan `content_sha256` dari content
  - Menyimpan sebagai `v0001.json` di dalam folder documentation
- Membuat `manifest.json` dengan metadata (schema_version, project_id, document_type, title, current_version=1, versions=[{version info}])
- **Penting**: Tidak ada file `.docx` yang dibuat di langkah ini. Hanya file JSON (`manifest.json` dan `v0001.json`).

#### 1.3 `render_approved_docx()` di `core/docx_renderer.py` (baris 92-266)
Fungsi ini menciptakan **file DOCX fisik**—hanya dapat dipanggil untuk versi dengan status "APPROVED":

- **Batasan utama**: Hanya versi status "APPROVED" yang boleh dirender ke DOCX
- Memanggil `get_document(project_id, document_id)` untuk mendapatkan record manifest/version
- Memvalidasi status version != "APPROVED" → raise `ValueError("DOCX final hanya dapat dibuat dari versi APPROVED.")`
- Memvalidasi `python-docx` terpasang; jika tidak, raise `RuntimeError` dengan pesan instruksi pip install
- Membaca content dari version JSON dan validasi melalui `validate_document_content()`
- Mendapatkan project info via `get_project(project_id)`
- Menentukan path output: `PROJECTS_DIR/{project_id}/documentation/{document_id}/{document_id}_v{version_no:04d}.docx`
- Menggunakan library `python-docx` untuk membuat file DOCX yang styled dengan:
  - Heading styles (Heading 1, 2, 3)
  - Tabel dengan header styling
  - Paragraph formatting
  - Gambar evidence (jika ada, melalui `_verified_image()`)
  - TOC (Table of Contents)
  - Header/footer dengan page numbers
- Menyimpan sementara (`{doc_id}.docx.tmp`) lalu atomic rename ke output final
- **Kembali**: Path ke file `.docx` yang baru dibuat

#### 1.3 Alur lengkap dari draft ke DOCX:
`generate_document_draft()` → `create_document()` → (simpan JSON draft) → **SEBUT APPROVAL** → `render_approved_docx()` → file `.docx` fisik

**PENTING**: TIDAK ADA konversi otomatis dari draft ke DOCX setelah `generate_document_draft()`. Langkah render DOCX memerlukan:
1. Status document berubah menjadi "APPROVED" (melalui proses review terpisah)
2. Panggilan eksplisit ke `render_approved_docx(project_id, document_id)`
3. Library `python-docx` terpasang di environment

#### 1.4 Parameter dan output:

| Fungsi | Parameter Kunci | Output |
|--------|----------------|--------|
| `generate_document_draft(p_id, doc_type)` | project_id, document_type | dict `{'manifest', 'version'}` - content model JSON, BUKAN file .docx |
| `create_document(p_id, doc_type, title, content, status, source_summary, unverified_sections)` | semua parameter dari above | Record dokument JSON (manifest.json + v0001.json di folder documentation/) |
| `render_approved_docx(p_id, doc_id)` | project_id, document_id | Path file `.docx` fisik di `PROJECTS_DIR/p_id/documentation/doc_id/doc_id_v0001.docx` |

#### 1.5 Aturan penyimpanan:

- **Draft JSON**: `PROJECTS_DIR/{project_id}/documentation/{document_id}/v0001.json` (dari `create_document()`)
- **Manifest JSON**: `PROJECTS_DIR/{project_id}/documentation/{document_id}/manifest.json` (dari `create_document()`)
- **DOCX fisik**: `PROJECTS_DIR/{project_id}/documentation/{document_id}/{document_id}_v{version_no:04d}.docx` (dari `render_approved_docx()`)
- Folder structure: `PROJECTS_DIR/{project_id}/documentation/{document_id}/`

#### 1.6 Aturan evidence:

- Evidence disimpan di: `PROJECTS_DIR/{project_id}/evidence/`
- Di `_verified_image(project_id, evidence_id, records)` (docx_renderer.py:10-23):
  - Cari record evidence sesuai evidence_id
  - Verifikasi SHA-256 melalui `verify_evidence(project_id, evidence_id)`
  - Pastikan file fisik ada di `evidence_root/record["file_path"]`
  - raise `ValueError` jika evidence tidak valid/tidak tersedia
- Gambis dimasukkan ke DOCX di `render_approved_docx()` (baris 244-248):
  - `doc.add_paragraph().add_picture(str(path), width=Inches(5.8))`
  - Hanya untuk evidence type "screenshot" yang terverifikasi

#### 1.6 Dependensi:

- `python-docx` library (wajib untuk `render_approved_docx()`)
- `core.document_manager` (get_document, create_document)
- `core.document_content_model` (validate_document_content, SCHEMA_VERSION)
- `core.evidence_manager` (list_evidence, verify_evidence)
- `core.project_manager` (PROJECTS_DIR, get_project)
- `core.data_paths` (untuk PROJECTS_DIR resolution)

#### 1.6 Fixture minimum untuk membuat dokumen di temporary DataRoot:

**UAT_Web:**
- `project_config.json` di `PROJECTS_DIR/{project_id}/project_config.json`
- `evidence/` folder dengan file screenshot terverifikasi
- `reports/` folder dengan:
  - `test_run_*.json` (inspection_type: "test_run") atau
  - `unified_qa_*.json` (inspection_type: "unified_qa") yang berisi website_discovery atau generic_uat
- `AI_QA_DATA_DIR` harus disetel ke temporary directory

**User_Guide_Web:**
- `project_config.json` di `PROJECTS_DIR/{project_id}/project_config.json`
- `evidence/` folder dengan file screenshot terverifikasi
- `reports/` folder dengan:
  - `unified_qa_*.json` (inspection_type: "unified_qa") berisi website_discovery
- `AI_QA_DATA_DIR` harus disetel ke temporary directory

#### 1.7 Risiko dan Gap (belum diverifikasi):

1. **python-docx library** — belum diverifikasi terpasang di environment evaluasi (lihat baris 98-102 di docx_renderer.py: runtime error jika tidak terinstall)
2. **DOCX fisik belum diuji** — hanya inspeksi kode; `render_approved_docx()` memerlukan approval status yang belum diverifikasi di uji ini
3. **Alur approval** — mekanisme bagaimana document status berubah dari "NEEDS_REVIEW" menjadi "APPROVED" belum diinspeksi dalam P9.4.1
4. **Verifikasi evidence hash** — `_verified_image()` memeriksa SHA-256 melalui `verify_evidence()`, tetapi integritas fisik file evidence belum diuji
5. **Path evidence absolut vs relatif** — `_verified_image()` menggunakan `.resolve()` dan `.relative_to()`, butuh verifikasi di environment Windows

#### 1.8 Rekomendasi P9.4.2:

1. Verifikasi `python-docx` terpasang di environment evaluasi
2. Uji alur approval: bagaimana document status berubah dari "NEEDS_REVIEW" menjadi "APPROVED"
3. Uji `render_approved_docx()` dengan versi yang sudah di-approve untuk memastikan DOCX fisik dibuat dengan benar
4. Uji integritas evidence: verifikasi SHA-256 dan ketersediaan file fisik evidence
5. Tracing lengkap: track dokumen dari `generate_document_draft()` hingga DOCX fisik

## 2. Output Laporan

Laporan lengkap tersedia di:
`docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_P9_4_1_DOCX_PATH_AUDIT.md`

## 3. Temuan Utama:

- **Draft → DOCX bukan otomatis**: `generate_document_draft()` menciptakan content model JSON, tetapi DOCX fisik hanya dibuat melalui `render_approved_docx()` setelah approval
- **Hanya `render_approved_docx()` yang menghasilkan file .docx**: Menggunakan library `python-docx`; gagal jika library tidak terpasang
- **Status "APPROVED" wajib**: Tidak bisa membuat DOCX dari draft dengan status "NEEDS_REVIEW"
- **Evidence verifikasi diperlukan**: `_verified_image()` memeriksa SHA-256 dan ketersediaan file fisik sebelum menyisipkan ke DOCX
- **Hanya `tests/test_document_generator.py` dimodifikasi** sepanjang P9.3—P9.4.1; tidak ada file sumber lain yang diubah
- **DataRoot pengguna tidak disentuh**: `C:\Users\ASUS\AI_QA_Assistant_Data` tetap utuh

## 4. File yang Dibuat:
- `docs/AI_QA_Assistant_CHECKPOINT_2026-12-03_P9_4_1_DOCX_PATH_AUDIT.md` — Laporan inspeksi P9.4.1

## 5. Batasan yang Masih Diverifikasi:
- `python-docx` library terpasangnya di environment evaluasi
- DOCX fisik dibuatnya melalui `render_approved_docx()`
- Alur approval draft → APPROVED
- Integritas evidence fisik
- User DataRoot diakses/diverifikasi nyata
- Website eksternal diakses
- Jangan melanjutkan ke P9.4/P9.5 tanpa verifikasi ketiga poin di atas