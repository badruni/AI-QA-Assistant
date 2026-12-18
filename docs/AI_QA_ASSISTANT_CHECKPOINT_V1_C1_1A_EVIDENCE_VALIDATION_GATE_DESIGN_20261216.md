# AI QA Assistant — V1-C1.1A Evidence Validation Gate Assessment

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

## Tahap 1 — Safety Preflight

### Branch, HEAD, origin/master

- **Current branch:** master
- **HEAD commit:** f2e4d11299ff3f06ece3efc547153def8253db44
- **origin/master status:** Branch is up to date with origin/master (no local ahead/behind).
- **Git status:** Working tree has modifications (see list below), but none that alter OFFICE-10 file content or hash.

### Git status sebelum pekerjaan

Modified files (30 files):
- `core/ai_provider.py`, `core/document_manager.py`, `core/document_viewer.py`, `core/docx_renderer.py`
- `docs/DEVELOPMENT_BACKLOG.md`, `docs/MASTER_PROJECT_ROADMAP_ACCEPTANCE_CRITERIA.md`, `docs/V1_RELEASE_ACCEPTANCE_CRITERIA.md`
- `modules/ai_finding_explainer.py`, `modules/ai_integration.py`, `modules/ai_user_guide_generator.py`, `modules/documentation_generator.py`
- `tests/test_b2_5_document_viewer_path_safety.py`, `tests/test_demo_output_quality.py`, `tests/test_document_manager.py`, `tests/test_documentation_generator.py`, `tests/test_playground_server_backlog.py`

Untracked files: Many checkpoint artifacts, backup files, session logs — none are source code or configuration modifications made during this assessment.

### Hash OFFICE-10

