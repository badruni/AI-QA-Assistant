# AI QA Assistant — V1-C1.1A Architecture Revision 3.1 — Final Orchestration Correction

## Role
Senior Python Engineer, QA Automation Architect, and Application Security Reviewer

## Project
AI QA Assistant

Repository:
`C:\Users\rbz-01-pc\Projects\AI-QA-Assistant`

Branch:
`master`

Last known HEAD:
`f2e4d11299ff3f06ece3efc547153def8253db44`

Report Date: 2026-12-16

---

## Git Preflight

### Branch, HEAD, origin/master
- **Current branch:** master
- **HEAD commit:** f2e4d11299ff3f06ece3efc547153def8253db44
- **origin/master status:** Up to date (no local ahead/behind)

### Git status sebelum pekerjaan
Modified files (16 tracked files):
- `core/ai_provider.py`, `core/document_manager.py`, `core/document_viewer.py`, `core/docx_renderer.py`
- `docs/DEVELOPMENT_BACKLOG.md`, `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`
- `modules/ai_finding_explainer.py`, `modules/ai_integration.py`, `modules/ai_user_guide_generator.py`, `modules/documentation_generator.py`
- `tests/test_b2_5_document_viewer_path_safety.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py`

Untracked files: Many checkpoint artifacts from session sebelumnya, none are source code or configuration modifications made during this design session.

**Catatan:** Tidak ada perubahan source code, test, atau konfigurasi yang dilakukan selama desain ini. Semua perubahan working tree berasal dari session sebelumnya yang sudah ada.

### OFFICE-10 Hash Akhir (sebelum desain)
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` ✅ **MEWAJUI**
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` ✅ **MEWAJUI**

---

## 1. Pemeriksaan API Aktual

### AIFindingExplainer.explain_findings()

Dari `modules/ai_finding_explainer.py` baris 138-185:

```python
def explain_findings(
    self,
    findings: List[Finding],
    evidence_map: Optional[Dict[str, Any]] = None,
) -> FindingExplanationResult:
```

**Perilaku aktual:**
- Menerima `List[Finding]` dan `Optional[Dict[str, Any]]`
- Mengembalikan **satu** `FindingExplanationResult` untuk **semua** findings
- `enhanced_descriptions` adalah `List[str]` dengan panjang sama dengan `len(findings)`
- Jika `not self.config.enabled or self._provider is None`: langsung ke `_deterministic_explanations()`, `fallback_used=True`
- Jika provider tidak available: return result dengan `fallback_used=True`, `provider_unavailable="AI provider unreachable"`
- Jika exception di `_explain_with_ai()`: `fallback_used=True`, `ai_error=str(e)`
- Provider exception di dalam satu finding di `_explain_with_ai()` ditangkap dan diganti dengan deterministic fallback untuk finding tersebut, exception tidak kabur

### FindingExplanationResult

Dari `modules/ai_finding_explainer.py` baris 84-93:

```python
@dataclass
class FindingExplanationResult:
    success: bool
    enhanced_descriptions: List[str] = field(default_factory=list)
    fallback_used: bool = False
    ai_error: Optional[str] = None
    provider_unavailable: Optional[str] = None
```

**Field yang tersedia:**
- `success` — True jika AI berhasil menghasilkan semua deskripsi
- `enhanced_descriptions` — List[str], panjang sama dengan findings
- `fallback_used` — True jika menggunakan fallback (AI disabled, provider unavailable, atau exception)
- `ai_error` — Pesan error jika exception
- `provider_unavailable` — Pesan jika provider tidak tersedia

**KETERBATASAN:** Tidak ada field per-finding untuk menandai apakah provider benar-benar dipanggil untuk finding individu. `fallback_used` adalah status keseluruhan, tidak per finding.

### verify_evidence()

Dari `core/evidence_manager.py` baris 299-325:

```python
def verify_evidence(project_id, evidence_id, client_id=None) -> bool:
```

**Perilaku aktual:**
- Returns `False` jika evidence ID tidak ditemukan di index
- Returns `False` jika file path tidak dapat resolved (path traversal/out of bounds)
- Returns `False` jika candidate file tidak ada atau merupakan symlink
- Returns `False` jika SHA-256 tidak cocok dengan yang tersimpan di index
- Returns `True` jika semua pemeriksaan lulus
- Raises `KeyError("Evidence ID tidak ditemukan.")` jika evidence_id tidak ada di index

