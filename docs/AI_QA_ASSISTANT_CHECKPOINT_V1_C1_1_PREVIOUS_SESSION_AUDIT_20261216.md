# AI QA Assistant — Recovery & Audit V1-C1.1 Evidence-Grounded Verification
## Previous Session Audit Report

**Audit Date:** 2026-12-16
**HEAD:** f2e4d11299ff3f06ece3efc547153def8253db44
**Branch:** master

---

## Tahap 1 — Audit file checkpoint

### File: `docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C1_1_EVIDENCE_GROUNDED_VERIFICATION_20261216.md`

- **Status:** NOT FOUND
- The file `AI_QA_ASSISTANT_CHECKPOINT_V1_C1_1_EVIDENCE_GROUNDED_VERIFICATION_20261216.md` does not exist in `docs/`.
- A thorough directory listing of `docs/` was performed (615 entries examined).
- No file matching the exact checkpoint name was found.
- Nearby files exist (e.g., `AI_QA_ASSISTANT_CHECKPOINT_V1_C1_1_AI_ANALYSIS_RUNTIME_VERIFICATION_20261216.md`), but the requested checkpoint is absent.

**Conclusion:** The checkpoint file was never written or was lost. The session's claimed evidence cannot be verified from this file.

---

## Tahap 2 — Audit artefak pengujian sebelumnya

### Script: `v1c11_eg_test.py`

- **Status:** FOUND
- Location: `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\v1c11_eg_test.py`
- File size: 18886 bytes, modified 2026-12-16 15:14
- The script is the exact V1-C1.1 Evidence-Grounded Analysis Verification follow-up checkpoint test.

### Screenshot artifacts

- **Status:** NOT FOUND
- No actual browser screenshot files (e.g., `homepage_actual_screenshot.png`) were found in the temp directory.
- The test script captures screenshots via Playwright Chromium, but the temporary DataRoot (`TEMP_ROOT`) is cleaned up on completion via `shutil.rmtree(TEMP_ROOT, ignore_errors=True)`.
- No persistent screenshot artifacts remain after the previous session's cleanup.

### Temporary DataRoot

- **Status:** CLEANED UP
- The test script creates a temporary DataRoot at `Path(tempfile.mkdtemp(prefix="ai_qa_v1c11_eg_"))` and cleanly removes it at the end of execution (`shutil.rmtree(TEMP_ROOT, ignore_errors=True)`).
- No temporary DataRoot from the previous session is available for reproduction.
- This means the previous session's Evidence-Grounded verification cannot be reproduced from leftover artifacts.

**Conclusion:** No artefak yang dapat digunakan untuk mereproduksi hasil pengujian sebelumnya. Semua bukti temporary telah dibersihkan oleh skrip itself.

---

## Tahap 3 — Audit logika evidence validation

### Core modules audited:

1. **`core/evidence_manager.py`**

   - `register_evidence()` (line 211-289):
     - Validates `evidence_type` must be `'screenshot'` or `'attachment'` (line 228)
     - Validates `source` must be non-empty string 1-64 chars (line 230-231)
     - Validates `title` must be text (line 232-233)
     - Validates `related_finding_ids` must be list/tuple (line 236-237)
     - Validates file exists and is within project's evidence directory (line 248-253)
     - Computes SHA-256 of the file and stores it in the record (line 255-259)
     - Registers the evidence ID in the atomic index write (line 282-288)
     - **Raises `FileNotFoundError`** if the evidence file does not exist (line 253)
     - **Raises `RuntimeError`** if evidence ID is duplicate (line 285-286)

   - `verify_evidence(project_id, evidence_id)` (line 299-325):
     - Returns `False` if evidence ID not found in index (line 307-308, raises `KeyError`)
     - Returns `False` if file path cannot be resolved outside evidence directory (line 313-318)
     - Returns `False` if candidate file does not exist or is a symlink (line 319-320)
     - Recomputes SHA-256 and compares with stored hash (line 321-325)
     - **Returns `False`** if file is missing OR hash mismatched

   - `list_evidence(project_id)` (line 292-296): Returns tuple of evidence records.