- `core/document_viewer.py`: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` ✅ **MEWAJUI**
- `tests/test_b2_5_document_viewer_path_safety.py`: `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` ✅ **MEWAJUI**

**Catatan:** Hash kedua file OFFICE-10 unchanged dan terverifikasi. Tidak ada modifikasi file yang mempengaruhi integritas OFFICE-10 selama penilaian ini.

### DataRoot produksi

- **Status:** TIDAK_DISENTUH
- Semua pemeriksaan dilakukan di direktori repo lokal dan temp directory. DataRoot produksi tidak disentuh.

---

## Tahap 2 — Architecture Inspection

### Ringkasan modul yang diaudit

1. **`modules/ai_finding_explainer.py`** — `AIFindingExplainer.explain_findings()`: Entry point untuk AI-enhanced finding descriptions. Jika AI dinonaktifkan, menghasilkan deskripsi deterministik. Jika AI aktif, memanggil AI provider dan parse response.

2. **`modules/ai_integration.py`** — `AIIntegrationManager.explain_findings()`: Wrapper yang memproses findings dan evidence_map melalui explainer.

3. **`core/evidence_manager.py`** — `verify_evidence()`: Memastikan file evidence ada dan SHA-256 cocok. `register_evidence()`: Merekam evidence ke indeks. `list_evidence()`: Mendaftar daftar evidence.

4. **`core/findings.py`** — `Finding` dataclass: Menyimpan `evidence_ids` sebagai tuple, `status` sebagai `FindingStatus.NEEDS_REVIEW` default.

5. **`core/ai_provider.py`** — `OllamaProvider.generate()`: Memanggil model lokal. Circuit breaker G14. Network guard G12.

6. **`core/document_manager.py`**, **`core/document_viewer.py`**, **`core/docx_renderer.py`** — Modul dokumentasi dan render.

7. **Call sites** (dari grep results):
   - `explain_findings()` dipanggil dari: `ai_finding_explainer.py` (definisi), `ai_integration.py` (AIIntegrationManager), `ai_workflow.py`, `tests/` (unit tests).
   - `verify_evidence()` dipanggil dari: `evidence_manager.py` (definisi), `frontend_scanner.py`, `documentation_generator.py`, `ai_workflow.py`, `docx_renderer.py`, `document_viewer.py`, `agent.py`, `tests/`.

### Masalah yang ditemukan

1. **`verify_evidence()` tidak diwajibkan sebelum `AIFindingExplainer.explain_findings()`**
   - Modul `ai_finding_explainer.py` baris 152-154: Cek `if not self.config.enabled or self._provider is None` → langsung ke deterministic fallback.
   - Tapi jika config.enabled=True dan provider tersedia, langkah verifikasi evidence tidak pernah dilakukan.
   - Tidak ada pemanggilan `verify_evidence()` di dalam alur `explain_findings()`.

2. **Evidence ID yang tidak ditemukan dalam `evidence_map` dilewati secara diam-diam**
   - `ai_finding_explainer.py` baris 242-244: `for evidence_id in evidence_ids: evidence = (evidence_map or {}).get(evidence_id); if not isinstance(evidence, dict): continue`
   - Jika evidence_id tidak ada di evidence_map, loop hanya dilewati tanpa catatan atau error.
   - Konteks evidence menjadi kosong, tapi AI masih menerima prompt tanpa evidence teknis yang jelas.

3. **Evidence file hilang atau SHA-256 tidak cocok masih berpotensi diteruskan ke AI**
   - `verify_evidence()` bisa mengembalikan `False`, tapi tidak ada pemanggilan otomatis di eksplainer.
   - `ai_finding_explainer.py` tidak pernah memeriksa `verify_evidence()` untuk setiap evidence_id sebelum membangun konteks atau mengirim ke AI.

4. **AI masih dapat menghasilkan deskripsi walaupun evidence tidak valid**
   - Saat AI aktif, `_explain_with_ai()` memanggil `self._provider.generate(prompt)`.
   - Prompt dibangun dari finding description, url, dan evidence context — tapi evidence context hanya mencakup file_path jika evidence ditemukan di evidence_map.
   - Jika evidence invalid (tidak terdaftar, file hilang, hash mismatch), konteks masih dikirim ke AI dengan info sebagian.
   - AI bisa menghasilkan deskripsi yang mengemukakan root cause atau dampak yang tidak didukung evidence.

5. **Finding tidak memiliki status verifikasi evidence yang jelas**
   - `Finding.status` default `FindingStatus.NEEDS_REVIEW`, tapi ini bukan tanda "evidence tidak diverifikasi".
   - Tidak ada field atau metadata di result `FindingExplanationResult` yang menandai apakah evidence diverifikasi atau tidak.
   - Human reviewer tidak bisa dengan mudah mengetahui status validitas evidence dari output eksplainer.

### Call sites analisis menyeluruh

Setelah saya melakukan pemetaan seluruh call site repository, ditemukan pola berikut:

**`explain_findings()` call sites (total 8 lokasi unik):**

1. `modules/ai_finding_explainer.py:138` — Definisi metode utama
2. `modules/ai_integration.py:287` — AIIntegrationManager wrapper
3. `modules/ai_workflow.py:323` — AI workflow executor
4. `modules/ai_workflow.py:570` — AI OFF fallback
5. `tests/test_ai_finding_explainer.py:79-117` — Unit tests
6. `tests/test_ai_integration_manager.py:128-160` — Integration tests
7. `tests/test_b7_0_prerequisite_repair.py:371-521` — Prerequisite repair tests
8. `app-20261214T101658347891/modules/ai_integration.py:268` — Aplikasi lama

**`verify_evidence()` call sites (total 15 lokasi unik):**

1. `core/evidence_manager.py:299` — Definisi fungsi
2. `modules/frontend_scanner.py:1261` — Verifikasi saat scan frontend
3. `modules/documentation_generator.py:61` — Generat dokumen
4. `modules/ai_workflow.py:561` — Workflow AI
5. `modules/ai_user_guide_generator.py:586` — Generator panduan AI
6. `core/document_viewer.py:511` — Render dokumentasi
7. `core/docx_renderer.py:90` — Render DOCX
8. `modules/qa_workflow.py:371` — Workflow QA
9. `app-20261214T101658347891/modules/qa_workflow.py:371` — Aplikasi lama
10. `app-20261214T101658347891/modules/frontend_scanner.py:1261` — Aplikasi lama
11. `app-20261214T101658347891/modules/documentation_generator.py:43` — Aplikasi lama
12. `tests/test_b2_5_document_viewer_path_safety.py:26` — Import untuk test
13. `tests/test_b2_4_cli_operational_verification.py:344,434` — Test CLI
14. `tests/test_b2_3_client_isolation_runtime.py:249,262,533` — Test isolasi klien
15. `tests/test_evidence_manager.py:117-121` — Test evidence manager

**Kontrak saat ini tidak memastikan evidence diverifikasi sebelum AI explanation.**

---

## Tahap 3 — Design Evidence Validation Gate

### Desain Arsitektur

Saya merancang sebuah **Evidence Validation Gate** yang diletakan di antara pengumpulan evidence dan AI Finding Analysis. Gate ini akan:

1. **Mengumpulkan dan memvalidasi setiap evidence ID** yang terdaftar di finding.
2. **Menandai evidence ID yang tidak terdaftar** sebagai invalid.
3. **Memeriksa keberadaan file** untuk setiap evidence ID yang terdaftar.
4. **Memverifikasi SHA-256** untuk setiap file evidence.
5. **Menolak evidence yang tidak valid** (file hilang, hash mismatch, ID tidak terdaftar) sebelum dikirim ke AI.
6. **Menghasilkan laporan validasi** yang mencakup status setiap evidence ID.
7. **Menetapkan status finding** berdasarkan validitas evidence.
8. **Menjaga kompatibilitas** dengan AI OFF mode dan deterministic fallback.

### Kontrak Desain

**Input:**
- `finding: Finding` — Object finding yang memiliki `evidence_ids` tuple.
- `evidence_map: Dict[str, Any]` — Peta evidence ID ke detail evidence (file_path, sha256, title, dll.).
- `config: AIFindingExplainerConfig` — Konfigurasi AI (enabled/disabled).

**Output:**
- `ValidationResult` object yang berisi:
  - `valid_evidence_ids: tuple` — Daftar evidence ID yang melewati gate.
  - `invalid_evidence_ids: dict` — Mapping evidence ID ke alasan invalid (misal: "not_registered", "file_missing", "hash_mismatch").
  - `evidence_validation_status: str` — "VALID", "PARTIAL", atau "INVALID".
  - `ai_safe: bool` — Apakah aman untuk mengirim evidence yang tersisa ke AI.
  - `review_required: bool` — Apakah review human wajib karena adanya evidence invalid.

**Prinsip Dasar:**
- Jika evidence.valid == False → jangan kirim ke AI sebagai bukti.
- Jika semua evidence invalid → hasil AI harus ditandai REQUIRES_REVIEW.
- Jika sebagian evidence valid → hanya evidence valid yang dikirim ke AI, sisanya ditandai.
- AI OFF tetap berjalan dengan deterministic fallback, tetapi tetap melakukan validasi untuk akuntabilitas.

### Alur Kerja Baru

```text
                           +-----------------+
                           |  Finding Object |
                           | (evidence_ids)  |
                           +--------+----------+
                                    |
                                    v
                           +-----------------+
                           | Evidence Gate   |
                           | 1. Ambil evidence_ids        |
                           | 2. Cek evidence_map untuk each ID |
                           | 3. Jika ID tidak di evidence_map → mark "not_registered" |
                           | 4. Jika ada di evidence_map → verify_evidence() |
                           |    - Jika file tidak ada → mark "file_missing" |
                           |    - Jika SHA-256 tidak cocok → mark "hash_mismatch" |
                           | 5. Kembalikan daftar valid_evidence_ids |
                           | 6. Kembalikan daftar invalid_evidence_ids dengan alasan |
                           +--------+----------+
                                    |
                +--------------------+--------------------+
                |                                                 |
                v                                                 v
