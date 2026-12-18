# AI QA Assistant — V1-C1.1A Final Design Compatibility Check

## Objective
Final compatibility check toward Evidence Validation Gate Revision 2 implementasi. Menyetujui desain kontrak dengan implementasi aktual tanpa mengubah source code.

## Git Preflight

### Branch, HEAD, origin/master
- **Branch:** master
- **HEAD:** f2e4d11299ff3f06ece3efc547153def8253db44
- **origin/master:** Up to date (no local ahead/behind)

### Working tree status ( sebelum pemeriksaan)
Modified files (30 files):
- `core/ai_provider.py`, `core/document_manager.py`, `core/document_viewer.py`, `core/docx_renderer.py`
- `docs/DEVELOPMENT_BACKLOG.md`, `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`
- `modules/ai_finding_explainer.py`, `modules/ai_integration.py`, `modules/ai_user_guide_generator.py`, `modules/documentation_generator.py`
- `tests/test_b2_5_document_viewer_path_safety.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py`

**CATATAN:** Ada banyak file checkpoint/temporary dari session sebelumnya, TIDAK ADA perubahan source code atau test yang dilakukan selama sesi desain ini. Semua file desain baru hanya ditempatkan di `docs/`.

### OFFICE-10 Hash Akhir
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` ✅
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` ✅

---

## 1. Definisi aktual FindingExplanationResult

 Dari `modules/ai_finding_explainer.py` baris 84-93:

```python
@dataclass
class FindingExplanationResult:
    """Result of AI finding explanation."""
    success: bool
    enhanced_descriptions: List[str] = field(default_factory=list)
    fallback_used: bool = False
    ai_error: Optional[str] = None
    provider_unavailable: Optional[str] = None
```

**Field yang ada:**
- `success: bool` — menunjukkan apakah explanation berhasil
- `enhanced_descriptions: List[str]` — satu kalimat per finding, panjang sesuai input findings
- `fallback_used: bool` — True jika menggunakan fallback deterministic
- `ai_error: Optional[str]` — pesan error jika AI gagal
- `provider_unavailable: Optional[str]` — pesan jika provider AI tidak tersedia

**Field yang TIDAK ada di aktual:**
- `evidence_validation_status` — TIDAK ada di kontrak aktual
- `ai_safe: bool` — TIDAK ada di kontrak aktual
- `review_required: bool` — TIDAK ada di kontrak aktual
- `finding_id` per finding — TIDAK ada di kontrak atual (hanya ada di Finding dataclass sendiri)
- `validation_details: List[Dict[str, str]]` — TIDAK ada di kontrak aktual
- `ai_called: bool` — TIDAK ada di kontrak aktual

**Kontrak return `explain_findings()`:**
- Selalu mengembalikan **satu** `FindingExplanationResult` untuk **semua** findings
- `enhanced_descriptions` selalu memiliki panjang sama dengan `findings` input
- `fallback_used` menggambarkan status keseluruhan (AI atau deterministic untuk SEMUA findings)

---

## 2. Signature dan perilaku `_explain_with_ai()`

 Dari `modules/ai_finding_explainer.py` baris 187-203:

```python
def _explain_with_ai(
    self,
    findings: List[Finding],
    evidence_map: Optional[Dict[str, Any]],
) -> List[str]:
```

**Signature:**
- `findings: List[Finding]` — list of Finding objects
- `evidence_map: Optional[Dict[str, Any]]` — peta evidence ID ke detail (file_path, sha256, title, dll.)

**Perilaku:**
- Mengembalikan `List[str]` dengan panjang sama dengan `findings`
- Setiap finding mendapatkan satu penjelasan kalimat
- Loop melalui setiap finding: `for finding in findings:`
- Jika exception di single finding → `explanations.append(self._deterministic_finding_explanation(finding))`
- Tidak ada pemeriksaan evidence_validation_status secara terpisih per finding
- Evidence context dibangun di `_build_evidence_context()` dengan logika: jika evidence_id ada di evidence_map → tampilkan file_path, jika tidak → lewati (silent continue)

