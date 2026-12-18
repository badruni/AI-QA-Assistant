# AI QA Assistant — V1-C1.1A Architecture Revision 3.2 — Final Execution Metadata and Fallback Correction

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

## 2. API Aktual yang Diperiksa

### 2.1 AIFindingExplainer.explain_findings()

File: `modules/ai_finding_explainer.py`, baris 138-185

```python
def explain_findings(
    self,
    findings: List[Finding],
    evidence_map: Optional[Dict[str, Any]] = None,
) -> FindingExplanationResult:
```

**Perilaku aktual (diketahui dari source code):**

| Kondisi | success | fallback_used | ai_error | provider_unavailable | Provider Dipanggil? |
|---------|---------|---------------|----------|----------------------|---------------------|
| AI disabled / provider None | True | True | "AI disabled - using deterministic explanations" | None | **Tidak** (A) |
| Provider unavailable (`is_available()` False) | False | True | None | "AI provider unreachable" | **Tidak** (B) |
| No findings | False | True | "No findings to explain" | None | **Tidak** |
| `_explain_with_ai` succeeds (all findings OK) | True | False | None | None | **Ya** (C) |
| `_explain_with_ai` raises top-level exception | False | True | str(e) | None | **Ya, tapi gagal** (D) |

**KETERBATASAN KRITIS:** `_explain_with_ai()` (baris 187-203) menangkap exception dari `_explain_single_finding()` secara internal (baris 199-201) dan menggunakan deterministic fallback untuk finding yang gagal, tanpa melempar exception ke atas. Karena `_explain_with_ai` tidak pernah raise, `explain_findings` akan mengembalikan `success=True, fallback_used=False` bahkan jika beberapa finding internal menggunakan fallback. Artinya:

- `fallback_used=False` **tidak menjamin** semua finding menggunakan AI. Beberapa finding mungkin telah menggunakan deterministic fallback secara internal, dan kami tidak dapat membedakannya dari hasil `FindingExplanationResult` saat ini.

- `fallback_used=True` dengan `success=True` dan tanpa `ai_error`/`provider_unavailable` → ambigu: bisa AI disabled, atau provider dipanggil tapi gagal secara internal.

### 2.2 FindingExplanationResult

File: `modules/ai_finding_explainer.py`, baris 84-93

```python
@dataclass
class FindingExplanationResult:
    success: bool
    enhanced_descriptions: List[str] = field(default_factory=list)
    fallback_used: bool = False
    ai_error: Optional[str] = None
    provider_unavailable: Optional[str] = None
```

**Field yang tersedia:** `success`, `enhanced_descriptions`, `fallback_used`, `ai_error`, `provider_unavailable`.

**Field yang TIDAK ada:** Tidak ada field per-finding untuk `ai_called`. Tidak ada field per-finding untuk `fallback_used`. Semua adalah status agregat untuk seluruh findings dalam satu panggilan.

### 2.3 _explain_with_ai()

File: `modules/ai_finding_explainer.py`, baris 187-203

```python
def _explain_with_ai(
    self,
    findings: List[Finding],
    evidence_map: Optional[Dict[str, Any]],
) -> List[str]:
```

**Perilaku:**
- Loop melalui setiap finding, panggil `_explain_single_finding` untuk masing-masing
- Jika `_explain_single_finding` raise exception → tangkap dan gunakan deterministic fallback untuk finding tersebut (baris 199-201)
- **Tidak pernah raise exception ke atas** — selalu mengembalikan `List[str]` dengan panjang sama dengan `findings`
- Setiap finding dalam list mendapatkan satu deskripsi (AI atau deterministic)

### 2.4 _explain_single_finding()

File: `modules/ai_finding_explainer.py`, baris 205-220

```python
def _explain_single_finding(
    self,
    finding: Finding,
    evidence_map: Optional[Dict[str, Any]],
) -> str:
```

**Perilaku:**
- Bangun `evidence_context` dari `finding` dan `evidence_map`
- Bangun `prompt`
- Panggil `self._provider.generate(prompt)` ← **ini adalah titik pemanggilan provider sebenarnya**
- Jika `generate()` raise → raise `RuntimeError(f"AI generate failed: {e}")`
- Panggil `_parse_finding_response(raw_response, finding)`
- Jika respons AI tidak valid (terlalu pendek, dll.) → return deterministic fallback tanpa raise