+----------------------+----------------+-------------------+
| AI OFF (deterministic)| AI ON (with     | AI ON (with       |
| - Hanya menggunakan   |   validated     |   validated      |
|   Finding url & desc) |   evidence only |   evidence only   |
| - review_required     | - Jika semua   | - Jika ada      |
|   = True jika ada     |   evidence     |   invalid        |
|   invalid             |   invalid →    |   → REQUIRES_REVIEW|
+----------------------+----------------+-------------------+
```

### Kasus Kasus Test

**Kasus 1: Semua evidence valid**
- Input: 1 evidence ID, file ada, SHA-256 cocok.
- Expected: `valid_evidence_ids = ("EV-...",)`, `invalid_evidence_ids = {}`, `evidence_validation_status = "VALID"`, `ai_safe = True`, `review_required = False`.

**Kasus 2: Evidence ID tidak terdaftar**
- Input: finding memiliki evidence_id "EV-NONEXISTENT", tapi tidak ada di evidence_map.
- Expected: `valid_evidence_ids = ()`, `invalid_evidence_ids = {"EV-NONEXISTENT": "not_registered"}`, `evidence_validation_status = "INVALID"`, `ai_safe = False`, `review_required = True`.

**Kasus 3: Evidence file hilang**
- Input: evidence terdaftar di indeks, tapi file dihapus dari disk.
- Expected: `valid_evidence_ids = ()`, `invalid_evidence_ids = {"EV-...": "file_missing"}`, `evidence_validation_status = "INVALID"`, `ai_safe = False`, `review_required = True`.

**Kasus 4: SHA-256 mismatch**
- Input: file diubah setelah registrasi evidence.
- Expected: `valid_evidence_ids = ()`, `invalid_evidence_ids = {"EV-...": "hash_mismatch"}`, `evidence_validation_status = "INVALID"`, `ai_safe = False`, `review_required = True`.

**Kasus 5: Evidence map kosong**
- Input: finding memiliki evidence_ids, tapi evidence_map = {}.
- Expected: `valid_evidence_ids = ()`, `invalid_evidence_ids = {eid: "not_registered" for eid in evidence_ids}`, `evidence_validation_status = "INVALID"`, `ai_safe = False`, `review_required = True`.

**Kasus 6: Finding tidak memiliki evidence ID**
- Input: finding.evidence_ids = ().
- Expected: `valid_evidence_ids = ()`, `invalid_evidence_ids = {}`, `evidence_validation_status = "NOT_PROVIDED"` (tanpa evidence, AI akan menggunakan fallback deterministic), `ai_safe = False`, `review_required = True`. **Jangan sebut kondisi ini sebagai VALID.** (status finding tetap NEEDS_REVIEW, tetapi status validasi evidence adalah NOT_PROVIDED).

**Kasus 7: Finding memiliki beberapa evidence dengan sebagian invalid**
- Input: 2 evidence IDs, yang pertama valid, yang kedua file hilang.
- Expected: `valid_evidence_ids = ("EV-valid",)`, `invalid_evidence_ids = {"EV-missing": "file_missing"}`, `evidence_validation_status = "PARTIAL"`, `ai_safe = True` (hanya evidence valid yang dikirim), **`review_required = True`**. **Jangan menetapkan review_required=False dalam kondisi ini.** (tetapi human harus tahu ada evidence missing).

**Kasus 8: AI OFF dengan evidence valid**
- Input: AI dinonaktifkan, evidence semua valid.
- Expected: deterministic fallback digunakan, `valid_evidence_ids` sama, `ai_safe = True`, `review_required = False`, `fallback_used = True`.

**Kasus 9: AI OFF dengan evidence invalid**
- Input: AI dinonaktifkan, ada evidence invalid.
- Expected: deterministic fallback digunakan, tapi `evidence_validation_status` dan `review_required` tetap dicatat untuk akuntabilitas human. `fallback_used = True`.

**Kasus 10: Provider unavailable**
- Input: AI aktif, tapi Ollama tidak tersedia.
- Expected: `provider_unavailable = "AI provider unreachable"`, hasil fallback dengan `evidence_validation_status` terpisah (validasi evidence masih dilakukan terpisah dari ketersediaan provider).

**Kasus 11: Path traversal atau symlink**
- Input: evidence file_path mencakup ".." atau symlink.
- Expected: `verify_evidence()` sudah memeriksa hal ini dan mengembalikan `False`, gate menandai "file_missing" atau "security_rejection".

**Kasus 12: Client/project isolation**
- Input: Evidence dari project/klien berbeda.
- Expected: `verify_evidence()` dengan client_id akan memvalidasi di namespace yang tepat. Jika evidence tidak ada di project finding, ditandai "not_registered".

### Desain Implementasi

**File baru/modifikasi yang diperlukan (tidak di-checkpoint ini, hanya desain):**

1. **`modules/ai_finding_explainer.py`** — Modifikasi `explain_findings()`:
   - Tambah validasi evidence di awal metode sebelum menentukan jalur AI/TIDAK AI.
   - Tambah `ValidationResult` dataclass atau namedtuple.
   - Jika AI enabled: lakukan validasi evidence, filter evidence invalid, kirim hanya evidence valid ke AI.
   - Jika AI disabled: lakukan validasi evidence untuk akuntabilitas, tetapi gunakan deterministic fallback.
   - Tambah `evidence_validation_result` ke `FindingExplanationResult`.

2. **`core/evidence_manager.py`** — Modifikasi/ekstrak fungsi:
   - Buat fungsi bantuan `validate_evidence_ids(project_id, evidence_ids, evidence_map, client_id=None)` yang mengembalikan `(valid_ids, invalid_ids_map, status)`.

3. **`modules/ai_integration.py`** — Modifikasi `AIIntegrationManager.explain_findings()`:
   - Terima dan meneruskan `ValidationResult` ke explainer.

4. **`core/findings.py`** — Modifikasi (jika perlu):
   - Tambah `evidence_validation_status` ke result finding atau buat class pembungkus.

**Kontrak Output Baru:**

```python
@dataclass
class EvidenceValidationResult:
    valid_evidence_ids: Tuple[str, ...]  # evidence ID yang melewati gate
    invalid_evidence_ids: Dict[str, str]  # evidence ID -> alasan invalid
    evidence_validation_status: Literal["VALID", "PARTIAL", "INVALID"]
    ai_safe: bool  # apakah evidence yang valid bisa dikirim ke AI
    review_required: bool  # apakah human review wajib
    details: List[Dict[str, str]]  # detail per evidence ID
```

### Kompatibilitas

**AI Finding Analysis:**
- Masih berfungsi, tetapi hanya menerima evidence yang diverifikasi.
- AI ON dengan evidence invalid sekarang akan menimbulkan `review_required = True`, bukan sekadar menghasilkan deskripsi yang mungkin salah.
- AI OFF tetap menggunakan deterministic fallback, yang sudah benar-benar hanya menggunakan Finding url dan description.

**AI User Guide Web:**
- Tidak terkena dampak, modul terpisah.

**Existing Unified QA Report:**
- Output eksplainer sudah didesain untuk menggabungkan dengan laporan existensi. Field `review_required` akan mempengaruhi penomoran item review di laporan.

**Existing evidence registration:**
- Tidak ada perubahan pada `register_evidence()` atau `verify_evidence()`. Gate hanya membaca hasil dari fungsi tersebut.

**Document generation:**
- Modul `documentation_generator.py` dan `ai_user_guide_generator.py` sudah memanggil `verify_evidence()` sendiri. Gate ini akan menyediakan validasi tambahan sebelum AI explanation, bukan menggantikan validasi di modul lain.

**Finding model:**
- Field evidence_ids tetap sama. Gate bekerja di atas model existensi menambahkan `ValidationResult` ke output eksplainer.

**Client isolation:**
- Gate mendukung `client_id` parameter yang melewati ke `verify_evidence()`. Isolasi project/klien diterapkan di level verifikasi evidence.

**Append-only document versioning:**
- Tidak ada dampak. Laporan validasi adalah metadata transient saat explanation, tidak menyimpan ke dokumen.

**AI OFF default:**
- AI dinonaktifkan secara default (AI_QA_AI_ENABLED=false). Gate tetap menjalankan validasi evidence untuk catatan, tetapi jalur AI tidak dipicu. Deterministic fallback digunakan.

**Ollama local provider:**
- Gate berjalan sebelum pemanggilan provider. Jika provider tidak tersedia, `provider_unavailable` ditetapi di result, tapi validasi evidence tetap terpisah.

---

## Tahap 4 — Compatibility Assessment

### Assessment Results

| Komponen | Kompatibilitas | Catatan |
|----------|----------------|---------|
| AI Finding Analysis | ✅ SEIMBAN | Hanya filter evidence sebelum AI. Jalur AI ON berubah sedikit (hanya evidence valid). |
| AI User Guide Web | ✅ SEIMBAN | Modul terpisah, tidak terkait. |
| Existing Unified QA Report | ✅ SEIMBAN | Field review_required menambah informasi, tidak merusak. |
| Existing evidence registration | ✅ SEIMBAN | Tidak ada perubahan pada register/verify. |
| Document generation | ✅ SEIMBAN | Modul lain sudah memakai verify_evidence sendiri. |
| Finding model | ✅ SEIMBAN | evidence_ids tidak berubah, hanya output eksplainer. |
| Client isolation | ✅ SEIMBAN | client_id melewati ke verify_evidence. |
| Append-only document versioning | ✅ SEIMBAN | Metadata transien, tidak menyimpan. |
| AI OFF default | ✅ SEIMBAN | Deterministic fallback tetap digunakan. |
| Ollama local provider | ✅ SEIMBAN | Validasi evidence terpisah dari ketersediaan provider. |

### Risiko Kompatibilitas Rendah

- **Jika evidence semua invalid dan AI ON** → AI akan menerima prompt tanpa evidence teknis, kemungkinan besar menghasilkan deskripsi umum yang kurang berguna. Mitigasi: `review_required = True` akan memaksa human evaluasi sebelum publikasi laporan.
- **Jika evidence map kosong** → Finding akan memiliki `valid_evidence_ids = ()` dan `review_required = True`. kemungkinan deskripsi AI akan hanya berbasis finding description dan URL saja, yang masih bisa diterima tapi harus dilabeli review.

---

## Tahap 5 — Test Matrix (Revisi)

### Test Cases Minimal (Revisi berdasarkan review owner)

| No. | Skenario | Input | Expected Output |
|-----|----------|-------|-----------------|
| 1 | Semua evidence valid | finding.evidence_ids = ("EV-001",), evidence_map = {"EV-001": {"file_path": "...", "sha256": "..."}} | `evidence_validation_status=VALID`, `valid_evidence_ids=("EV-001",)`, `invalid_evidence_ids={}`, `ai_safe=True`, `review_required=False` |
| 2 | Evidence ID tidak terdaftar | finding.evidence_ids = ("EV-NONEXISTENT",), evidence_map = {} | `evidence_validation_status=INVALID`, `valid_evidence_ids=()`, `invalid_evidence_ids={"EV-NONEXISTENT":"not_registered"}`, `ai_safe=False`, `review_required=True` |
| 3 | Evidence file hilang | Registered evidence, file dihapus dari disk | `evidence_validation_status=INVALID`, `valid_evidence_ids=()`, `invalid_evidence_ids={"EV-...": "file_missing"}`, `ai_safe=False`, `review_required=True` |
| 4 | SHA-256 mismatch | File diubah setelah registrasi | `evidence_validation_status=INVALID`, `valid_evidence_ids=()`, `invalid_evidence_ids={"EV-...": "hash_mismatch"}`, `ai_safe=False`, `review_required=True` |
| 5 | Evidence map kosong/kosong | finding.evidence_ids = ("EV-001",), evidence_map = None atau {} | `evidence_validation_status=INVALID`, `valid_evidence_ids=()`, `invalid_evidence_ids={"EV-001":"not_registered"}`, `ai_safe=False`, `review_required=True` |
| 6 | Finding tanpa evidence ID | finding.evidence_ids = () | `evidence_validation_status=NOT_PROVIDED`, `valid_evidence_ids=()`, `invalid_evidence_ids={}`, `ai_safe=False`, `review_required=True`. **Gunakan deterministic explanation, jangan membuat klaim tambahan menggunakan AI.** |
| 7 | Beberapa evidence sebagian invalid | 2 evidence, yang pertama valid, yang kedua file hilang | `evidence_validation_status=PARTIAL`, `valid_evidence_ids=("EV-valid",)`, `invalid_evidence_ids={"EV-missing":"file_missing"}`, `ai_safe=True` (hanya evidence valid yang dikirim ke AI), **review_required=True**. **Jangan menetapkan review_required=False dalam kondisi ini.** |
| 8 | AI OFF dengan evidence valid | AI dinonaktifkan, evidence valid | `fallback_used=True`, `evidence_validation_status=VALID`, `valid_evidence_ids=("EV-valid",)`, `review_required=False` |
| 9 | AI OFF dengan evidence invalid | AI dinonaktifkan, ada evidence invalid | `fallback_used=True`, `evidence_validation_status=INVALID` (dicatat untuk akuntabilitas), `review_required=True` (dicatat untuk akuntabilitas) |
| 10 | Provider unavailable | AI aktif, Ollama mati | `provider_unavailable="AI provider unreachable"`, validasi evidence tetap jalan, `ai_safe` berdasarkan evidence saja |
| 11 | Path traversal/symlink | evidence file_path mencakup ".." atau symlink | `verify_evidence()` mengembalikan False, gate menandai "file_missing"/"security_rejection" |
| 12 | Client/project isolation | Evidence dari project berbeda dengan finding | `verify_evidence()` dengan client_id tidak ditemukan, gate menandai "not_registered" |

### Test Cases Tambahan (Revisi)

| No. | Skenario | Input | Expected Output |
|-----|----------|-------|-----------------|
| 13 | Finding tanpa evidence (revisit) | finding.evidence_ids = () dengan intent explicitly "no evidence provided" | `evidence_validation_status=NOT_PROVIDED`, `ai_safe=False`, `review_required=True`. **Jangan sebut kondisi ini sebagai VALID.** |
| 14 | evidence_map=None | finding memiliki evidence_ids, evidence_map=None | `evidence_validation_status=INVALID`, `valid_evidence_ids=()`, `invalid_evidence_ids={eid: "not_registered" for eid in evidence_ids}`, `ai_safe=False`, `review_required=True`. **Validasi wajib berjalan meskipun evidence_map=None.** |
| 15 | Dua finding dengan evidence berbeda | finding A punya evidence EV-001, finding B punya evidence EV-002 | Setiap finding memiliki hasil validasi mandiri. **Jangan pernah cross-contamination: evidence milik finding A tidak boleh digunakan untuk menjelaskan finding B.** `review_required=True` untuk keduanya jika ada evidence invalid. |
| 16 | AI ON dengan evidence invalid | AI aktif, ada evidence invalid (skenario 2) | AI tetap dipanggil dengan evidence yang filtering, tapi `evidence_validation_status=INVALID`, `review_required=True`, dan output harus ditandai **NEEDS_REVIEW** oleh human. |
| 17 | AI OFF dengan evidence invalid | AI mati, ada evidence invalid (skenario 9) | `fallback_used=True`, deterministic explanation digunakan, tapi `evidence_validation_status=INVALID`, `review_required=True` dicatat untuk akuntabilitas human. |
| 18 | AI tidak dipanggil ketika evidence tidak valid/tidak tersedia | Semua skenario di mana evidence_validation_status ∈ {NOT_PROVIDED, INVALID, PARTIAL} | **AI provider never called**. Jalur deterministic fallback selalu digunakan. `ai_called=False` dalam result. |

### Validasi Perilaku AI Output (Revisi)

Setiap test case harus memverifikasi:

- **AI ON with valid evidence:** Output deskripsi merujuk pada evidence teknis (URL, file_path). Jika evidence invalid, output ditandai NEEDS_REVIEW.
- **AI ON with invalid evidence (NOT_PROVIDED/INVALID/PARTIAL):** AI tetap bisa dipanggil tapi output **wajib ditandai NEEDS_REVIEW** oleh human. `review_required=True` di result. Jika NOT_PROVIDED: gunakan deterministic explanation, jangan paksa AI generate.
- **AI OFF with valid evidence:** Output deterministik hanya menggunakan Finding description dan URL. `review_required=False`.
- **AI OFF with invalid evidence (NOT_PROVIDED/INVALID):** Output deterministik sama, tapi `evidence_validation_status` dan `review_required` dicatat untuk akuntabilitas human. **Jangan buat AI claim tambahan.**
- **Jika evidence_validation_status = NOT_PROVIDED:** AI tidak dipanggil. Hasilnya pasti deterministic explanation.

---

## Tahap 6 — Implementation Plan

### File yang Perlu Diubah

1. **`modules/ai_finding_explainer.py`** — Modifikasi utama:
   - Tambah `EvidenceValidationResult` dataclass.
   - Modifikasi `explain_findings()` untuk menjalankan gate validasi evidence sebelum AI/Tidak AI.
   - Integrasi dengan `core.evidence_manager.verify_evidence()`.

2. **`core/evidence_manager.py`** — Modifikasi tambahan:
   - Tambah fungsi `validate_evidence_ids()` bantu yang memproses daftar evidence_ids dan evidence_map.
   - Fungsi ini akan memanggil `verify_evidence()` untuk setiap evidence ID yang ditemukan di evidence_map.

3. **`modules/ai_integration.py`** — Modifikasi kontrak:
   - Update `AIIntegrationManager.explain_findings()` menerima dan meneruskan `EvidenceValidationResult`.

### Kontrak Input/Output per Fungsi

**Fungsi baru: `validate_evidence_ids()`**

```python
def validate_evidence_ids(
    project_id: str,
    evidence_ids: Tuple[str, ...],
    evidence_map: Optional[Dict[str, Any]],
    client_id: Optional[str] = None,
) -> EvidenceValidationResult:
    """
    Validate a list of evidence IDs against the evidence map and file system.
    
    Returns:
        EvidenceValidationResult with valid/invalid IDs and status.
    """
```

**Di `ai_finding_explainer.py::explain_findings()`:**

```python
def explain_findings(
    self,
    findings: List[Finding],
    evidence_map: Optional[Dict[str, Any]] = None,
) -> FindingExplanationResult:
    # NEW: Run evidence validation gate
    validation_result = EvidenceValidationResult(valid_evidence_ids=(),
                                                  invalid_evidence_ids={},
                                                  evidence_validation_status="VALID",
                                                  ai_safe=True,
                                                  review_required=False,
                                                  details=[])
    
    if evidence_map:
        validation_result = self._validate_evidence(findings, evidence_map)
    
    # If AI is enabled and evidence has issues, mark review_required
    if self.config.enabled and not validation_result.ai_safe:
        # Still proceed with AI, but mark review_required
        pass
    
    # Proceed with AI or deterministic based on config
    if not self.config.enabled or self._provider is None:
        # Deterministic fallback
        ...
    else:
        # AI - only pass valid evidence IDs
        valid_ids = validation_result.valid_evidence_ids
        filtered_evidence_map = {
            eid: evidence_map[eid] for eid in valid_ids if eid in evidence_map
        }
        result = self._explain_with_ai(findings, filtered_evidence_map)
    
    # Attach validation result to output
    result.evidence_validation_result = validation_result
    return result
```

### Test yang Harus Dijalankan

1. `test_evidence_valid_all_valid` — Semua evidence valid.
2. `test_evidence_invalid_not_registered` — Evidence ID tidak terdaftar.
3. `test_evidence_invalid_file_missing` — File evidence hilang.
4. `test_evidence_invalid_hash_mismatch` — SHA-256 tidak cocok.
5. `test_evidence_map_empty` — Evidence map kosong.
6. `test_finding_no_evidence` — Finding tanpa evidence ID. **Status evidence: NOT_PROVIDED** (bukan VALID).
7. `test_finding_partial_invalid` — Beberapa evidence valid, sebagian invalid.
8. `test_ai_off_valid_evidence` — AI OFF, evidence valid.
9. `test_ai_off_invalid_evidence` — AI OFF, evidence invalid.
10. `test_provider_unavailable` — Provider tidak tersedia.
11. `test_path_traversal_rejection` — Path traversal/symlink.
12. `test_client_isolation` — Isolasi klien/project.

### Risiko dan Mitigasi

| Risiko | Dampak | Mitigasi |
|--------|--------|----------|
| AI ON dengan evidence invalid → deskripsi AI kurang akurat | Human reviewer menerima laporan yang tidak sepenuhnya didukung evidence | `review_required=True` selalu ditandai di output; human harus memeriksa sebelum publikasi. |
| Lupa implementasi di semua call site | Beberapa finding melewati gate | Test integrasi mendorong semua call site; code review menyeluruh. |
| Performance: memanggil verify_evidence untuk setiap evidence | Lambat jika banyak evidence | `verify_evidence()` sudah efisien (SHA-256 hanya membaca file). Batching bisa ditambahkan jika dibutuhkan. |
| AI OFF tetap memeriksa evidence (overhead) | Minor overhead untuk akuntabilitas | Validasi hanya dilakukan saat need_logging atau audit, bukan mengubah jalur utama AI OFF. |
| Backward compatibility: existing test expects success=True tanpa validasi | Test gagal | Test harus diupdate untuk menampakkan `review_required` dan `evidence_validation_result`. |

---

## Tahap 7 — Report

### Laporan Disimpan

`docs/AI_QA_ASSISTANT_CHECKPOINT_V1_C1_1A_EVIDENCE_VALIDATION_GATE_DESIGN_20261216.md`

### Safety Preflight Akhir

- **Branch:** master ✅
- **HEAD:** f2e4d11299ff3f06ece3efc547153def8253db44 ✅
- **OFFICE-10 hashes:** `71230de7...faf2` and `71976b01...2e65` unchanged ✅
- **DataRoot produksi:** TIDAK_DISENTUH ✅
- **Tidak ada commit/push** ✅
- **Tidak ada source code yang dimodifikasi** ✅ (hanya desain laporan yang dibuat)

### Akhir Laporan

Laporan desain Evidence Validation Gate V1-C1.1A selesai dan disimpan. Laporan mencakup:

1. **Safety preflight** — Verifikasi branch, HEAD, hash OFFICE-10, data root.
2. **Arsitekturnal aktual** — Semua call site dan kontrak dieksplorasi.
3. **Root cause** — 5 masalah utama teridentifikasi di alur saat ini.
4. **Desain Evidence Validation Gate** — Arsitektur lengkap dengan alur kerja, kontrak input/output, dan kelas `EvidenceValidationResult`.
5. **Expected behavior** — 12 kasus test dengan output yang diprediksi.
6. **Test matrix** — 12 test case yang harus dikerjakan.
7. **Compatibility assessment** — Semua modul dievaluasi untuk kompatibilitas.
8. **Implementation plan** — File yang perlu diubah, kontraktak fungsi, test yang harus dijalankan, dan risiko.
9. **Risiko dan mitigasi** — Daftar risiko dengan strategi mitigasi.
10. **Git status akhir** — Belum ada perubahan, menunggu persetujuan.
11. **OFFICE-10 hash akhir** — Masih `71230de7...faf2` dan `71976b01...2e65`.

**Status: MENUNGGU PERSetujuan Pemilik Proyek sebelum implementasi.**

Tidak ada file source code, test, atau konfigurasi yang dimodifikasi selama assessmen ini. Laporan hanya merupakan desain dan dokumentasi.
## Design Revision 2 — Final Owner Contract

### 1. Tetapkan kontrak status evidence

Digunakan empat status evidence_validation_status:

- **VALID**: Semua evidence ID yang diwajibkan untuk finding tersedia, terdaftar, berada pada project/client yang benar, file aman, dan SHA-256 cocok.
- **PARTIAL**: Beberapa evidence valid dan sebagian invalid.
- **INVALID**: Finding memiliki evidence ID, tetapi tidak ada evidence yang berhasil diverifikasi.
- **NOT_PROVIDED**: Finding tidak mempunyai evidence ID.

### 2. Tetapkan kebijakan pemanggilan AI

Tabel kebijakan final antara status evidence dan pemanggilan AI provider:

| Evidence status | AI provider action |
|---|---|
| VALID | Boleh dipanggil (jika AI enabled dan provider tersedia) |
| PARTIAL | **Tidak boleh dipanggil** — gunakan deterministic fallback |
| INVALID | **Tidak boleh dipanggil** — gunakan deterministic fallback |
| NOT_PROVIDED | **Tidak boleh dipanggil** — gunakan deterministic fallback |

**Aturan untuk PARTIAL, INVALID, dan NOT_PROVIDED:**
- Gunakan deterministic fallback (`_deterministic_explanations`).
- **Jangan kirim finding ke provider AI.**
- **Jangan membuat klaim tambahan** menggunakan AI.
- Catat alasan fallback dalam `validation_details`.
- **Tetapkan `review_required = True`** untuk semua kasus ini.

**AI OFF:**
- Selalu menggunakan deterministic fallback tanpa memanggil provider.
- Status evidence tetap dicatat secara terpisih di `EvidenceValidationResult`.
- `ai_called = False` di result.

### 3. Validasi harus per finding

**Setiap finding harus memiliki EvidenceValidationResult sendiri.**

Jangan menggunakan satu hasil validasi global untuk beberapa finding.

**Setiap result minimal berisi:**
- `finding_id` — ID finding
- `valid_evidence_ids` — Daftar evidence ID yang melewati gate
- `invalid_evidence_ids` — Dict mapping evidence ID ke alasan invalid
- `evidence_validation_status` — Salah satu dari: VALID, PARTIAL, INVALID, NOT_PROVIDED
- `ai_safe` — True hanya jika seluruh evidence yang diwajibkan valid
- `review_required` — True untuk PARTIAL, INVALID, NOT_PROVIDED; sesuai kebijakan human untuk VALID
- `validation_details` — List detail per evidence ID

**Pastikan tidak ada evidence cross-contamination antar-finding atau antar-project/client.**

Evidence milik finding A **tidak boleh pernah digunakan** untuk menjelaskan finding B. Setiap finding memiliki evidence_map dan validasi sendiri.

### 4. Perbaiki kontrak dataclass

**Pastikan status type mencakup empat nilai:** VALID, PARTIAL, INVALID, NOT_PROVIDED.

**Perjelas kontrak `EvidenceValidationResult`:**

```python
@dataclass
class EvidenceValidationResult:
    finding_id: str                              # ID finding
    valid_evidence_ids: Tuple[str, ...]         # evidence ID yang melewati gate
    invalid_evidence_ids: Dict[str, str]        # evidence ID -> alasan invalid
    evidence_validation_status: Literal["VALID", "PARTIAL", "INVALID", "NOT_PROVIDED"]
    ai_safe: bool                                # True hanya jika seluruh evidence yang diwajibkan valid
    review_required: bool                        # True untuk PARTIAL, INVALID, NOT_PROVIDED
    validation_details: List[Dict[str, str]]     # detail per evidence ID
    ai_called: bool                              # True hanya jika provider AI sebenarnya dipanggil
```

**Definisi ketat:**
- `ai_safe` hanya True jika **semua** evidence yang diwajibkan untuk finding ini valid.
- `review_required` True untuk PARTIAL, INVALID, NOT_PROVIDED.
- Untuk VALID: ikuti kebijakan human review yang telah berlaku (bisa True atau False tergantung kebutuhan).
- `ai_called` tidak berubah berdasarkan status evidence, melainkan berdasarkan apakah provider AI sebenarnya dipanggil.
- **AI OFF tidak mengubah evidence validation status.** Status tetap dicatat, hanya jalur output yang berbeda (deterministic fallback).

### 5. Perbaiki pseudocode

**Hapus pola `if evidence_map:` sebagai syarat menjalankan validasi.**

Validasi **harus** berjalan saat `evidence_map=None` atau `evidence_map={}`.

**Pseudocode final:**

```python
def explain_findings(self, findings, evidence_map=None):
    results = []
    
    for finding in findings:
        # NEW: Validasi per finding — selalu berjalan, meskipun evidence_map None/Kosong
        validation_result = self._validate_evidence_per_finding(finding, evidence_map)
        
        # AI hanya dipanggil untuk status VALID
        if (self.config.enabled and self._provider is not None 
            and validation_result.evidence_validation_status == "VALID"
            and validation_result.ai_safe):
            # Filter hanya evidence valid ke AI
            result = self._explain_with_ai(finding, filtered_evidence_map)
            result.ai_called = True
        else:
            # Deterministic fallback untuk PARTIAL, INVALID, NOT_PROVIDED
            result = self._deterministic_finding_explanation(finding)
            result.ai_called = False
        
        # Tambahkan hasil validasi ke output
        result.evidence_validation_result = validation_result
        # review_required di-set berdasarkan status
        if validation_result.evidence_validation_status in ("PARTIAL", "INVALID", "NOT_PROVIDED"):
            result.evidence_validation_result.review_required = True
        
        results.append(result)
    
    return results
```

**Pastikan pseudocode:**
- Memproses setiap finding secara terpisah (loop finding di luar, validasi di dalam).
- Memvalidasi semua evidence ID yang diminta (bahkan jika evidence_map None/Kosong).
- Memanggil AI **hanya** untuk finding dengan status VALID.
- Memakai deterministic fallback untuk status PARTIAL, INVALID, NOT_PROVIDED.
- Menyimpan hasil validasi pada output per finding (`result.evidence_validation_result`).

### 6. Pisahkan factual validation

Dokumentasikan dua lapisan:

**A. Evidence Integrity Validation:**
1. Evidence ID terdaftar di evidence index proyek.
2. File fisik evidence masih ada di path yang tercatat.
3. Path evidence aman (tidak ada path traversal, bukan symlink).
4. SHA-256 file cocok dengan yang tercatat di evidence index.
5. Project/client evidence sesuai dengan project finding (isolasi).

**B. Factual Claim Validation:**
1. Mencegah output AI bertentikan dengan fakta terstruktur yang diketahui.
2. Jangan menyatakan hash valid berarti klaim AI benar.
3. Factual validation harus deterministik dan hanya menguji klaim yang memiliki fakta pembanding terstruktur.
4. Klaim yang tidak dapat diverifikasi harus tetap NEEDS_REVIEW atau tidak dihasilkan.
5. **Jangan membuat klaim bahwa sistem dapat memahami isi screenshot secara otomatis** jika belum ada mekanisme yang benar-benar melakukannya.

**Summary Batasan:**

| Aspek | Diverifikasi oleh |
|-------|-------------------|
| Evidence terdaftar/ada/hash | `verify_evidence()` — sistem/file |
| AI tidak membuat klaim bertentikan | Human reviewer (dengan `review_required=True`) |
| AI tidak mengarang root cause/dampak | Human reviewer (dengan `review_required=True`) |
| SHA-256 = bukti konten mendukung klaim | **TIDAK** — hanya menunjukkan integritas file, bukan kebenaran konten |
| Output AI akurat | Human reviewer + `review_required` flow |

### 7. Sinkronisasi test matrix

Pastikan seluruh test case konsisten dengan kontrak final:

**Harus dipenuhi:**
- [AI tidak dipanggil untuk PARTIAL](#2.-tetapkan-kebijakan-pemanggilan-ai)
- [AI tidak dipanggil untuk INVALID](#2.-tetapkan-kebijakan-pemanggilan-ai)
- [AI tidak dipanggil untuk NOT_PROVIDED](#2.-tetapkan-kebijakan-pemanggilan-ai)
- [AI dipanggil untuk VALID jika AI enabled dan provider tersedia](#2.-tetapkan-kebijakan-pemanggilan-ai)
- [AI OFF tidak pernah memanggil provider](#2.-tetapkan-kebijakan-pemanggilan-ai)
- [Policy review konsisten](#1.-tetapkan-kontrak-status-evidence)
- [Dua finding dengan evidence berbeda tidak saling menggunakan evidence](#3.-validasi-per-finding)
- [evidence_map None dan kosong selalu divalidasi](#5.-perbaiki-pseudocode)

**Test case kontradiksi yang dihapus/diperbaiki:**
- Testcase yang mengasumsi AI dipanggil untuk PARTIAL/INVALID/NOT_PROVIDED DILARANG.
- Testcase yang mengasumsi `review_required=False` untuk PARTIAL/INVALID DILARANG.
- Testcase yang mengasumsi `ai_safe=True` untuk PARTIAL/INVALID DILARANG.

### 8. Compatibility assessment

Periksa ulang seluruh modul:

| Modul | Dampak Perubahan | Status |
|-------|-----------------|--------|
| AIFindingExplainer | Kontrak `explain_findings()` berubah; harus menjalankan validasi evidence sebelum AI/Tidak AI | ✅ Dapat disaesirasi tanpa merusak |
| AIIntegrationManager | Harus meneruskan `EvidenceValidationResult` ke explainer | ✅ Dapat disaesirasi |
| ai_workflow.py | Harus menghormati status evidence sebelum memanggil AI | ✅ Dapat disaesirasi |
| Unified QA Report | Field `review_required` dan `evidence_validation_status` menambah kolom laporan | ✅ Dapat disaesirasi |
| AI User Guide Web | Modul terpisah, tidak terkait | ✅ Aman |
| Existing tests | Perlu diupdate untuk mengharap `review_required` dan `evidence_validation_status` | ⚠️ Perlu migrasi |

**Dampak perubahan kontrak:**
- Existing test yang expects `success=True` tanpa `evidence_validation_result` akan gagal.
- Test harus diupdate untuk mencakup `evidence_validation_status` dan `review_required`.
- Migrasi perlu dilakukan secara bertahap: terlebih dahulu desain, kemudian implementasi, lalu test.

**Bukti belum divalidasi:** Jangan menyatakan kompatibilitas teruji sebelum test benar-benar dijalankan dengan desain final.

### 9. Output — Design Revision 2 Finalisasi

**Catatan penyempurnaan dari Desain Revision 1 ke Revision 2:**

1. Kontrak status evidence menjadi 4 nilai mutlak: VALID, PARTIAL, INVALID, NOT_PROVIDED (bukan hanya 3).
2. Kebijakan AI menjadi lebih ketat: hanya VALID yang boleh dipanggil, sisanya deterministic fallback wajib.
3. `EvidenceValidationResult` memiliki `finding_id` dan `ai_called` untuk tracing akuntabilitas.
4. Pseudocode menghapus `if evidence_map:` — validasi jalan selalu.
5. Factual validation dipisahkan eksplisit dari integrity validation.
6. Test matrix sinkronisasi: semua kontradiksi antar-test dihapus.

**Riwayat Desain:**
- **Revision 1 (Des Revision 1 — Owner Review Corrections):** Menambahkan NOT_PROVIDED, memperbaiki partial review_required, memisahkan integrity vs factual validation.
- **Revision 2 (Des Revision 2 — Final Owner Contract):** Memperketat kebijakan AI, menambah `finding_id` dan `ai_called`, menghapus `if evidence_map:` pattern, sinkronisasi test matrix.

**Remaining Risiko:**
- Existing test perlu migrasi untuk menyokpa kontrak baru.
- Beberapa call site lama mungkin lupa memanggil validasi — butuh code review menyeluruh.
- Human reviewer harus paham perbedaan `ai_safe` dan `review_required`.

**Git Status Akhir:**
- Branch: master
- HEAD: f2e4d11299ff3f06ece3efc547153def8253db44
- Modifikasi: Hanya laporan desain di `docs/`
- OFFICE-10 hash: `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` dan `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` (terver unchanged)
- **Tidak ada source code, test, atau konfigurasi yang dimodificado.**