### AIIntegrationManager.explain_findings()

Dari `modules/ai_integration.py` baris 268-327:

```python
def explain_findings(
    self,
    findings: List[Any],
    evidence_map: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
```

**Return shape:**
```python
{
    "explanations": List[str],        # panjang sama dengan findings
    "ai_used": bool,
    "fallback": bool,
    "ai_error": Optional[str],
    "provider_unavailable": Optional[str],
    "requires_human_review": True,    # selalu
}
```

---

## 2. Koreksi Pemrosesan Evidence Per Finding

### Masalah Revision 3

Revision 3 membuat `filtered_evidence_maps` tetapi memanggil `AIFindingExplainer.explain_findings(valid_findings, None)` dengan `evidence_map=None`. Akibatnya:
- Evidence valid tidak benar-benar diteruskan ke AI
- AI tidak mengetahui file_path evidence untuk finding yang sedang diproses

### Pendekatan Paling Aman

Karena `AIFindingExplainer.explain_findings()` menerima **satu** `evidence_map` untuk **semua** findings dalam satu panggilan, dan kami memerlukan filtered evidence_map per finding, ada dua opsi:

**Opsi A: Panggil explainer sekali per finding (DISARANKAN)**

```python
for f in valid_findings:
    fid = f.finding_id
    filtered_em = {
        eid: evidence_map[eid] 
        for eid in validation_results[fid].valid_evidence_ids 
        if evidence_map and eid in evidence_map
    }
    result = explainer.explain_findings([f], filtered_em)
    if result.success and not result.fallback_used:
        ai_descriptions[fid] = result.enhanced_descriptions[0]
        validation_results[fid].ai_called = True
    else:
        # Fallback
        ai_descriptions[fid] = deterministic_desc[fid]
```

**Keuntungan Opsi A:**
- Hanya evidence milik finding yang sedang diproses yang dikirim
- Tidak ada cross-contamination evidence
- Exception pada satu finding tidak merusak finding lain (ditelangkap oleh AIFindingExplainer)
- Urutan dan finding_id preserved

**Kerugian Opsi A:**
- Lebih banyak panggilan ke explainer (satu per finding)

**Opsi B: Panggil explainer sekali untuk semua valid findings dengan evidence_map gabungan**

Tidak disarankan karena akan mencakup evidence dari semua finding dalam satu panggilan, yang berisiko cross-contamination.

**Keputusan:** Gunakan **Opsi A** — panggil `AIFindingExplainer.explain_findings([finding], filtered_evidence_map)` satu per satu untuk setiap finding VALID.

### Verifikasi Tidak Ada Evidence Cross-Contamination

- Setiap finding memiliki `evidence_ids` sendiri (tuple)
- `filtered_em` hanya berisi evidence_id yang valid untuk finding tersebut
- `evidence_map[eid]` hanya diakses jika `eid in validation_results[fid].valid_evidence_ids`
- Finding A tidak pernah melihat evidence_id milik finding B

---

## 3. Strategi ai_called dan Provider Error Handling

### Analisis Perilaku AIFindingExplainer

| Kondisi | success | fallback_used | ai_error | provider_unavailable | Artinya |
|---------|---------|---------------|----------|----------------------|---------|
| AI disabled / provider None | True | True | "AI disabled..." | None | Provider tidak pernah dipanggil |
| Provider unavailable | False | True | None | "AI provider unreachable" | Provider tidak pernah dipanggil |
| Exception pada satu finding | True/False | True | str(e) | None | Provider dipanggil untuk beberapa finding, gagal untuk yang lain |
| Semua berhasil | True | False | None | None | Provider dipanggil dan berhasil untuk semua finding |

### Keterbatasan Kontrak Aktual

`FindingExplanationResult` **tidak memiliki** field per-finding untuk `ai_called`. `fallback_used` adalah status keseluruhan untuk semua findings, tidak bisa membedakan:
- Provider dipanggil untuk finding A, gagal untuk finding B
- Provider tidak pernah dipanggil untuk finding A

### Desain Minimal untuk ai_called

Karena tidak dapat mengubah `FindingExplanationResult` (tidak diizinkan mengubah source code), `ai_called` harus ditrack di level `AIIntegrationManager`, bukan di `AIFindingExplainer`.

