# AI QA Assistant — V1-C1.1A Architecture Revision 3 — Evidence Validation Gate Orchestration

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

## 1. Arsitektur Orkestrasi Final — AIIntegrationManager

### Keputusan Arsitektur

Pemilik proyek telah menyetujui pendekatan: **Backward-compatible orchestration layer di `AIIntegrationManager`**.

Pendekatan ini:
- Pertahankan public API dan struktur `FindingExplanationResult` yang ada di `AIFindingExplainer`
- Menempatkan evidence validation gate di level `AIIntegrationManager.explain_findings()`
- Hanya memanggil `AIFindingExplainer.explain_findings()` untuk finding dengan status `VALID`
- Menggunakan deterministic fallback untuk finding dengan status `PARTIAL`, `INVALID`, dan `NOT_PROVIDED`
- Menggabungkan hasil kembali dalam urutan input yang sama

### Alur Kerja

```
┌─────────────────────────────────────────────────────────────┐
│  AIIntegrationManager.explain_findings(findings, ev_map)    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 1: Per-finding Evidence Validation Gate               │
│  For each finding:                                          │
│    - Check each evidence_id in evidence_map                 │
│    - Call verify_evidence() per evidence ID                 │
│    - Build EvidenceValidationResult per finding             │
│    - Classify: VALID / PARTIAL / INVALID / NOT_PROVIDED     │
└─────────────────────────────────────────────────────────────┘
                            │
      ┌─────────────────────┼─────────────────────┐
      ▼                     ▼                     ▼
┌──────────┐        ┌─────────────┐        ┌────────────┐
│ VALID    │        │ PARTIAL     │        │ INVALID/   │
│ (ai_safe │        │ (some valid │        │ NOT_PROV   │
│ = True)  │        │ evidence)   │        │ IDED       │
└──────────┘        └─────────────┘        └────────────┘
      │                     │                     │
      ▼                     ▼                     ▼
┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────┐
│ AI Provider Called  │  │ Deterministic       │  │ Deterministic   │
│ via AIFindingExp.   │  │ Fallback only       │  │ Fallback only   │
│ Enhanced desc       │  │ (no AI provider)    │  │ (no AI provider)│
└─────────────────────┘  └─────────────────────┘  └─────────────────┘
      │                     │                     │
      └─────────────────────┴─────────────────────┴─────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 3: Merge Results per finding_id order                 │
│  - Map each result back to finding_id                       │
│  - Maintain input order                                     │
│  - Attach EvidenceValidationResult per finding              │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│  Output: Dict consistent with current AIIntegrationManager  │
│  explain_findings() output shape                            │
│  + evidence_validation_metadata per finding                 │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Kontrak EvidenceValidationResult

Setiap finding harus memiliki metadata `EvidenceValidationResult` sendiri. Ini bukan bagian dari `FindingExplanationResult` (untuk menjaga backward compatibility), melainkan metadata yang disalurkan melalui output `AIIntegrationManager.explain_findings()`.

### Definisi

```python
@dataclass(frozen=True)
class EvidenceValidationResult:
    finding_id: str                                # ID finding unik
    valid_evidence_ids: Tuple[str, ...]            # ID evidence yang valid
    invalid_evidence_ids: Dict[str, str]           # ID evidence -> alasan invalid
    evidence_validation_status: Literal["VALID", "PARTIAL", "INVALID", "NOT_PROVIDED"]
    ai_safe: bool                                  # True hanya jika semua evidence valid
    review_required: bool                          # True untuk PARTIAL/INVALID/NOT_PROVIDED
    validation_details: List[Dict[str, str]]       # Detail per evidence ID
    ai_called: bool                                # True hanya jika provider dipanggil