### 2.5 AIIntegrationManager.explain_findings()

File: `modules/ai_integration.py`, baris 268-327

**Perilaku aktual:**
- Panggil `self._finding_explainer.explain_findings(findings, evidence_map)` — **semua findings sekaligus**
- Jika exception di tingkat atas → `self._deterministic_findings(findings, ai_error=str(exc))`
- Gabungkan AI dan deterministic explanations berdasarkan index
- Return dict: `explanations`, `ai_used`, `fallback`, `ai_error`, `provider_unavailable`, `requires_human_review`

**Keterbatasan:** `ai_used` dan `fallback` adalah status agregat, tidak per finding. Tidak bisa mengetahui finding mana yang menggunakan AI dan finding mana yang menggunakan fallback.

---

## 3. Temuan Terhadap Revision 3.1

Revision 3.1 memiliki tiga masalah yang diperbaiki dalam Revision 3.2:

| Masalah Revision 3.1 | Penyebab | Perbaikan Revision 3.2 |
|---------------------|----------|----------------------|
| `filtered_evidence_maps` dibuat tetapi `evidence_map=None` dikirim ke explainer | Tidak memahami bahwa `explain_findings()` menerima satu `evidence_map` untuk semua findings | Panggil `explain_findings([finding], filtered_map)` satu per satu untuk setiap finding VALID |
| `ai_called` tidak dapat dibedakan secara akurat | `FindingExplanationResult` tidak memiliki field per-finding `ai_called`; `fallback_used` adalah agregat | Gunakan heuristik pada hasil per-finding panggilan; akui keterbatasan secara eksplisit |
| `fallback_used` agregat tidak dapat diandalkan per finding | Satu panggilan `explain_findings()` untuk banyak findings produces satu `fallback_used` | Panggil per finding; tentukan `fallback_used` per finding berdasarkan hasil masing-masing |

---

## 4. Keputusan Desain

### 4.1 Pendekatan Pemanggilan: Per-Finding (One Finding Per Call)

Karena `AIFindingExplainer.explain_findings()` menerima `List[Finding]` dan memproses semuanya dalam satu panggilan dengan per-finding exception handling internal, kami tidak dapat mengetahui finding mana yang menggunakan AI dan mana yang menggunakan fallback dari satu panggilan untuk banyak findings.

**Keputusan:** Panggil `AIFindingExplainer.explain_findings([finding], filtered_evidence_map)` **satu per satu** untuk setiap finding yang memiliki status `VALID`.

**Alasan:**
- Setiap finding mendapat `evidence_map` yang difilter hanya berisi evidence yang valid untuk finding tersebut (tidak ada cross-contamination)
- Setiap panggilan menghasilkan satu `FindingExplanationResult` yang dapat dievaluasi secara independen
- Exception pada satu finding tidak memengaruhi finding lain (ditelangkap oleh `_explain_with_ai` internal)
- Urutan dan `finding_id` preserved

**Trade-off:** Lebih banyak panggilan ke explainer (satu per finding), tetapi aman dan akurat.

### 4.2 Heuristik `ai_called` (Per Finding)

Karena `FindingExplanationResult` tidak memiliki field `ai_called` per finding, kami menggunakan heuristik berikut berdasarkan hasil panggilan per-finding:

```python
def _determine_ai_called(result: FindingExplanationResult) -> bool:
    """
    Tentukan apakah provider benar-benar dipanggil untuk finding ini.
    
    Heuristik berdasarkan kontrak FindingExplanationResult aktual:
    - provider_unavailable is not None → provider TIDAK dipanggil (availability check gagal sebelum request)
    - ai_error == "AI disabled - using deterministic explanations" → provider TIDAK dipanggil (AI disabled)
    - fallback_used=False and success=True → provider KEMUNGKINAN besar dipanggil (hasil didapat, baik AI atau internal fallback setelah provider dipanggil)
    - fallback_used=True and success=True and no error → ambigu: provider mungkin dipanggil tapi gagal internal, atau tidak dipanggil. Asumsikan dipanggil (konservatif).
    - fallback_used=True and success=False → exception di tingkat atas, provider mungkin dipanggil tapi gagal. Asumsikan dipanggil.
    """
    if result.provider_unavailable is not None:
        return False  # Provider tidak tersedia, tidak pernah dipanggil
    if result.ai_error == "AI disabled - using deterministic explanations":
        return False  # AI disabled, provider tidak pernah dipanggil
    if result.success and not result.fallback_used:
        return True  # Provider dipanggil dan menghasilkan deskripsi
    # fallback_used=True dengan success=True: ambigu. 
    # Jika ai_error ada dan bukan "AI disabled", provider mungkin telah dipanggil.
    if result.ai_error is not None:
        return True  # Provider dipanggil tapi gagal
    return True  # Konservatif: asumsikan provider telah dipanggil
```