**Strategi:**
1. Sebelum memanggil explainer, set `ai_called=False` untuk semua finding
2. Setelah pemanggilan explainer berhasil per finding, set `ai_called=True` untuk finding tersebut
3. Jika provider exception terjadi untuk finding tertentu, set `ai_called=True` (provider memang sudah dipanggil, walaupun gagal) dan gunakan fallback untuk finding tersebut

**Beda penting:**
- `ai_called=False` = Provider tidak pernah dipanggil untuk finding ini (karena status invalid, atau AI disabled, atau provider unavailable sebelum pemanggilan)
- `ai_called=True` = Provider sudah dipanggil untuk finding ini (berhasil atau gagal)

### Provider Error Handling per Finding

Karena `AIFindingExplainer.explain_findings()` menerima `List[Finding]` dan mengembalikan satu result untuk semua findings, pemanggilan per finding (Opsi A) memungkinkan:

1. Panggil explainer untuk finding A saja → jika berhasil, `ai_called=True` untuk A
2. Panggil explainer untuk finding B saja → jika exception, `ai_called=True` untuk B (provider sudah dipanggil), gunakan fallback
3. Panggil explainer untuk finding C saja → jika berhasil, `ai_called=True` untuk C

**Pemisahan error:** Exception pada finding B tidak memengaruhi finding A dan C karena setiap finding dipanggil terpisah.

---

## 4. Kebijakan review_required

### Aturan Konsisten

| Evidence Status | AI Dipanggil? | review_required | Alasan |
|-----------------|---------------|-----------------|--------|
| VALID | Ya (jika AI enabled & provider tersedia) | Sesuai kebijakan human review yang berlaku | Evidence valid, AI dapat menghasilkan deskripsi |
| PARTIAL | Tidak | **True** | Beberapa evidence invalid, human harus menilai |
| INVALID | Tidak | **True** | Tidak ada evidence valid, human harus menilai |
| NOT_PROVIDED | Tidak | **True** | Tidak ada evidence ID, human harus menilai |

### AI OFF dengan Evidence VALID

- Evidence validation status tetap `VALID` (TIDAK diubah menjadi INVALID atau NOT_PROVIDED)
- AI tidak dipanggil (provider tidak dipanggil)
- Deterministic fallback digunakan
- `review_required` sesuai kebijakan human review yang berlaku untuk VALID (bisa True atau False)
- `ai_called=False`

### Pemisahan Tiga Konsep

1. **Evidence Validation Status:** VALID / PARTIAL / INVALID / NOT_PROVIDED — menandakan kualitas evidence
2. **AI Execution Status:** `ai_called=True/False` — menandakan apakah provider benar-benar dipanggil
3. **Human Review Requirement:** `review_required=True/False` — menandakan apakah human harus meninjau output

Ketiganya **tidak disamakan**. Sebuah finding dapat memiliki:
- `evidence_validation_status=VALID`, `ai_called=False` (AI OFF), `review_required=False` (kebijakan human review untuk VALID)
- `evidence_validation_status=PARTIAL`, `ai_called=False`, `review_required=True`

### Memastikan review_required Tidak Hilang

Saat menggabungkan hasil AI dan fallback:
- Setiap finding memiliki `EvidenceValidationResult` sendiri dengan `review_required` yang sudah ditetapkan
- Hasil penggabungan harus menyertakan `evidence_validation_metadata` per finding
- Tidak ada finding yang kehilangan `review_required` saat digabung

---

## 5. Pseudocode Final