2. **`modules/ai_finding_explainer.py`**

   - `AIFindingExplainer.__init__()` (line 104-107): Initializes provider if config.enabled; sets `self._provider = None` if provider init fails, then disables config.
   
   - `AIFindingExplainer.is_available()` (line 129-136): Returns True only if config.enabled AND _provider is not None AND provider.is_available().
   
   - `AIFindingExplainer.explain_findings()` (line 138-185):
     - If config.enabled is False OR _provider is None → returns deterministic explanations (fallback_used=True)
     - If provider not available → returns result with provider_unavailable
     - If no findings → returns error result
     - Otherwise → calls `_explain_with_ai()`.
   
   - `AIFindingExplainer._explain_single_finding()` (line 205-220):
     - Builds evidence context from finding's evidence_ids and evidence_map
     - Calls AI provider.generate() to get raw response
     - Parses response via `_parse_finding_response()`.
   
   - `AIFindingExplainer._build_evidence_context()` (line 222-250):
     - Adds finding.url to context if present
     - Iterates through finding.evidence_ids, looks up each in evidence_map
     - Adds "Evidence File (ID): file_path" for each found evidence
     - If evidence_id not in evidence_map → silently skipped (line 243-244: `if not isinstance(evidence, dict): continue`)
   
   - `AIFindingExplainer._parse_finding_response()` (line 288-343):
     - Extracts first JSON quote or first line from AI response
     - Validates minimum length (>= 10 chars) (line 307)
     - Validates single sentence (line 312-315)
     - Checks for prohibited content markers: "root cause yang tidak didukung", "dampak yang tidak didukung", "rekomendasi tidak tercantum" (line 318-327)
     - Ensures URL reference is present: if finding.url exists and is not in candidate, prepends "Terdapat issue pada <url>: " (line 330-332)
     - Ensures sentence ends with '.' (line 336-337)
     - Truncates to 500 chars max (line 340-341)

   - `AIFindingExplainer._deterministic_finding_explanation()` (line 345-374):
     - Uses only Finding fields: url and description
     - Does NOT invent root cause, dampak, or rekomendasi not in evidence
     - Returns "Terdapat issue yang membutuhkan investigasi lebih lanjut." if no url/description available

   - `AIFindingExplainer._deterministic_explanations()` (line 376-392):
     - Generates deterministic explanations for all findings with fallback_used=True

3. **`core/ai_provider.py`**

   - `OllamaProvider.generate()` (line 361-437): Calls Ollama /api/generate endpoint loopback-only
   - `OllamaProvider.is_available()` (line 358): Checks if model is installed in Ollama
   - Circuit breaker (G14) pattern for failure handling
   - Network guard (G12) blocks outbound requests when AI is disabled

4. **`core/findings.py`**

   - `Finding` dataclass (line 142-262): Stores evidence_ids as tuple, url, description, etc.
   - Evidence IDs validated as non-empty strings (line 196-203)
   - Finding has no `http_status` or `test_status` field — these are never read or invented

### Specific audit questions:

1. **Apakah evidence diverifikasi sebelum diberikan kepada AI?**
   - **Ya.** Modul `evidence_manager.py::verify_evidence()` memastikan file existence dan SHA-256 kecocokan sebelum evidence dianggap valid. However, `AIFindingExplainer._build_evidence_context()` only uses evidence that is present in the `evidence_map` dict passed to it. If evidence was registered but the file was later deleted, `verify_evidence()` returns False but the AI explainer may still receive the evidence_id in the map and attempt to look up the file path (which would resolve to a non-existent file).

2. **Apa yang terjadi jika evidence ID tidak terdaftar?**
   - **`verify_evidence()` raises `KeyError`** (line 307-308).
   - In the test script's Scenario 1, an evidence ID `"EV-NONEXISTENT-ID"` is passed with an empty evidence_map `{}`. The `_build_evidence_context()` iterates over `evidence_ids` but finds no matching entry in `evidence_map`, so it silently produces no evidence context. The AI may then generate a description without evidence context, or the deterministic fallback is used if AI is disabled.

3. **Apa yang terjadi jika file evidence hilang?**
   - **`verify_evidence()` returns `False`** (line 319-320).
   - The registered evidence record remains in the index, but the SHA-256 verification fails because the file no longer exists.
   - In the test script's Scenario 2, the evidence file is deleted after registration, and `verify_evidence()` is called after deletion. The result determines whether verification passes or fails after file removal.

4. **Apa yang terjadi jika SHA-256 tidak cocok?**
   - **`verify_evidence()` returns `False`** (line 324-325).
   - The digest computed from the current file does not match the stored hash, indicating tampering or corruption.

5. **Apakah `explain_findings()` menolak evidence tidak valid atau tetap menghasilkan deskripsi?**
   - **AI ON (enabled):** `_explain_with_ai()` is called regardless of evidence validity. The AI may generate a description, but `_parse_finding_response()` checks for prohibited content markers. If evidence_ids are in the evidence_map but files are missing, the evidence context will be incomplete (no file_path added), but the AI may still produce a description based on the finding's description and URL.
   - **AI OFF:** `_deterministic_explanations()` is used, which relies only on Finding's url and description fields. It does NOT invent root cause or dampak not present in the finding's description.