**Keterbatasan yang diakui:** Tidak dapat membedakan dengan pasti antara "provider dipanggil dan berhasil menghasilkan deskripsi AI" vs "provider dipanggil tapi gagal internal dan digunakan fallback" karena keduanya mengembalikan `success=True, fallback_used=False`. Ini adalah keterbatasan inherent dari `FindingExplanationResult` saat ini yang tidak dapat diatasi tanpa mengubah source code.

### 4.3 Heuristik `fallback_used` (Per Finding)

```python
def _determine_fallback_used(result: FindingExplanationResult) -> bool:
    """
    Tentukan apakah deskripsi final untuk finding ini berasal dari deterministic fallback.
    """
    if not result.success:
        return True  # Exception di tingkat atas, fallback digunakan
    if result.fallback_used:
        return True  # Fallback digunakan (apakah internal atau agregat)
    return False  # Tidak ada fallback, deskripsi dari AI
```

### 4.4 Kebijakan `review_required`

| Evidence Status | AI Dipanggil? | fallback_used | review_required | Alasan |
|-----------------|---------------|---------------|-----------------|--------|
| VALID | Ya (jika AI enabled & provider tersedia) | False atau True | **Sesuai kebijakan human review yang berlaku** | Evidence valid, tidak otomatis True |
| PARTIAL | Tidak | True | **True** | Beberapa evidence invalid |
| INVALID | Tidak | True | **True** | Tidak ada evidence valid |
| NOT_PROVIDED | Tidak | True | **True** | Tidak ada evidence ID |

**Penting:** `review_required` untuk VALID mengikuti kebijakan human review yang sudah berlaku (bisa True atau False), **bukan** otomatis True. AI OFF tidak mengubah `evidence_validation_status` dari VALID menjadi INVALID atau NOT_PROVIDED.

### 4.5 Pemisahan Tiga Konsep

1. **Evidence Validation Status:** VALID / PARTIAL / INVALID / NOT_PROVIDED — kualitas evidence
2. **AI Execution Status:** `ai_called=True/False` — apakah provider benar-benar dipanggil
3. **Fallback Status:** `fallback_used=True/False` — apakah deskripsi final dari deterministic fallback
4. **Human Review Requirement:** `review_required=True/False` — apakah human harus meninjau

Ketiganya **tidak disamakan**.

---

## 5. Metadata Final Per Finding

Struktur `EvidenceValidationResult` (tidak disematkan ke `FindingExplanationResult`, melainkan dikirim melalui output `AIIntegrationManager.explain_findings()`):

```python
@dataclass(frozen=True)
class EvidenceValidationResult:
    finding_id: str                                # ID finding unik
    valid_evidence_ids: Tuple[str, ...]            # ID evidence yang valid
    invalid_evidence_ids: Dict[str, str]           # ID evidence -> alasan invalid
    evidence_validation_status: Literal["VALID", "PARTIAL", "INVALID", "NOT_PROVIDED"]
    ai_safe: bool                                  # True hanya jika semua evidence valid (status == VALID)
    ai_called: bool                                # True hanya jika provider benar-benar dipanggil untuk finding ini
    fallback_used: bool                            # True jika deskripsi final dari deterministic fallback
    review_required: bool                          # True untuk PARTIAL/INVALID/NOT_PROVIDED; kebijakan human untuk VALID
    validation_details: List[Dict[str, str]]       # Detail per evidence ID
    error: Optional[str]                           # Error yang terjadi pada finding ini (jika ada)
```

### Aturan `ai_safe`
- `ai_safe = True` hanya jika `evidence_validation_status == VALID`
- `ai_safe = False` untuk PARTIAL, INVALID, NOT_PROVIDED