```python
# Pseudocode untuk AIIntegrationManager.explain_findings() (Revision 3.1)
# Kompatibel dengan public API aktual

def explain_findings(
    self,
    findings: List[Any],
    evidence_map: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Orchestration layer dengan evidence validation gate.
    
    Backward-compatible: output shape sama dengan implementasi lama,
    dengan tambahan field 'evidence_validation_metadata'.
    
    AI hanya dipanggil untuk finding dengan evidence_validation_status == VALID.
    PARTIAL, INVALID, NOT_PROVIDED menggunakan deterministic fallback.
    """
    
    # ========================================================================
    # STEP 1: Validasi evidence per finding (selalu berjalan, meskipun evidence_map None/{})
    # ========================================================================
    validation_results: Dict[str, EvidenceValidationResult] = {}
    
    for finding in findings:
        fid = finding.finding_id
        evidence_ids = tuple(getattr(finding, 'evidence_ids', ()) or ())
        
        # NOT_PROVIDED jika tidak ada evidence_id
        if not evidence_ids:
            validation_results[fid] = EvidenceValidationResult(
                finding_id=fid,
                valid_evidence_ids=(),
                invalid_evidence_ids={},
                evidence_validation_status="NOT_PROVIDED",
                ai_safe=False,
                review_required=True,
                validation_details=[{"evidence_id": None, "reason": "no_evidence_provided"}],
                ai_called=False,
            )
            continue
        
        # Validasi setiap evidence_id secara independen
        valid_ids = []
        invalid_ids = {}
        details = []
        
        for eid in evidence_ids:
            # Cek apakah ada di evidence_map
            if evidence_map is None or eid not in evidence_map:
                invalid_ids[eid] = "not_registered"
                details.append({"evidence_id": eid, "reason": "not_registered"})
                continue
            
            # Cek verifikasi fisik (file exists, SHA-256, path safety, symlink)
            try:
                verified = verify_evidence(project_id, eid, client_id=client_id)
            except KeyError:
                invalid_ids[eid] = "not_registered"
                details.append({"evidence_id": eid, "reason": "not_registered"})
                continue
            except Exception:
                invalid_ids[eid] = "verification_error"
                details.append({"evidence_id": eid, "reason": "verification_error"})
                continue
            
            if verified:
                valid_ids.append(eid)
                details.append({"evidence_id": eid, "reason": "verified"})
            else:
                invalid_ids[eid] = "file_missing_or_hash_mismatch"
                details.append({"evidence_id": eid, "reason": "file_missing_or_hash_mismatch"})
        
        # Klasifikasi status
        if invalid_ids and valid_ids:
            status = "PARTIAL"
        elif invalid_ids and not valid_ids:
            status = "INVALID"
        else:
            status = "VALID"
        
        validation_results[fid] = EvidenceValidationResult(
            finding_id=fid,
            valid_evidence_ids=tuple(valid_ids),
            invalid_evidence_ids=invalid_ids,
            evidence_validation_status=status,
            ai_safe=(status == "VALID"),
            review_required=(status in ("PARTIAL", "INVALID", "NOT_PROVIDED")),
            validation_details=details,
            ai_called=False,  # Akan di-set True jika provider benar-benar dipanggil
        )
    
    # ========================================================================
    # STEP 2: Pisahkan findings yang valid dari yang tidak valid
    # ========================================================================
    valid_findings = [
        f for f in findings 
        if validation_results[f.finding_id].evidence_validation_status == "VALID"
    ]
    invalid_findings = [
        f for f in findings 
        if validation_results[f.finding_id].evidence_validation_status != "VALID"
    ]
    
    # ========================================================================
    # STEP 3: Panggil AI hanya untuk valid_findings, satu per satu
    # ========================================================================
    ai_descriptions: Dict[str, str] = {}
    ai_error_global = None
    provider_unavailable_global = None
    ai_used_any = False
    
    if valid_findings and self._finding_explainer and self._finding_explainer.is_available():
        for f in valid_findings:
            fid = f.finding_id
            
            # Bangun filtered evidence_map hanya untuk finding ini
            filtered_em = {}
            if evidence_map:
                for eid in validation_results[fid].valid_evidence_ids:
                    if eid in evidence_map:
                        filtered_em[eid] = evidence_map[eid]
            
            # Panggil explainer untuk satu finding saja
            try:
                explainer_result = self._finding_explainer.explain_findings([f], filtered_em)
                
                if explainer_result.success and not explainer_result.fallback_used:
                    # Provider berhasil dipanggil
                    if explainer_result.enhanced_descriptions and len(explainer_result.enhanced_descriptions) > 0:
                        ai_descriptions[fid] = explainer_result.enhanced_descriptions[0]
                        validation_results[fid].ai_called = True
                        ai_used_any = True
                    else:
                        # Success tapi tidak ada deskripsi, gunakan fallback
                        ai_descriptions[fid] = self._simple_deterministic_findings([f])[0]
                        validation_results[fid].ai_called = False  # Tidak ada output AI yang digunakan
                else:
                    # Fallback digunakan (ai_error atau provider_unavailable)
                    if explainer_result.provider_unavailable:
                        provider_unavailable_global = explainer_result.provider_unavailable
                    if explainer_result.ai_error:
                        ai_error_global = explainer_result.ai_error
                    validation_results[fid].ai_called = True  # Provider sudah dipanggil, walaupun gagal
                    ai_descriptions[fid] = self._simple_deterministic_findings([f])[0]
                    
            except Exception as exc:
                # Exception kabur dari explainer (tidak terjangkau oleh internal try/except)
                validation_results[fid].ai_called = True  # Provider sudah dipanggil
                if not ai_error_global:
                    ai_error_global = str(exc)
                ai_descriptions[fid] = self._simple_deterministic_findings([f])[0]
    
    # ========================================================================
    # STEP 4: Deterministic fallback untuk invalid_findings
    # ========================================================================
    deterministic_descriptions: Dict[str, str] = {}
    
    all_fallback_findings = list(invalid_findings)
    # Juga tambahkan valid_findings yang belum mendapatkan deskripsi AI
    for f in valid_findings:
        fid = f.finding_id
        if fid not in ai_descriptions:
            all_fallback_findings.append(f)
    
    if all_fallback_findings:
        det_results = self._simple_deterministic_findings(all_fallback_findings)
        for i, f in enumerate(all_fallback_findings):
            fid = f.finding_id
            deterministic_descriptions[fid] = det_results[i] if i < len(det_results) else ""
    
    # ========================================================================
    # STEP 5: Gabungkan hasil dalam urutan input
    # ========================================================================
    merged_explanations = []
    merged_metadata = []
    fallback_used_any = False
    
    for f in findings:
        fid = f.finding_id
        vr = validation_results[fid]
        
        if fid in ai_descriptions:
            merged_explanations.append(ai_descriptions[fid])
            if not vr.ai_called:
                fallback_used_any = True
        else:
            # Tidak ada deskripsi sama sekali, gunakan fallback kosong
            merged_explanations.append(deterministic_descriptions.get(fid, ""))
            fallback_used_any = True
        
        merged_metadata.append(vr)
    
    # ========================================================================
    # STEP 6: Kembalikan output kompatibel mundur
    # ========================================================================
    return {
        "explanations": merged_explanations,
        "ai_used": ai_used_any,
        "fallback": fallback_used_any,
        "ai_error": ai_error_global,
        "provider_unavailable": provider_unavailable_global,
        "requires_human_review": True,  # Selalu
        "evidence_validation_metadata": [vr for vr in merged_metadata],  # NEW: metadata per finding
    }
```