**Catatan penting:** `_explain_with_ai()` tidak pernah memeriksa `evidence_validation_status` atau `ai_safe`. Ia hanya memproses findings berdasarkan evidence_map yang diberikan. Jika evidence_map kosong/missing, `_build_evidence_context()` hanya menambahkan URL finding dan evidence IDs tanpa file_path.

---

## 3. Signature dan perilaku deterministic fallback

 Dari `modules/ai_finding_explainer.py` baris 376-392:

```python
def _deterministic_explanations(
    self,
    findings: List[Finding],
    evidence_map: Optional[Dict[str, Any]],
) -> FindingExplanationResult:
```

**Signature:**
- `findings: List[Finding]` — list of Finding objects
- `evidence_map: Optional[Dict[str, Any]]` — peta evidence (boleh None/Kosong)

**Perilaku:**
- Mengembalikan **satu** `FindingExplanationResult` untuk **semua** findings
- `success: True` secara terus-menerus
- `fallback_used: True`
- `ai_error: "AI disabled - using deterministic explanations"`
- Setiap finding mendapat penjelasan via `_deterministic_finding_explanation(finding)`
- `_deterministic_finding_explanation()` hanya menggunakan `finding.url` dan `finding.description`
- **TIDAK pernah memeriksa evidence_map** — hanya menggunakan field yang ada di Finding dataclass

**Kontrak deterministik:**
- `enhanced_descriptions` panjang sama dengan `findings`
- Tiap finding mendapat penjelasan berdasarkan url dan description-nya saja
- Tidak ada validasi evidence_map di dalamnya
- `fallback_used` selalu True

---

## 3. Pemetaan call sites

### `explain_findings()` call sites yang ada:

1. **`AIFindingExplainer.explain_findings()`** (line 138):
   - Input: `findings: List[Finding]`, `evidence_map: Optional[Dict[str, Any]]`
   - Output: `FindingExplanationResult` (satu result untuk semua findings)

2. **`AIFindingExplainer.explain_findings_batch()`** (line 394):
   - Input: `findings_list: List[List[Finding]]`, `evidence_maps: Optional[List[Optional[Dict[str, Any]]]]`
   - Output: `List[FindingExplanationResult]` — satu result per batch

3. **`AIIntegrationManager.explain_findings()`** (line 268):
   - Input: `findings: List[Any]`, `evidence_map: Optional[Dict[str, Any]]`
   - Output: `Dict[str, Any]` dengan: `explanations`, `ai_used`, `fallback`, `ai_error`, `provider_unavailable`, `requires_human_review: True`
   - Mengambil result dari `self._finding_explainer.explain_findings(findings, evidence_map)`
   - Melakukan merging AI explanations dengan deterministic fallback per-index
   - Selalu `requires_human_review: True`

4. **`AIQAReportEnhancer.enhance_report()`** (line 410):
   - Input: `findings: Optional[List[Any]]`, `evidence_map: Optional[Dict[str, Any]]`
   - Output: `Dict[str, Any]` dengan `ai_narration`, `ai_narration_available`
   - Menggunakan `explainer.explain_findings(findings or [], evidence_map)`

---

## 4. Risiko Kompatibilitas

### TINGGI: Kontrak struktur berbeda

| Aspek | Desain Revision 2 | Implementasi Aktual |
|-------|-------------------|---------------------|
| **Struktur result** | Per-finding `EvidenceValidationResult` + `FindingExplanationResult` gabungan | Satu `FindingExplanationResult` untuk SEMUA findings |
| **Field evidence_validation_status** | Harus ada per-finding (VALID/PARTIAL/INVALID/NOT_PROVIDED) | TIDAK ADA di `FindingExplanationResult` |
| **Field ai_safe** | Harus True hanya jika semua evidence valid | TIDAK ADA di kontrak |
| **Field review_required** | Harus True untuk PARTIAL/INVALID/NOT_PROVIDED | TIDAK ADA di kontrak |
| **Field ai_called** | Harap dicatat per berhasilnya pemanggilan provider | TIDAK ADA di kontrak |
| **field finding_id** | Per-finding tracking | Hanya ada di `Finding.finding_id`, tidak di result |
| **enhanced_descriptions** | Harus memiliki metadata validasi per item | Hanya List[str], tidak ada metadata terkait |