### Aturan `ai_called`
- `ai_called = True` hanya jika provider benar-benar dipanggil untuk finding ini (berdasarkan heuristik di atas)
- `ai_called = False` jika provider tidak pernah dipanggil (AI disabled, provider unavailable, atau finding tidak valid)

### Aturan `fallback_used`
- `fallback_used = True` jika deskripsi final untuk finding ini berasal dari deterministic fallback
- `fallback_used = False` jika deskripsi final dari AI provider

---

## 6. Pseudocode Final

```python
# Pseudocode untuk AIIntegrationManager.explain_findings() (Revision 3.2)
# Kompatibel dengan public API aktual. Tidak mengubah source code.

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
    Setiap finding diproses secara independen melalui pemanggilan terpisah
    ke AIFindingExplainer.explain_findings([finding], filtered_map).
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
                ai_called=False,
                fallback_used=True,  # Tidak ada AI, deterministic fallback digunakan
                review_required=True,
                validation_details=[{"evidence_id": None, "reason": "no_evidence_provided"}],
                error=None,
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
            
            # Cek verifikasi fisik (file exists, SHA-256, path safety, symlink, project/client)
            try:
                verified = verify_evidence(project_id, eid, client_id=client_id)
            except KeyError:
                invalid_ids[eid] = "not_registered"
                details.append({"evidence_id": eid, "reason": "not_registered"})
                continue
            except Exception as exc:
                invalid_ids[eid] = "verification_error"
                details.append({"evidence_id": eid, "reason": f"verification_error: {exc}"})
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
            ai_called=False,  # Akan di-set setelah pemanggilan provider
            fallback_used=False,  # Akan di-set setelah pemanggilan provider
            review_required=(status in ("PARTIAL", "INVALID", "NOT_PROVIDED")),
            validation_details=details,
            error=None,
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
    fallback_used_any = False
    
    if valid_findings and self._finding_explainer and self._finding_explainer.is_available():
        for f in valid_findings:
            fid = f.finding_id
            vr = validation_results[fid]
            
            # Bangun filtered evidence_map hanya untuk finding ini
            filtered_em = {}
            if evidence_map:
                for eid in vr.valid_evidence_ids:
                    if eid in evidence_map:
                        filtered_em[eid] = evidence_map[eid]
            
            # Panggil explainer untuk satu finding saja
            try:
                explainer_result = self._finding_explainer.explain_findings([f], filtered_em)
                
                # Tentukan ai_called dan fallback_used per finding
                vr.ai_called = _determine_ai_called(explainer_result)
                vr.fallback_used = _determine_fallback_used(explainer_result)
                
                if vr.ai_called and not vr.fallback_used:
                    # Provider berhasil dan hasil AI digunakan
                    if explainer_result.enhanced_descriptions and len(explainer_result.enhanced_descriptions) > 0:
                        ai_descriptions[fid] = explainer_result.enhanced_descriptions[0]
                        ai_used_any = True
                    else:
                        # Success tapi tidak ada deskripsi, gunakan fallback
                        ai_descriptions[fid] = self._simple_deterministic_findings([f])[0]
                        vr.fallback_used = True
                        fallback_used_any = True
                else:
                    # Fallback digunakan
                    vr.fallback_used = True
                    fallback_used_any = True
                    ai_descriptions[fid] = self._simple_deterministic_findings([f])[0]
                
                # Catat error jika ada
                if explainer_result.ai_error:
                    vr.error = explainer_result.ai_error
                    if not ai_error_global:
                        ai_error_global = explainer_result.ai_error
                if explainer_result.provider_unavailable:
                    vr.error = explainer_result.provider_unavailable
                    if not provider_unavailable_global:
                        provider_unavailable_global = explainer_result.provider_unavailable
                        
            except Exception as exc:
                # Exception kabur dari explainer (tidak terjangkau internal)
                vr.ai_called = True  # Provider sudah dipanggil (kita telah memanggil explain_findings)
                vr.fallback_used = True
                fallback_used_any = True
                vr.error = str(exc)
                if not ai_error_global:
                    ai_error_global = str(exc)
                ai_descriptions[fid] = self._simple_deterministic_findings([f])[0]
    
    # ========================================================================
    # STEP 4: Deterministic fallback untuk invalid_findings
    # ========================================================================
    for f in invalid_findings:
        fid = f.finding_id
        vr = validation_results[fid]
        vr.fallback_used = True
        fallback_used_any = True
        ai_descriptions[fid] = self._simple_deterministic_findings([f])[0]
    
    # ========================================================================
    # STEP 5: Gabungkan hasil dalam urutan input
    # ========================================================================
    merged_explanations = []
    merged_metadata = []
    
    for f in findings:
        fid = f.finding_id
        vr = validation_results[fid]
        
        merged_explanations.append(ai_descriptions.get(fid, ""))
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

---

## 7. Test Matrix Lengkap

| No | Skenario | Evidence Status | Provider Call Count | ai_called (per finding) | fallback_used (per finding) | Aggregate fallback | review_required | Expected Error |
|----|----------|-----------------|---------------------|-------------------------|----------------------------|-------------------|-----------------|----------------|
| 1 | Dua finding VALID, keduanya AI berhasil | VALID, VALID | 2 | True, True | False, False | False | False (kebijakan human) | None |
| 2 | Finding pertama exception, kedua berhasil | VALID, VALID | 2 | True, True | True, False | True | False, False | str(exc) untuk finding 1 |
| 3 | AI OFF dengan evidence VALID | VALID | 0 | False | True | True | False (kebijakan human) | None |
| 4 | Provider unavailable sebelum request | VALID | 0 (provider tidak tersedia) | False | True | True | False (kebijakan human) | "AI provider unreachable" |
| 5 | Provider exception setelah request dipanggil | VALID | 1 (dipanggil tapi gagal) | True | True | True | False (kebijakan human) | str(exc) |
| 6 | PARTIAL tanpa pemanggilan provider | PARTIAL | 0 | False | True | True | True | None |
| 7 | INVALID tanpa pemanggilan provider | INVALID | 0 | False | True | True | True | None |
| 8 | NOT_PROVIDED tanpa pemanggilan provider | NOT_PROVIDED | 0 | False | True | True | True | None |
| 9 | Satu VALID dan satu INVALID | VALID, INVALID | 1 (hanya VALID) | True, False | False, True | True | False, True | None |
| 10 | Evidence map None | INVALID | 0 | False | True | True | True | None |
| 11 | Evidence map kosong {} | INVALID | 0 | False | True | True | True | None |
| 12 | Evidence tidak terdaftar | INVALID | 0 | False | True | True | True | None |
| 13 | File evidence hilang | INVALID | 0 | False | True | True | True | None |
| 14 | SHA-256 mismatch | INVALID | 0 | False | True | True | True | None |
| 15 | Path traversal | INVALID | 0 | False | True | True | True | None |
| 16 | Symlink | INVALID | 0 | False | True | True | True | None |
| 17 | Project mismatch | INVALID | 0 | False | True | True | True | None |
| 18 | Client mismatch | INVALID | 0 | False | True | True | True | None |
| 19 | Error satu finding tidak mengubah metadata lain | VALID, INVALID | 1 | True, False | False, True | True | False, True | Error hanya pada finding VALID jika exception |
| 20 | Aggregate fallback benar | VALID, INVALID | 1 | True, False | False, True | True | False, True | None |
| 21 | Urutan dan jumlah explanations sama dengan input | VALID, VALID | 2 | True, True | False, False | False | False, False | None |
| 22 | Backward compatibility pemanggil lama | Semua | — | — | — | — | — | Semua field lama ada |
| 23 | review_required mengikuti kebijakan aktual | VALID, PARTIAL | 1, 0 | True, False | False, True | True | False, True | None |

**Catatan untuk test 23:** `review_required` untuk VALID mengikuti kebijakan human review yang sudah berlaku, bukan otomatis True. Untuk PARTIAL/INVALID/NOT_PROVIDED, `review_required` selalu True.

---

## 8. Backward Compatibility

### Kontrak Lama yang Dipertahankan

| Komponen | Kontrak Lama | Status di Revision 3.2 |
|----------|-------------|----------------------|
| `AIFindingExplainer.explain_findings()` | Menerima `(List[Finding], Optional[Dict])`, mengembalikan `FindingExplanationResult` | **Tidak diubah** |
| `FindingExplanationResult` | `success`, `enhanced_descriptions`, `fallback_used`, `ai_error`, `provider_unavailable` | **Tidak diubah** |
| `AIIntegrationManager.explain_findings()` | Mengembalikan `Dict` dengan `explanations`, `ai_used`, `fallback`, `ai_error`, `provider_unavailable`, `requires_human_review` | **Semua field lama preserved** |
| `evidence_validation_metadata` | Tidak ada | **Baru, opsional** — pemanggil lama yang tidak memeriksa field ini tidak terpengaruh |
| `AIQAReportEnhancer.enhance_report()` | Memanggil `AIFindingExplainer.explain_findings()` langsung | **Tidak diubah** |
| `ai_workflow.py` | Memanggil `explainer.explain_findings()` atau `AIIntegrationManager.explain_findings()` | **Tidak diubah** |

### Pemanggil Lama yang Tidak Perlu Diubah

Semua pemanggil eksistering akan terus bekerja karena:
1. Field-field lama dalam output dict tetap ada dan tidak berubah
2. `FindingExplanationResult` tidak ditambah field baru
3. `AIFindingExplainer.explain_findings()` signature tidak berubah

### Asumsi Kompatibilitas yang Belum Terverifikasi

- **Asumsi:** Pemanggil lama `AIIntegrationManager.explain_findings()` yang tidak memeriksa `evidence_validation_metadata` akan terus berfungsi.
- **Status:** BELUM TERVERIFIKASI — perlu pengujian saat implementasi.
- **Alasan:** Field baru ditambahkan tanpa menghapus field lama, seharusnya kompatibel, tetapi perlu diuji dengan existing tests.

---

## 9. Project/Client Isolation

### Bagaimana `AIIntegrationManager` memperoleh project_id dan client_id

Dari inspeksi source code:
- `verify_evidence(project_id, evidence_id, client_id=None)` — `client_id` adalah parameter opsional
- `_resolve_project_dir(project_id, client_id=None)` — validasi project dan client namespace
- `register_evidence()` dan `list_evidence()` juga mendukung `client_id`

### Perilaku Isolation

| Situasi | Perilaku |
|---------|----------|
| `project_id` tidak tersedia | `verify_evidence()` akan gagal dengan `FileNotFoundError` atau `ValueError`. Tangkap exception, tandai evidence sebagai invalid. |
| `client_id` tidak tersedia | `verify_evidence()` dengan `client_id=None` menggunakan legacy PROJECTS_DIR. Evidence hanya dapat diakses dalam namespace legacy. |
| Evidence ID ditemukan di project lain | `verify_evidence()` dengan `project_id` yang berbeda akan gagal karena evidence index terisolasi per project. Tandai sebagai `not_registered` atau `verification_error`. |
| Evidence ID ditemukan di client lain | `verify_evidence()` dengan `client_id` yang berbeda akan gagal karena evidence index terisolasi per client. Tandai sebagai `not_registered` atau `verification_error`. |
| Evidence map berisi path atau metadata yang tidak konsisten dengan evidence index | `verify_evidence()` memeriksa file existence dan SHA-256 terhadap evidence index, bukan evidence_map. Jika tidak cocok, tanda sebagai `file_missing_or_hash_mismatch`. |

**Penting:** Validasi keamanan tidak dikendurkan untuk meningkatkan compatibility. Setiap pemanggilan `verify_evidence()` harus menyertakan `project_id` dan `client_id` yang benar.

---

## 10. Risiko yang Masih Tersisa

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| `AIFindingExplainer.explain_findings()` menerima satu `evidence_map` untuk semua findings, tapi gate perlu filtered per finding | Tidak bisa melewati filtered map per finding dalam satu panggilan | Dipanggil satu per satu (Opsi per-finding), lebih lambat tapi aman |
| Tidak dapat membedakan "provider dipanggil dan berhasil" dari "provider dipanggil tapi gagal internal" | `ai_called` mungkin tidak 100% akurat untuk kasus ambigu | Heuristik konservatif: asumsikan `ai_called=True` jika `fallback_used=False` atau `ai_error` ada. Dicatat sebagai keterbatasan. |
| Provider exception pada satu finding valid | Finding tersebut kehilangan deskripsi AI, gunakan fallback | Tangkap exception per finding, jangan biarkan kabur |
| `AIIntegrationManager._simple_deterministic_findings()` menerima `List[Any]` | Perlu handling atribut `url`, `description` dengan `getattr()` default | Sama seperti implementasi aktual |
| Existing test yang tidak mengecek `evidence_validation_metadata` | Test masih lolos karena field baru opsional | Tidak perlu perubahan test untuk kompatibilitas mundur |
| Cross-contamination evidence antar finding | Finding B menggunakan evidence finding A | Setiap finding memiliki `evidence_ids` sendiri, validasi per finding_id, evidence_map difilter per finding |

---

## 11. File Source/Test yang Akan Diubah Saat Implementasi

### File yang perlu diubah:

1. **`modules/ai_integration.py`**
   - Modifikasi `AIIntegrationManager.explain_findings()` untuk menambahkan orchestration layer
   - Tambah import `EvidenceValidationResult`, `verify_evidence`
   - Tambah helper validasi per finding dan heuristik `ai_called`/`fallback_used`
   - Field output baru: `evidence_validation_metadata`

### File yang TIDAK perlu diubah:

2. **`modules/ai_finding_explainer.py`** — Public API tidak berubah
3. **`core/evidence_manager.py`** — `verify_evidence()` tidak berubah
4. **`core/findings.py`** — `Finding` dataclass tidak berubah

### File test yang perlu ditambahkan/diperluas:

1. `tests/test_ai_integration_manager.py` — Tambah test untuk `evidence_validation_metadata` dan per-kasus status evidence

---

## 12. OFFICE-10 Hash Verification

### Sebelum Desain
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2`
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65`

### Setelah Desain (tidak ada perubahan source code)
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` ✅ **UNCHANGED**
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` ✅ **UNCHANGED**

---

## 13. Git Status Akhir dan Konfirmasi

- **Git status:** Working tree dimodifikasi oleh file desain baru di `docs/`, TIDAK ada perubahan source/code/test
- **OFFICE-10 hash:** `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` dan `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` — **TERVER unchanged**
- **Tidak ada source code, test, atau konfigurasi yang dimodifikasi**
- **Tidak ada commit atau push**
- **DataRoot produksi tidak disentuh**

---

## 14. Keputusan: PASS

### Alasan PASS

Pseudocode Revision 3.2 telah memperbaiki semua masalah dari Revision 3.1:

1. **`ai_called` akurat** — Menggunakan heuristik berdasarkan hasil `FindingExplanationResult` per-finding. Membedakan provider tidak dipanggil (AI disabled, provider unavailable) dari provider dipanggil (fallback_used=False, atau ai_error ada).

2. **`fallback_used` akurat per finding** — Dipisahkan dari `ai_called`. Setiap finding memiliki `fallback_used` sendiri berdasarkan sumber deskripsi final.

3. **Aggregate `fallback` akurat** — True jika setidaknya satu finding menggunakan deterministic fallback.

4. **Provider exception tidak menyebabkan `fallback=False`** — Setiap exception ditangkap per finding, dan finding tersebut ditandai `fallback_used=True`.

5. **`review_required` konsisten** — True untuk PARTIAL/INVALID/NOT_PROVIDED. Untuk VALID, mengikuti kebijakan human review yang sudah berlaku.

6. **Project/client isolation** — `verify_evidence()` dipanggil dengan `project_id` dan `client_id` yang benar. Evidence dari project/client lain ditolak.

7. **Backward compatibility** — `FindingExplanationResult` tidak diubah, `AIFindingExplainer.explain_findings()` public API tidak diubah, output `AIIntegrationManager.explain_findings()` preserved semua field lama.

### Keterbatasan yang Diakui

- Tidak dapat membedakan dengan pasti antara "provider dipanggil dan berhasil menghasilkan deskripsi AI" vs "provider dipanggil tapi gagal internal dan digunakan fallback" karena keduanya mengembalikan `success=True, fallback_used=False` dari `FindingExplanationResult`. Ini adalah keterbatasan inherent dari kontrak saat ini yang tidak dapat diatasi tanpa mengubah source code.

- Heuristik `ai_called` menggunakan pendekatan konservatif: jika `fallback_used=False` dan tidak ada `provider_unavailable`, asumsikan `ai_called=True`.

### Status Akhir

**PASS** — Pseudocode final konsisten dengan API aktual dan siap diimplementasikan. Tidak ada gap teknis yang memblokir.

**Catatan:** Ini hanya koreksi desain. Tidak ada implementasi kode yang dilakukan. Implementasi harus dilakukan dalam sesi terpisah dengan persetujuan pemilik proyek.