### Properti Penting dari Pseudocode

1. **Validasi selalu berjalan** — bahkan ketika `evidence_map=None` atau `{}`
2. **Validasi per finding** — setiap finding memiliki `EvidenceValidationResult` sendiri
3. **AI hanya dipanggil untuk VALID** — PARTIAL/INVALID/NOT_PROVIDED menggunakan fallback
4. **Satu pemanggilan per finding** — menghindari cross-contamination evidence
5. **`ai_called` akurat** — True hanya jika provider benar-benar dipanggil untuk finding tersebut
6. **Provider exception tidak membatalkan finding lain** — setiap finding dipanggil terpisah
7. **`review_required` preserved** — disertakan dalam `evidence_validation_metadata`
8. **Urutan preserved** — `merged_explanations` mengikuti urutan `findings` input
9. **Jumlah deskripsi sama dengan jumlah findings** — setiap finding mendapat satu deskripsi

---

## 6. Test Matrix yang Sudah Sinkron

| No | Skenario | Evidence Status | Provider Call Count | ai_called | Fallback | ai_error/provider_unavailable | review_required | Jumlah Deskripsi | Urutan | finding_id |
|----|----------|-----------------|---------------------|-----------|----------|-------------------------------|-----------------|------------------|--------|------------|
| 1 | Dua finding VALID, AI ON | VALID, VALID | 2 | True, True | False | None, None | False (kebijakan human) | 2 | preserved | preserved |
| 2 | Finding pertama provider exception, kedua berhasil | VALID, VALID | 2 | True, True | True (untuk pertama) | str(exc) untuk pertama | False (kebijakan human) | 2 | preserved | preserved |
| 3 | Finding VALID dengan evidence_map yang benar diteruskan | VALID | 1 | True | False | None | False | 1 | preserved | preserved |
| 4 | Provider tidak dipanggil untuk PARTIAL | PARTIAL | 0 | False | True | None | True | 1 | preserved | preserved |
| 5 | Provider tidak dipanggil untuk INVALID | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 6 | Provider tidak dipanggil untuk NOT_PROVIDED | NOT_PROVIDED | 0 | False | True | None | True | 1 | preserved | preserved |
| 7 | AI OFF dengan evidence VALID | VALID | 0 | False | True | None | False (kebijakan human) | 1 | preserved | preserved |
| 8 | Provider tidak tersedia dengan evidence VALID | VALID | 0 (provider gagal sebelum dipanggil) | False | True | "AI provider unreachable" | False (kebijakan human) | 1 | preserved | preserved |
| 9 | Hasil fallback tidak menimpa metadata validasi | PARTIAL | 0 | False | True | None | True | 1 | preserved | preserved |
| 10 | Tidak ada evidence cross-contamination | VALID, VALID | 2 | True, True | False | None | False | 2 | preserved | preserved |
| 11 | Evidence ID tidak terdaftar | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 12 | File evidence hilang | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 13 | SHA-256 mismatch | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 14 | Path traversal | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 15 | Symlink | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 16 | Client/project mismatch | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 17 | evidence_map=None | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 18 | evidence_map kosong {} | INVALID | 0 | False | True | None | True | 1 | preserved | preserved |
| 19 | Beberapa findings VALID dan INVALID | VALID, INVALID | 1 (hanya VALID) | True, False | True (untuk INVALID) | None | False, True | 2 | preserved | preserved |
| 20 | AIIntegrationManager kompatibel dengan pemanggil lama | Semua | — | — | — | — | — | Semua field lama ada | preserved | preserved |