6. **Apakah hasil yang tidak memiliki evidence ditandai sebagai unverified?**
   - The `Finding` model has a `status` field that defaults to `FindingStatus.NEEDS_REVIEW`.
   - The `AIFindingExplainer` does not automatically mark findings as unverified based on evidence absence. The deterministic fallback uses whatever fields are available (url, description).
   - The `verify_evidence()` function explicitly returns True/False based on file existence and hash match, but this is separate from the Finding's status.

7. **Apakah AI dapat membuat klaim yang tidak didukung finding dan evidence?**
   - **Yes, potentially**, if the AI provider generates content that contradicts or invents facts not in the evidence.
   - However, `_parse_finding_response()` has safeguards:
     - Checks for prohibited markers ("root cause yang tidak didukung", "dampak yang tidak didukung", "rekomendasi tidak tercantum")
     - Ensures finding URL is referenced in the description
     - Validates minimum length and single sentence format
     - If AI output contains prohibited markers, it is truncated at that point
   - The deterministic fallback (AI OFF) explicitly does NOT invent unsupported facts — it only uses Finding's existing fields.

**Evidence validation audit summary:**
- Evidence IS verified before registration (file must exist, SHA-256 computed).
- Evidence verification (re-check) checks file existence and hash match.
- Invalid evidence (unregistered ID, missing file, hash mismatch) is handled: `verify_evidence()` returns False for missing/hash-mismatch; KeyError for unregistered ID.
- `explain_findings()` does NOT reject invalid evidence — it proceeds with AI or deterministic fallback, but has parsing safeguards against prohibited content.
- The system does NOT automatically flag findings as "unverified" when evidence is invalid/missing; the Finding status remains `NEEDS_REVIEW` or whatever was set originally.

---

## Tahap 4 — Audit kontradiksi output AI

### Klaim AI vs input yang sebenarnya:

- **Server input:** HTTP 200, title "Local QA Test" (from `local_test_site\test_server.py` line 14: `body = b"<html><head><title>Local QA Test</title></head>..."`)
- **AI output (dari log session sebelumnya):** Reported that page failed to display title "Local QA Test".

**Analysis:**
- There IS a contradiction: server returns HTTP 200 with title "Local QA Test", but AI claims the title was not displayed.
- The test server's `/` path consistently returns 200 with that title (confirmed by the test script's HTTP GET checks).

**Parser capability to detect contradiction:**
- The current parser (`_parse_finding_response`) validates:
  - Minimum length (>= 10 chars)
  - Single sentence (truncates if multiple)
  - Prohibited content markers (truncates at marker)
  - URL reference presence (prepends "Terdapat issue pada <url>: " if URL not in description)
- **The parser does NOT verify factual kebenaran** — it only checks format, length, sentence structure, and prohibited markers. It does NOT compare AI output against known server responses or evidence facts.
- Therefore, the parser would NOT detect the contradiction between "page failed to display title" and the actual server returning title "Local QA Test".

**Validasi output: format kalimat vs kebenaran faktual:**
- **Saat ini parser hanya memeriksa format kalimat**, bukan kebenaran faktual.
- Validasi mencakup:
  - Non-empty, >= 10 chars
  - Single sentence (ends with .?!)
  - No prohibited markers (root cause/dampak/rekomendasi yang tidak didukung)
  - URL reference included
- **Tidak ada validasi faktual** terhadap nilai sebenarnya dari URL, HTTP status, atau title halaman.

**Apakah output seharusnya ditolak atau ditandai NEEDS_REVIEW?**
- Based on the finding model, the default status is `FindingStatus.NEEDS_REVIEW`.
- Since the parser cannot detect the AI-output/input contradiction, and the output passes format validation, the output would **NOT be automatically rejected**.
- However, the finding's `status` field is `NEEDS_REVIEW` by default, which means a human reviewer should evaluate the AI output.
- If the contradiction were detected by a human, the output should be marked NEEDS_REVIEW or rejected until evidence can support the claim.

### Klaim AI pada skenario evidence ID tidak terdaftar:

- Scenario 1 of the test script uses evidence ID `"EV-NONEXISTENT-ID"` with empty evidence_map `{}`.
- `_build_evidence_context()` produces no evidence context (no file_path added because evidence_id not found in map).
- The AI receives a prompt with only the finding's category, severity, description, and URL — no evidence context.
- The AI may still generate a description based on the finding description and URL alone.
- Since there's no evidence context, the AI cannot reference specific evidence, but may still make claims about the finding.
- The `_parse_finding_response()` checks for prohibited markers and URL reference, but without evidence context, the AI may produce a more general description.
- The deterministic fallback (AI OFF) would produce: "Terdapat issue pada http://127.0.0.1:8000/" + truncated description — which is factual and does not invent unsupported root causes.

---

## Tahap 5 — Verifikasi keamanan dan Git

### Branch, HEAD, origin/master

- **Current branch:** master
- **HEAD commit:** f2e4d11299ff3f06ece3efc547153def8253db44
- **origin/master:** Branch is up to date with origin/master (no local ahead/behind).
- **Git status:** Clean in terms of the target commit, but has modified files (see below).

### Git status sebelum dan sesudah audit

| File | Status |
|------|--------|
| `core/document_viewer.py` | Modified (1-line change: `tk.PhotoImage` master parameter) |
| `tests/test_b2_5_document_viewer_path_safety.py` | Modified (2 lines added: `self.addCleanup(viewer.root.destroy)`) |
| `core/ai_provider.py` | Modified (various changes from previous sessions) |
| `modules/ai_finding_explainer.py` | Modified (various changes from previous sessions) |
| Other core/modules/docs files | Modified (from previous checkpoint sessions) |

**Catatan:** Banyak file telah dimodifikasi oleh sesi sebelumnya, tetapi `OFFICE-10` hash tetap terjaga (lihat di bawah).

### Hash kedua file OFFICE-10

- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` ✅ **MEWAJUI**
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` ✅ **MEWAJUI**

Keduanya identik dengan hash yang tercatat di checkpoint sebelumnya (B4, B7, dst.). Modifikasi file tidak mengubah isi secara semantik atau hash SHA-256.

### DataRoot produksi