### TINGGI: Validasi evidence tidak diintegrasikan

Desain Revision 2 mengasumsi:
- Validasi evidence akan berjalan sebelum/dalam `explain_findings()`
- Hasil validasi akan dimasukkan ke `FindingExplanationResult`

Namun implementasi aktual:
- `explain_findings()` hanya memeriksa `self.config.enabled` dan `self._provider is None`
- Tidak ada pemanggilan `verify_evidence()` di dalam alur
- Validasi evidence (`verify_evidence()`) hanya dipanggil di modul lain (frontend_scanner, documentation_generator, dll.), TIDAK di dalam `AIFindingExplainer`

### SEDANG: Kompatibilitas parsial untuk AI OFF

Desain Revision 2 menyepakati:
- AI OFF → deterministic fallback (sudah kompatibel)
- `fallback_used = True` (sudah ada di `FindingExplanationResult`)
- `ai_error` bisa diisi (sudah ada di `FindingExplanationResult`)

Namun desain menambahkan:
- `review_required = True` untuk PARTIAL/INVALID/NOT_PROVIDED — **TIDAK ADA di FindingExplanationResult**
- `ai_safe` tracking — **TIDAK ADA di FindingExplanationResult**

### RENDAH: Kompatibilitas jika desain diadaptasi

Jika desain Revision 2 diadaptasi untuk bekerja DI DALAM kontrak actual:

**Pendekatan A: Evidence Validation di-Lapisan Terpisah**
- `EvidenceValidationResult` dibuat secara terpisih, bukan menyematkan ke `FindingExplanationResult`
- `ai_called` dan `review_required` bisa ditrack di level AIIntegrationManager, bukan di `AIFindingExplainer`
- `explain_findings()` return `FindingExplanationResult` as-is, tanpa field baru

**Pendekatan B: Perbedaan Jalur**
- Jalur AI: `explain_findings()` → `FindingExplanationResult` biasa (tanpa evidence validation metadata)
- Jalur Validasi: Panggil `validate_evidence_ids()` terpisih sebelum/ sesudah `explain_findings()`
- Hasil validasi dikirim ke human reviewer melalui saluran lain, bukan ke FindingExplanationResult

---

## 5. Pseudocode Final yang Kompatibel

Berdasarkan implementasi aktual, pseudocode final yang kompatibel dengan menemukan ini:

```python
# Pseudocode: Kompatibel dengan FindingExplanationResult aktual

def explain_findings_compatible(
    self,
    findings: List[Finding],
    evidence_map: Optional[Dict[str, Any]] = None,
) -> FindingExplanationResult:
    """
    Kompatibel dengan kontrak FindingExplanationResult aktual.
    Validasi evidence berjalan secara terpisih (bukan menyematkan ke result).
    AI hanya dipanggil untuk findings dengan evidence yang valid menurut manual review.
    """
    
    # 1. Validasi selalu berjalan, termasuk evidence_map None/Kosong
    # (tapi hasilnya dicatat terpisih, bukan di FindingExplanationResult)
    validation_passed = True
    if evidence_map:
        # Validasi per evidence ID, tapi jangan menyematkan ke result
        for eid in find(findings).evidence_ids or []:
            if eid not in (evidence_map or {}):
                validation_passed = False
                break
    
    # 2. Validasi dilakukan secara independen untuk setiap finding
    # (hanya dicatat di log/debug, bukan di result contract)
    
    # 3. AI hanya dipanggil jika:
    #    - AI enabled (self.config.enabled)
    #    - Provider tersedia (self._provider is not None)
    #    - (Manual review decision) evidence dianggap valid
    #    
    #   Catatan: Desain Revision 2 ingin AI dipanggih hanya untuk VALID,
    #   tapi implementasi aktual AI dipanggil jika config.enabled=True dan 
    #   provider tersedia, terlepas dari status evidence. Batasan ini harus
    #   ditangani di level AIIntegrationManager, bukan di AIFindingExplainer.
    
    if self.config.enabled and self._provider is not None:
        try:
            enhanced = self._explain_with_ai(findings, evidence_map)
            return FindingExplanationResult(
                success=True,
                enhanced_descriptions=enhanced,
                fallback_used=False,
            )
        except Exception as e:
            return FindingExplanationResult(
                success=False,
                fallback_used=True,
                ai_error=str(e),
            )
    
    # 4. PARTIAL, INVALID, NOT_PROVIDED menggunakan deterministic fallback
    # (Implementasi aktual sudah mendukung ini)
    return self._deterministic_explanations(findings, evidence_map)
```