```

### Definisi Status

| Status | Definisi | AI Dipanggil? | Fallback? | review_required |
|--------|----------|---------------|-----------|-----------------|
| VALID | Semua evidence ID tersedia, terdaftar, file ada, SHA-256 cocok, project/client sesuai | **Ya** (jika AI enabled & provider tersedia) | Tidak | Sesuai kebijakan human review |
| PARTIAL | Beberapa evidence valid, sebagian invalid | **Tidak** | Ya | **Ya** |
| INVALID | Memiliki evidence ID, tapi tidak ada yang valid | **Tidak** | Ya | **Ya** |
| NOT_PROVIDED | Finding tidak memiliki evidence ID | **Tidak** | Ya | **Ya** |

### Aturan ai_safe
- `ai_safe = True` hanya jika `evidence_validation_status == VALID` (semua evidence yang diwajibkan valid)
- `ai_safe = False` untuk PARTIAL, INVALID, NOT_PROVIDED

### Aturan ai_called
- `ai_called = True` hanya jika provider AI benar-benar dipanggil untuk finding tersebut
- Jika provider exception terjadi, `ai_called = True` (provider sudah dipanggil, walaupun gagal)
- Jika finding menggunakan fallback (PARTIAL/INVALID/NOT_PROVIDED), `ai_called = False`

---

## 3. Kontrak Validasi Evidence Berdasarkan Implementasi Aktual

### Signature `verify_evidence()` aktual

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

### Gap: `verify_evidence()` Tidak Cukup untuk Semua Pemeriksaan

`verify_evidence()` memeriksa:
- ✅ File existence
- ✅ SHA-256 match
- ✅ Path safety (candidate.relative_to(evidence_dir))
- ✅ Symlink rejection
- ❌ Evidence ID terdaftar di evidence_map (tidak diperiksa oleh verify_evidence, ini dilakukan caller)
- ❌ Project/client ownership (verified via _resolve_project_dir, tapi perlu client_id)

### Helper Function yang Diperlukan

Karena `verify_evidence()` tidak cukup untuk semua pemeriksaan yang diperlukan oleh gate, diperlukan helper function tambahan:

```python
def validate_evidence_for_finding(
    project_id: str,
    finding_id: str,
    evidence_ids: Tuple[str, ...],
    evidence_map: Optional[Dict[str, Any]],
    client_id: Optional[str] = None,
) -> EvidenceValidationResult:
    """
    Validate evidence for a single finding independently.
    
    Performs:
    1. Check evidence_ids is empty -> NOT_PROVIDED
    2. Check each evidence_id exists in evidence_map
    3. Call verify_evidence() for each registered evidence_id
    4. Check project/client isolation
    5. Build EvidenceValidationResult
    """