### Detail Test Case Khusus

**Test 2 — Provider exception pada finding pertama:**
- Input: 2 findings, keduanya VALID
- Panggilan 1: finding A → exception → `ai_called=True`, fallback digunakan
- Panggilan 2: finding B → berhasil → `ai_called=True`, deskripsi AI digunakan
- Output: `explanations=["fallback_desc_A", "ai_desc_B"]`, `ai_used=True`, `fallback=True`

**Test 7 — AI OFF dengan evidence VALID:**
- `AI_QA_AI_ENABLED=false`, finding VALID
- `ai_called=False`, `fallback=True`, `review_required=False` (kebijakan human untuk VALID)
- Evidence status tetap `VALID`, TIDAK diubah

**Test 8 — Provider tidak tersedia dengan evidence VALID:**
- AI ON, tetapi Ollama tidak tersedia
- `ai_called=False`, `fallback=True`, `provider_unavailable="AI provider unreachable"`
- `review_required=False` (kebijakan human untuk VALID)

**Test 9 — Hasil fallback tidak menimpa metadata:**
- Finding PARTIAL, fallback digunakan
- `evidence_validation_metadata` tetap menunjukkan `evidence_validation_status=PARTIAL`, `review_required=True`
- Fallback deskripsi tidak menghapus metadata validasi

---

## 7. Backward Compatibility

### Kontrak Lama yang Dipertahankan

| Komponen | Kontrak Lama | Status di Revision 3.1 |
|----------|-------------|----------------------|
| `AIFindingExplainer.explain_findings()` | Menerima `(List[Finding], Optional[Dict])`, mengembalikan `FindingExplanationResult` | **Tidak diubah** |
| `FindingExplanationResult` | `success`, `enhanced_descriptions`, `fallback_used`, `ai_error`, `provider_unavailable` | **Tidak diubah** |
| `AIIntegrationManager.explain_findings()` | Mengembalikan `Dict` dengan `explanations`, `ai_used`, `fallback`, `ai_error`, `provider_unavailable`, `requires_human_review` | **Semua field lama preserved** |
| `evidence_validation_metadata` | Tidak ada | **Baru, opsional** — pemanggil lama yang tidak membaca field ini tidak terpengaruh |

### Pemanggil Lama yang Tidak Perlu Diubah

1. `AIFindingExplainer.explain_findings()` (langsung) — tidak ada perubahan signature
2. `AIQAReportEnhancer.enhance_report()` — terus memanggil `AIFindingExplainer.explain_findings()` langsung
3. `ai_workflow.py` — terus memanggil `explainer.explain_findings()` atau `AIIntegrationManager.explain_findings()`

### Asumsi Kompatibilitas yang Belum Terverifikasi