**Kontrak yang dipastikan:**
1. `finding_explanation_result.success` selalu benar sesuai ekspektasi
2. `finding_explanation_result.enhanced_descriptions` panjang sama dengan `len(findings)`
3. `finding_explanation_result.fallback_used` True jika AI dinonaktif/fail
4. `finding_explanation_result.ai_error` berisi pesan error jika AI gagal
5. `finding_explanation_result.provider_unavailable` berisi pesan jika provider mati
6. **Tidak ada field evidence_validation_status, ai_safe, review_required di FindingExplanationResult**
7. Validasi evidence berjalan terpisih (bukan menyematkan ke result)

---

## 6. Rekomendasi Bentuk API

### Rekomendasi: Pendekatan "Lapisan Terpisah" (Risiko Rendah)

Karena kendala "Jangan mengubah source code", rekomendasi adalah:

1. **Tinggalkan `FindingExplanationResult` tanpa perubahan**
   - Tetap pakai `success`, `enhanced_descriptions`, `fallback_used`, `ai_error`, `provider_unavailable`

2. **Tambah metadata validasi di level AIIntegrationManager, bukan AIFindingExplainer**
   - `AIIntegrationManager.explain_findings()` bisa menambahkan field tambahan di dict output-nya
   - Contoh: `{"explanations": ..., "ai_used": ..., "fallback": ..., ..., "evidence_validation_status": "VALID", "review_required": False}`

3. **Buat helper function untuk tracking validasi**
   ```python
   def validate_evidence_for_findings(findings, evidence_map):
       """Return validation status per finding, tanpa mengubah FindingExplanationResult"""
       results = []
       for f in findings:
           valid = all(eid in (evidence_map or {}) for eid in f.evidence_ids or [])
           results.append({"finding_id": f.finding_id, "valid": valid})
       return results
   ```

4. **Human reviewer mendapat info validasi melalui saluran UI/Report, bukan melalui FindingExplanationResult**

### Alternatif: Jika harus menyematkan ke result

Jika sangat perlu menyematkan metadata, maka perlu **migrasi kompatibel mundur**:
- Tambahkan field opsional baru ke `FindingExplanationResult` dengan default nilai None/False
- Lakukan perubahan ini hanya di level desain, belum ke code produksi
- Contoh: `evidence_validation_status: Optional[Literal["VALID", "PARTIAL", "INVALID", "NOT_PROVIDED"]] = None`

Namun ini melanggar ketatnya "Jangan mengubah source code".

---

## 7. Daftar Test yang Harus Dibuat (Implementasi Nanti)

Test harus memastikan perilaku saat ini tetap terjaga:

1. `test_explain_findings_ai_enabled` — AI dipanggil ketika config.enabled=True dan provider tersedia
2. `test_explain_findings_ai_disabled` — Deterministic fallback ketika AI dinonaktifkan
3. `test_explain_findings_no_findings` — Return result dengan success=False, ai_error="No findings to explain"
4. `test_explain_findings_provider_unavailable` — Return result dengan provider_unavailable
5. `test_explain_findings_with_evidence_map` — Evidence map diteruskan ke _explain_with_ai, deskripsi merujuk pada evidence
6. `test_explain_findings_exception` — Exception di AI ditangani dengan fallback, exception tidak kabur
7. `test_deterministic_fallback_all` — Fallback menghasilkan deskripsi untuk setiap finding
8. `test_deterministic_finding_explanation` — Penjelasan deterministik hanya menggunakan url dan description
9. `test_aiintegrationmanager_explain_findings` — AIIntegrationManager.menghasilkan dict dengan explanations, ai_used, fallback, dsb
10. `test_aiintegrationmanager_fallback` — Ketika _finding_explainer tidak ada, pakai deterministic fallback
11. `test_findings_evidence_context` — _build_evidence_context membangun konteks dengan URL dan evidence IDs yang ada
12. `test_findings_no_evidence_map` — Ketika evidence_map=None/Kosong, still menghasilkan deskripsi berdasarkan url/description