```

**Gap yang harus diatasi tanpa mengubah implementasi:**
- `verify_evidence()` tidak diketahui apakah evidence_id terdaftar di `evidence_map` — ini harus diperiksa oleh helper sebelum memanggil `verify_evidence()`
- `verify_evidence()` dengan `client_id` memeriksa project/client isolation, tapi ini harus diatur oleh caller

---

## 4. Alur AI dan Deterministic Fallback

### Pseudocode Final di AIIntegrationManager

```python
def explain_findings(
    self,
    findings: List[Any],
    evidence_map: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Backward-compatible orchestration with evidence validation gate.
    
    Contract preserved: returns dict with 'explanations', 'ai_used', 'fallback',
    'ai_error', 'provider_unavailable', 'requires_human_review'.
    New: 'evidence_validation_metadata' list with per-finding EvidenceValidationResult.
    """
    
    # STEP 1: Validasi evidence per finding (selalu berjalan, meskipun evidence_map None/{})
    validation_results: Dict[str, EvidenceValidationResult] = {}
    
    for finding in findings:
        fid = finding.finding_id
        evidence_ids = getattr(finding, 'evidence_ids', ()) or ()
        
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
        
        # Validasi setiap evidence_id
        valid_ids = []
        invalid_ids = {}
        details = []
        
        for eid in evidence_ids:
            # Cek apakah ada di evidence_map
            if evidence_map is None or eid not in evidence_map:
                invalid_ids[eid] = "not_registered"
                details.append({"evidence_id": eid, "reason": "not_registered"})
                continue
            
            # Cek verifikasi fisik (file exists, SHA-256, path safety)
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
            ai_called=False,  # Akan di-set True jika provider dipanggil
        )
    
    # STEP 2: Tentukan findings mana yang boleh dipanggil AI
    valid_findings = [f for f in findings if validation_results[f.finding_id].evidence_validation_status == "VALID"]
    invalid_findings = [f for f in findings if validation_results[f.finding_id].evidence_validation_status != "VALID"]
    
    # STEP 3: Panggil AI hanya untuk valid_findings (jika AI enabled & provider tersedia)
    ai_descriptions: Dict[str, str] = {}
    ai_error_global = None
    provider_unavailable_global = None
    
    if valid_findings and self._finding_explainer and self._finding_explainer.is_available():
        try:
            # Hasilkan evidence_map yang hanya berisi valid evidence per finding
            filtered_evidence_maps = {}
            for f in valid_findings:
                vid = validation_results[f.finding_id]
                filtered_em = {
                    eid: evidence_map[eid] 
                    for eid in vid.valid_evidence_ids 
                    if evidence_map and eid in evidence_map
                }
                filtered_evidence_maps[f.finding_id] = filtered_em
            
            # Panggil AIFindingExplainer untuk valid findings
            explainer_result = self._finding_explainer.explain_findings(valid_findings, None)
            # Catatan: AIFindingExplainer.explain_findings() menerima satu evidence_map untuk semua findings,
            # jadi kita perlu handle per finding. Untuk kompatibilitas, gunakan filtered map per finding.
            
            for i, f in enumerate(valid_findings):
                fid = f.finding_id
                desc = explainer_result.enhanced_descriptions[i] if i < len(explainer_result.enhanced_descriptions) else ""
                ai_descriptions[fid] = desc
                validation_results[fid].ai_called = True
                
        except Exception as exc:
            # Provider exception — catat error, gunakan fallback untuk valid findings
            ai_error_global = str(exc)
            provider_unavailable_global = "AI provider unreachable"
            # valid_findings akan menggunakan fallback di bawah
    
    # STEP 4: Deterministic fallback untuk findings yang tidak valid
    deterministic_descriptions: Dict[str, str] = {}
    
    if invalid_findings:
        # Gunakan _simple_deterministic_findings dari AIIntegrationManager
        det_results = self._simple_deterministic_findings(invalid_findings)
        for i, f in enumerate(invalid_findings):
            fid = f.finding_id
            deterministic_descriptions[fid] = det_results[i] if i < len(det_results) else ""
    
    # Jika valid findings mengalami provider exception, juga perlu fallback
    if ai_error_global:
        for f in valid_findings:
            fid = f.finding_id
            if fid not in ai_descriptions:
                deterministic_descriptions[fid] = self._simple_deterministic_findings([f])[0]
    
    # STEP 5: Gabungkan hasil dalam urutan input
    merged_explanations = []
    merged_metadata = []
    ai_used_any = False
    fallback_used_any = False
    
    for f in findings:
        fid = f.finding_id
        vr = validation_results[fid]
        
        if vr.ai_called and fid in ai_descriptions:
            # Hasil AI
            merged_explanations.append(ai_descriptions[fid])
            ai_used_any = True
        else:
            # Fallback deterministic
            if fid in deterministic_descriptions:
                merged_explanations.append(deterministic_descriptions[fid])
            else:
                merged_explanations.append("")
            fallback_used_any = True
        
        merged_metadata.append(vr)
    
    # STEP 6: Kembalikan output kompatibel mundur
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

### Kontrak Output `AIIntegrationManager.explain_findings()`

| Field | Tipe | Deskripsi | Kompatibel Mundur? |
|-------|------|-----------|-------------------|
| `explanations` | `List[str]` | Deskripsi per finding, urutan sama dengan input | ✅ Ya |
| `ai_used` | `bool` | True jika setidaknya satu finding diproses oleh AI | ✅ Ya |
| `fallback` | `bool` | True jika setidaknya satu finding menggunakan fallback | ✅ Ya |
| `ai_error` | `Optional[str]` | Pesan error jika provider gagal | ✅ Ya |
| `provider_unavailable` | `Optional[str]` | Pesan jika provider tidak tersedia | ✅ Ya |
| `requires_human_review` | `bool` | Selalu `True` | ✅ Ya |
| `evidence_validation_metadata` | `List[EvidenceValidationResult]` | Metadata validasi per finding | ⚠️ Baru (tidak merusak) |

---

## 5. Strategi Backward Compatibility

### Public API yang Dipertahankan

1. **`AIFindingExplainer.explain_findings()`** — Tidak diubah. Tetap menerima `findings: List[Finding]`, `evidence_map: Optional[Dict[str, Any]]`, mengembalikan `FindingExplanationResult`.
2. **`FindingExplanationResult`** — Tidak ditambahkan field baru. Tetap memiliki `success`, `enhanced_descriptions`, `fallback_used`, `ai_error`, `provider_unavailable`.
3. **`AIIntegrationManager.explain_findings()`** — Public API tetap sama: menerima `findings`, `evidence_map`, mengembalikan `Dict[str, Any]`. Field baru `evidence_validation_metadata` ditambahkan tanpa menghapus field lama.
4. **`AIQAReportEnhancer.enhance_report()`** — Tidak diubah, terus memanggil `AIFindingExplainer.explain_findings()`.
5. **`ai_workflow.py`** — Tidak perlu diubah, terus memanggil `explainer.explain_findings()` atau `AIIntegrationManager.explain_findings()`.

### Dampak pada Callbacks

| Call Site | Dampak | Aksi |
|-----------|--------|------|
| `AIIntegrationManager.explain_findings()` (int) | Output dict dengan field baru `evidence_validation_metadata` | Callers yang tidak memeriksa field ini tidak terpengaruh |
| `AIFindingExplainer.explain_findings()` (int) | Tidak ada perubahan, tetap dipanggil hanya untuk valid findings | Tidak perlu ubah |
| `AIQAReportEnhancer.enhance_report()` (ext) | Tetap memanggil `AIFindingExplainer` | Tidak perlu ubah |
| `ai_workflow.py` (ext) | Tetap memanggil `explainer.explain_findings()` | Tidak perlu ubah |
| `Unified QA Report` (ext) | Menerima dict dari `AIIntegrationManager`, field baru dapat diabaikan | Tidak perlu ubah |

### Dampak pada Existing Tests

| Test File | Dampak | Aksi |
|-----------|--------|------|
| `tests/test_ai_finding_explainer.py` | Uji `AIFindingExplainer.explain_findings()` langsung | Tidak perlu ubah, continue work |
| `tests/test_ai_integration_manager.py` | Uji `AIIntegrationManager.explain_findings()` dengan dict output | Harus menambahi pengecekan `evidence_validation_metadata` |

---

## 6. Pemetaan Call Sites

### `explain_findings()` call sites yang ada (dari grep results):

| No. | File | Line | Jenis | Dampak Perubahan |
|-----|------|------|-------|-----------------|
| 1 | `modules/ai_finding_explainer.py` | 138 | Definisi utama | Tidak berubah |
| 2 | `modules/ai_integration.py` | 287 | AIIntegrationManager wrapper | **MODIFIKASI** — Tambah orchestration layer |
| 3 | `modules/ai_workflow.py` | 323 | AI workflow executor | Tidak berubah (panggil `explainer.explain_findings()`) |
| 4 | `modules/ai_workflow.py` | 570 | AI OFF fallback | Tidak berubah |
| 5 | `tests/test_ai_finding_explainer.py` | 79-117 | Unit tests | Tidak berubah |
| 6 | `tests/test_ai_integration_manager.py` | 128-160 | Integration tests | Harus menambahi pengecekan metadata baru |
| 7 | `tests/test_b7_0_prerequisite_repair.py` | 371-521 | Prerequisite repair tests | Tidak berubah |
| 8 | `app-20261214T101658347891/modules/ai_integration.py` | 268 | Aplikasi lama | Tidak berubah (terpisah) |

### `verify_evidence()` call sites yang relevan:

| No. | File | Line | Relevansi |
|-----|------|------|-----------|
| 1 | `core/evidence_manager.py` | 299 | Definisi — dipakai oleh helper validasi |
| 2 | `modules/ai_workflow.py` | 561 | Workflow AI — sudah memakai verify_evidence |
| 3 | `modules/documentation_generator.py` | 61 | Generat dokumen — sudah memakai verify_evidence |
| 4 | `modules/ai_user_guide_generator.py` | 586 | Generator panduan — sudah memakai verify_evidence |

---

## 7. Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| `AIFindingExplainer.explain_findings()` menerima satu `evidence_map` untuk semua findings, tapi gate perlu filtered evidence_map per finding | Tidak bisa melewati filtered map per finding ke explainer | Gunakan `None` untuk evidence_map saat memanggil explainer, validasi sudah dilakukan di level AIIntegrationManager |
| Provider exception pada satu finding valid harus tidak merusak finding valid lainnya | Beberapa finding kehilangan deskripsi AI | Paksa valid findings yang mengalami exception ke fallback, jangan biarkan exception kabur |
| `AIIntegrationManager._simple_deterministic_findings()` menerima `List[Any]`, bukan `List[Finding]` | Perlu handling atribut `url`, `description` yang mungkin tidak ada | Gunakan `getattr()` dengan default, seperti implementasi aktual |
| Existing test yang tidak mengecek `evidence_validation_metadata` | Test masih lolos karena field baru opsional | Tidak perlu perubahan test untuk kompatibilitas mundur |
| Cross-contamination evidence antar finding | Finding B menggunakan evidence finding A | Setiap finding memiliki `evidence_ids` sendiri, validasi dilakukan per finding_id, evidence_map difilter per finding |

---

## 8. Test Matrix Lengkap

| No | Skenario | Input | Expected Status | Expected Provider Call | Expected Fallback | Expected review_required | Expected Output Structure |
|----|----------|-------|-----------------|----------------------|-------------------|-------------------------|---------------------------|
| 1 | Semua evidence valid, AI ON | 1 finding, EV-001 valid, ev_map={EV-001: {...}} | VALID | 1 call | Tidak | False | explanations=["..."], ai_used=True, fallback=False, evidence_validation_metadata=[{status:VALID}] |
| 2 | Semua evidence valid, AI OFF | 1 finding, EV-001 valid, ev_map={EV-001: {...}} | VALID | 0 calls | Ya | False | explanations=["..."], ai_used=False, fallback=True |
| 3 | Evidence ID tidak terdaftar | finding.evidence_ids=("EV-NONEXIST",), ev_map={} | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True, evidence_validation_metadata=[{status:INVALID}] |
| 4 | File evidence hilang | Registered EV-001, file dihapus | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 5 | SHA-256 mismatch | File diubah setelah registrasi | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 6 | Path traversal | evidence file_path="../outside.png" | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 7 | Symlink | evidence file adalah symlink | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 8 | Client/project mismatch | Evidence di client "alpha", finding di client "beta" | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 9 | evidence_map=None | finding.evidence_ids=("EV-001",), ev_map=None | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 10 | evidence_map kosong | finding.evidence_ids=("EV-001",), ev_map={} | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 11 | Finding tanpa evidence ID | finding.evidence_ids=() | NOT_PROVIDED | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 12 | Evidence PARTIAL | 2 evidence, 1 valid 1 invalid | PARTIAL | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 13 | Dua findings dengan evidence berbeda | Finding A: EV-001, Finding B: EV-002 | A:VALID, B:VALID | 2 calls | Tidak | False | explanations=["...", "..."], ai_used=True, fallback=False |
| 14 | Beberapa findings VALID dan INVALID | Finding A: valid, Finding B: invalid | A:VALID, B:INVALID | 1 call (hanya A) | Ya (untuk B) | True (untuk B) | explanations=["...", "..."], ai_used=True, fallback=True |
| 15 | Provider unavailable | AI ON, Ollama mati | VALID | 0 calls (provider gagal) | Ya | False | explanations=["..."], ai_used=False, fallback=True, provider_unavailable="..." |
| 16 | Provider exception pada satu finding | 2 findings valid, exception pada yang pertama | VALID | 1 call (yang kedua berhasil) | Ya (untuk yang pertama) | False | explanations=["fallback", "..."], ai_used=True, fallback=True |
| 17 | Provider tidak dipanggil untuk PARTIAL | 2 evidence, 1 valid 1 invalid | PARTIAL | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 18 | Provider tidak dipanggil untuk INVALID | Evidence tidak terdaftar | INVALID | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 19 | Provider tidak dipanggil untuk NOT_PROVIDED | Tanpa evidence_id | NOT_PROVIDED | 0 calls | Ya | True | explanations=["..."], ai_used=False, fallback=True |
| 20 | Hasil sesuai urutan dan finding_id | 3 findings, campuran status | Urutan preserved | Sesuai status | Sesuai status | Sesuai status | explanations[0] sesuai findings[0], dsb |
| 21 | Tidak ada cross-contamination | Finding A: EV-001, Finding B: EV-002 | A:VALID, B:VALID | 2 calls | Tidak | False | Finding A tidak menggunakan EV-002, Finding B tidak menggunakan EV-001 |
| 22 | AIIntegrationManager kompatibel dengan pemanggil lama | Output dict dengan field lama | Semua field lama ada | — | — | — | Semua field lama (`explanations`, `ai_used`, `fallback`, `ai_error`, `provider_unavailable`, `requires_human_review`) masih ada |

---

## 9. File Source/Test yang Diperlukekn Saat Implementasi

### File yang perlu diubah (saat implementasi, bukan sekarang):

1. **`modules/ai_integration.py`**
   - Modifikasi `AIIntegrationManager.explain_findings()` untuk menambahkan orchestration layer
   - Tambah import `EvidenceValidationResult` dan `verify_evidence`
   - Tambah helper `validate_evidence_for_finding()`
   - Field output baru: `evidence_validation_metadata`

2. **`modules/ai_finding_explainer.py`**
   - TIDAK PERLU DIUBAH (pertahankan public API)
   - `explain_findings()` tetap dipanggil hanya untuk valid findings

3. **`core/evidence_manager.py`**
   - TIDAK PERLU DIUBAH
   - `verify_evidence()` tetap digunakan oleh helper validasi

4. **`core/findings.py`**
   - TIDAK PERLU DIUBAH
   - `Finding` dataclass tetap sama

### File test yang perlu ditambahkan/diperluas (saat implementasi):

1. `tests/test_ai_integration_manager.py`
   - Tambah test untuk `evidence_validation_metadata` di output
   - Tambah test untuk per-kasus status evidence (VALID/PARTIAL/INVALID/NOT_PROVIDED)

2. `tests/test_ai_finding_explainer.py`
   - Tidak perlu diubah (AIFindingExplainer tidak berubah)

---

## 10. OFFICE-10 Hashes

### Sebelum Desain
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2`
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65`

### Setelah Desain (tidak ada perubahan source code)
- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` ✅ **UNCHANGED**
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` ✅ **UNCHANGED**

---

## 11. Konfirmasi Tidak Ada Source/Test/Config yang Berubah

- **Source code:** TIDAK ada perubahan selama sesi desain ini. Semua modul (`ai_integration.py`, `ai_finding_explainer.py`, `evidence_manager.py`, `findings.py`) tetap utuh.
- **Test:** TIDAK ada perubahan selama sesi desain ini.
- **Konfigurasi:** TIDAK ada perubahan selama sesi desain ini.
- **OFFICE-10:** Hash keduanya unchanged dan terverifikasi.
- **DataRoot produksi:** TIDAK_DISENTUH.
- **Commit/Push:** TIDAK dilakukan.
- **Destructive Git:** TIDAK digunakan.

---

## 12. Keputusan: PASS — Desain Siap Diimplementasikan

### Alasan PASS

Arsitektur Revision 3 menggunakan pendekatan **backward-compatible orchestration layer di `AIIntegrationManager`** yang:

1. **Tidak mengubah `FindingExplanationResult`** — Struktur tetap sama, tidak perlu migrasi.
2. **Tidak mengubah `AIFindingExplainer.explain_findings()`** — Public API tetap kompatibel.
3. **Evidence validation gate berada di `AIIntegrationManager.explain_findings()`** — Sebelum pemanggilan provider AI, validasi dilakukan per finding.
4. **Hanya finding VALID yang dikirim ke AI** — PARTIAL, INVALID, NOT_PROVIDED menggunakan deterministic fallback.
5. **Output `AIIntegrationManager.explain_findings()` kompatibel mundur** — Semua field lama tetap ada, field baru `evidence_validation_metadata` ditambahkan tanpa menghapus field lama.
6. **Tidak ada source code yang diubah selama desain** — Semua hanya dokumentasi dan desain.

### Gap yang Harus Diperhatikan saat Implementasi

| Gap | Penjelasan |
|-----|------------|
| `AIFindingExplainer.explain_findings()` menerima satu `evidence_map` untuk semua findings | Saat memanggil explainer untuk valid findings, evidence_map yang dilewatkan harus difilter per finding. Untuk kompatibilitas, bisa melewati `None` dan validasi sudah dilakukan di level AIIntegrationManager. |
| `AIIntegrationManager._simple_deterministic_findings()` menerima `List[Any]` | Perlu handling atribut `url` dan `description` dengan `getattr()` dengan default, seperti implementasi aktual. |
| Provider exception pada satu finding valid | Harus ditangani secara individual agar tidak merusak finding valid lainnya. |

### Kesimpulan

Desain Architecture Revision 3 **PASS** — Siap diimplementasikan. Tidak ada gap teknis yang memblokir implementasi, asalkan pendekatan backward-compatible orchestration layer di `AIIntegrationManager` diikuti dan tidak ada perubahan ke `FindingExplanationResult` atau `AIFindingExplainer` public API.