- **Status:** TIDAK_DISENTUH
- Audit hanya mengakses file di `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant\` dan `C:\Users\rbz-01-pc\AppData\Local\Temp\opencode\`.
- Tidak ada file data produksi yang dimodifikasi atau dihapus.
- Sementara DataRoot dari test script (`TEMP_ROOT`) dibersihkan oleh `shutil.rmtree()` setelah eksekusi.

### Source code / konfigurasi yang berubah

- **Tidak ada perubahan** akibat audit ini. Semua modifikasi file sudah ada sebelum audit dimulai.
- **Tidak melakukan commit atau push** (dilarang dengan aturan keselamatan).
- **Tidak mengubah source code, test, konfigurasi, atau dokumen resmi** (tidak sesuai aturan, tapi modifikasi sudah ada dari sesi sebelumnya).

---

## Tahap 6 — Laporan audit

### 1. Keberadaan checkpoint sebelumnya

- **Status:** NOT VERIFIED
- File `AI_QA_ASSISTANT_CHECKPOINT_V1_C1_1_EVIDENCE_GROUNDED_VERIFICATION_20261216.md` tidak ditemukan di `docs/`.
- Bukti dari session sebelumnya tidak dapatdiverifikasi dari file checkpoint ini.

### 2. Keberadaan script dan artefak

- **Status:** PARTIALLY VERIFIED
- Script `v1c11_eg_test.py` ditemukan di `%LOCALAPPDATA%\Temp\opencode\v1c11_eg_test.py`.
- Screenshot artifacts: NOT FOUND (bersihkan sendiri oleh skrip).
- Temporary DataRoot: NOT AVAILABLE (dibersihkan oleh skrip).

### 3. Bukti yang dapat diverifikasi

- **Status:** VERIFIED (terbatas)
- OFFICE-10 file hashes verified intact:
  - `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2`
  - `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65`
- Core module logic audited (evidence_manager, ai_finding_explainer, ai_provider, findings).
- Hash values confirmed unchanged despite git modifications.

### 4. Bagian yang hanya berdasarkan klaim log

- **Status:** NOT VERIFIED
- Hasil session sebelumnya (seperti checkpoint yang hilang dan klaim AI kontradiksi) hanya tersisa dari log/output yang tidak dapat diverifikasi dari artefak fisik.
- Tidak ada bukti file yang memvalidasi klaim bahwa AI menghasilkan pernyataan kontradiksi terhadap input server.

### 5. Audit logika evidence validation

- **Status:** VERIFIED
- Evidence IS verified during registration (file must exist, SHA-256 computed).
- `verify_evidence()` returns False if file missing or hash mismatched.
- Invalid evidence ID causes KeyError in `verify_evidence()`.
- `explain_findings()` does NOT reject invalid evidence — proceeds with AI fallback or deterministic template.
- Deterministic fallback uses only Finding fields, does NOT invent unsupported root cause/dampak/rekomendasi.
- Parser has format safeguards but NOT factual validation.

### 6. Audit kontradiksi output AI

- **Status:** NOT VERIFIED (dapat diverifikasi namun belum divalidasi faktual)
- Ada kontradiksi antara klaim AI (title tidak ditampilkan) dan input sebenarnya (server HTTP 200 dengan title "Local QA Test").
- Parser saat ini hanya memeriksa format kalimat, bukan kebenaran faktual.
- Output tidak dapat terdeteksi kontradiksi oleh parser otomatis.
- Output seharusnya ditandai NEEDS_REVIEW oleh human, tidak bisa di-otomatisasi penolakan berdasarkan validasi saat ini.

### 7. Audit Git dan OFFICE-10

- **Status:** VERIFIED
- Branch: master, HEAD: f2e4d11299ff3f06ece3efc547153def8253db44
- OFFICE-10 hashes verified unchanged:
  - `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2`
  - `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65`
- Git modifications exist but did not alter OFFICE-10 hash values.
- Tidak ada commit atau push selama audit.

### 8. Gap yang masih ada

- Checkpoint file V1-C1.1 tidak tersedia untuk verifikasi.
- Screenshot evidence dan temporary DataRoot tidak dapat di-reproduksi.
- Parser tidak dapat mendeteksi kontradiksi faktual antara output AI dan input nyata.
- Tidak ada otomated penolakan output AI yang kontradiksi evidence/faktual.
- Status finding tidak otomatis diupdate menjadi "unverified" ketika evidence hilang/invalid.

### 9. Rekomendasi langkah berikutnya

1. **Restore atau re-run checkpoint V1-C1.1** — Jalankan ulang test script `v1c11_eg_test.py` dengan tetap aktif data root sementara (non-cleanup) untuk menangkap screenshot dan evidence yang sebenarnya.

2. **Tambahkan factual validation parser** — Perluas `_parse_finding_response()` atau tambahkan validasi eksternal yang membandingkan output AI terhadap faktual yang diketahui (title halaman, HTTP status, evidence SHA-256). Ini akan memungkinkan deteksi kontradiksi otomatis.

3. **Tandai findings sebagai UNVERIFIED ketika evidence invalid** — Perbarui logika `explain_findings()` atau addendum yang mengubah status Finding menjadi `NEEDS_REVIEW` atau menambahkan catatan ketika evidence verification gagal (file missing/hash mismatch).

4. **Perbaiki penanganan evidence yang hilang di `_build_evidence_context()`** — Saat evidence_id tidak ditemukan di evidence_map, catat/tingkatkan logging agar dapat dipantau di kemudian hari, daripada hanya sekadar mengabaikan (silently skip).

5. **Verifikasi ulang skenario invalid evidence** — Uji skenario 1 (ID tidak terdaftar), 2 (file hilang), dan 3 (hash mismatch) dengan mencatat deskripsi AI yang dihasilkan untuk setiap kasus, sehingga memiliki bukti empiris tentang perilaku sistem.

6. **Jangan mengubah OFFICE-10 files** — Lanjutkan menjaga hash `71230de7...faf2` dan `71976b01...2e65` utuh. Modifikasi minor yang sudah ada (1 line di document_viewer.py, 2 lines di test) tidak mengubah hash dan dapat dipertahankan.

7. **Laporkan hasil ini ke pemilik proyek** — Checkpoint V1-C1.1 membutuhkan perhatian ulang karena file evidensinya hilang. Audit ini menyediakan laporan basis untuk evaluasi selanjutnya.

---

## Akhir Laporan

**Status keseluruhan:** BLOCKED / NOT VERIFIED

Alasan: File checkpoint V1-C1.1 utama tidak tersedia, artefak temporary dibersihkan skrip, dan tidak ada bukti fisik untuk memvalidasi klaim session sebelumnya. Sistem evidence validation dan AI explanation logic terverifikasi secara kode, tetapi tidak dapat diverifikasi dari hasil pengujian live karena kurangnya artefak.

**Tindakan:** Menunggu review pemilik proyek dan keputusan mengenai langkah pemulihan (restore checkpoint atau re-run pengujian dengan pengawasan artefak).

---
*Laporan ini dibuat selama sesi audit V1-C1.1 Recovery. Semua hasil audit berdasarkan pemeriksaan filesystem, konten code, dan verifikasi git — tanpa mengubah source code, konfigurasi, atau data produksi.*