- **Asumsi:** Pemanggil lama `AIIntegrationManager.explain_findings()` yang tidak memeriksa `evidence_validation_metadata` akan terus berfungsi.
- **Status:** BELUM TERVERIFIKASI — perlu pengujian saat implementasi.
- **Alasan:** Field baru ditambahkan tanpa menghapus field lama, seharusnya kompatibel, tetapi perlu diuji dengan existing tests.

---

## 8. Risiko yang Masih Tersisa

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| `AIFindingExplainer.explain_findings()` menerima satu `evidence_map` untuk semua findings, tapi gate perlu filtered per finding | Tidak bisa melewati filtered map per finding ke explainer dalam satu panggilan | Dipanggil satu per satu (Opsi A), lebih lambat tapi aman |
| Provider exception pada satu finding valid | Finding tersebut kehilangan deskripsi AI, gunakan fallback | Tangkap exception per finding, jangan biarkan kabur |
| `AIIntegrationManager._simple_deterministic_findings()` menerima `List[Any]` | Perlu handling atribut `url`, `description` dengan `getattr()` default | Sama seperti implementasi aktual |
| Existing test yang tidak mengecek `evidence_validation_metadata` | Test masih lolos karena field baru opsional | Tidak perlu perubahan test untuk kompatibilitas mundur |
| Cross-contamination evidence antar finding | Finding B menggunakan evidence finding A | Setiap finding memiliki `evidence_ids` sendiri, validasi per finding_id |

---

## 9. File Source/Test yang Akan Diubah Saat Implementasi

### File yang perlu diubah:

1. **`modules/ai_integration.py`**
   - Modifikasi `AIIntegrationManager.explain_findings()` untuk menambahkan orchestration layer
   - Tambah import `EvidenceValidationResult`, `verify_evidence`
   - Tambah helper validasi per finding
   - Field output baru: `evidence_validation_metadata`

### File yang TIDAK perlu diubah:

2. **`modules/ai_finding_explainer.py`** — Public API tidak berubah
3. **`core/evidence_manager.py`** — `verify_evidence()` tidak berubah
4. **`core/findings.py`** — `Finding` dataclass tidak berubah

### File test yang perlu ditambahkan/diperluas:

1. `tests/test_ai_integration_manager.py` — Tambah test untuk `evidence_validation_metadata` dan per-kasus status evidence

---

## 10. OFFICE-10 Hashes

### Sebelum Desain
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2`
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65`

### Setelah Desain (tidak ada perubahan source code)
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` ✅ **UNCHANGED**
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` ✅ **UNCHANGED**

---

## 11. Git Status Akhir dan Konfirmasi

- **Git status:** Working tree dimodifikasi oleh file desain baru di `docs/`, TIDAK ada perubahan source/code/test
- **OFFICE-10 hash:** `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` dan `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` — **TERVER unchanged**
- **Tidak ada source code, test, atau konfigurasi yang dimodifikasi**
- **Tidak ada commit atau push**
- **DataRoot produksi tidak disentuh**

---

## 12. Keputusan: PASS

### Alasan PASS

Pseudocode Revision 3.1 telah memperbaiki ketiga masalah teknis dari Revision 3:

1. **Pemrosesan evidence per finding** — `filtered_evidence_maps` sekarang benar-benar diteruskan ke `AIFindingExplainer.explain_findings([finding], filtered_em)` satu per satu. Tidak ada evidence yang tidak valid yang dikirim ke AI.

2. **`ai_called` dan provider error handling** — `ai_called` ditrack di level `AIIntegrationManager`, bukan di `FindingExplanationResult`. Provider exception ditangkap per finding, tidak membatalkan finding lain. `ai_called=True` hanya jika provider benar-benar dipanggil.

3. **`review_required` konsisten** — True untuk PARTIAL/INVALID/NOT_PROVIDED, sesuai kebijakan human review untuk VALID. Tidak hilang saat hasil digabung.

### Backward Compatibility

- `FindingExplanationResult` tidak diubah
- `AIFindingExplainer.explain_findings()` public API tidak diubah
- `AIIntegrationManager.explain_findings()` output shape preserved, field baru ditambahkan

### Status Akhir

**PASS** — Pseudocode final konsisten dengan API aktual dan siap diimplementasikan. Tidak ada gap teknis yang memblokir.

**Catatan:** Ini hanya koreksi desain. Tidak ada implementasi kode yang dilakukan. Implementasi harus dilakukan dalam sesi terpisah dengan persetujuan pemilik proyek.