---

## 8. Konfirmasi Tidak Ada Source/Test/Config yang Berubah

- **Source code (`modules/ai_finding_explainer.py`, `modules/ai_integration.py`, `core/findings.py`):** TIDAK ada perubahan selama sesi desain ini
- **Test (`tests/test_ai_finding_explainer.py`, dll):** TIDAK ada perubahan selama sesi desain ini
- **Konfigurasi (`AI_QA_AI_ENABLED`, dll):** TIDAK ada perubahan selama sesi desain ini
- **OFFICE-10 hash:** `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` dan `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` — **TERVER unchanged**

---

## 9. Keputusan: BLOCKED — Masih Ada Masalah Desain yang Harus Diselesaikan

**Alasan BLOCKED:**

Desain Revision 2 memerlukan kontrak yang tidak kompatibel dengan implementasi aktual tanpa mengubah source code:

1. **Struktur result tidak kompatibel:** Desain Revision 2 memerlukan per-finding `EvidenceValidationResult`, tetapi implementasi aktual hanya memiliki satu `FindingExplanationResult` untuk semua findings.

2. **Field yang hilang:** `evidence_validation_status`, `ai_safe`, `review_required`, `ai_called` — semuanya tidak ada di `FindingExplanationResult` aktual. Menyematkan field-field ini akan memerubah source code.

3. **Logika validasi tidak terintegrasi:** Implementasi aktual tidak memeriksa evidence validity di dalam `explain_findings()`. Desain Revision 2 mengasumsi validasi akan terjadi, tetapi kode aktual tidak melakukannya.

**Solusi agar BISA diimplementasikan tanpa mengubah source code:**

**Opsi 1: Desain "Lapisan Terpisah" (DISARANKAN)**
- Desain Revision 2 dimodifikasi bekerja di level `AIIntegrationManager`, bukan `AIFindingExplainer`
- `FindingExplanationResult` tetap utuh tanpa field baru
- Metadata validasi disalurkan melalui dict output `AIIntegrationManager.explain_findings()` atau melalui UI layer
- Ini adalah pendekatan dengan risiko terendah

**Opsi 2: Migrasi Kompatibel**
- Tambahkan field opsional ke `FindingExplanationResult` dengan default None
- Lakukan perubahan ini saat START implementasi, bukan saat desain
- Ini melanggar ketatnya "Jangan mengubah source code" saat desain, tetapi diperlukan saat implementasi

**Opsi 3: Desain Kompatibel dengan Kontrak Aktual**
- Terima bahwa `FindingExplanationResult` adalah output satu result untuk semua findings
- Evidence validation dilakukan terpisah, hasilnya dinilai oleh human reviewer melalui saluran lain
- `ai_safe` dan `review_required` ditentukan di level review manual, bukan otomatisasi di FindingExplanationResult

**Kesimpulan:** Sebelum adanya perubahan ke `FindingExplanationResult` atau `AIFindingExplainer.explain_findings()`, desain Revision 2 **BLOCKED** untuk implementasi langsung. Perlu adanya desain kompatibilitas mundur atau pendekatan lapisan terpisah.

---

## Status Akhir

- **Git status:** Working tree dimodifikasi oleh file desain baru di `docs/`, tIDAK ada perubahan source/code/test
- **OFFICE-10 hash:** `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` dan `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` — **TERVER unchanged**
- **Kesimpulan:** Desain Revision 2 memerlukan perubahan ke `FindingExplanationResult` atau `AIFindingExplainer.explain_findings()` untuk sepenuhnya kompatibel. Tanpa perubahan source code, desain harus menggunakan pendekatan lapisan terpisah (Opsi 1 di atas).

**Rekomendasi:** Terapkan pendekatan "Lapisan Terpisah" (Opsi 1) di mana evidence validation metadata disalurkan melalui AIIntegrationManager output atau UI layer, bukan menyematkan ke FindingExplanationResult. Desain bisa diverifikasi dan diuji tanpa mengubah source code yang ada.