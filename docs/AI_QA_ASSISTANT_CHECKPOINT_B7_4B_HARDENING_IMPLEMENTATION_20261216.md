# AI QA Assistant — Checkpoint B7-4B: Hardening Implementation (G12, G14, G15)

| Field | Value |
|---|---|
| Date | 2026-12-16 (Asia/Jakarta) |
| Phase / task | B7-4B — Hardening Implementation (G12, G14, G15) |
| Mode | IMPLEMENTATION + TARGETED REGRESSION |
| Status | **PASS** — G12, G14, G15 implemented and verified (mock) |
| Protocol | OpenCode Working Protocol v1.1 |
| Repository | `C:\Users\rbz-01-pc\Projects\AI-QA-Assistant` |
| Branch / HEAD | `master` / `f2e4d11299ff3f06ece3efc547153def8253db44` (sama dengan `origin/master`) |
| Primary reference | `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_4A_HARDENING_READINESS_20261216.md` |
| Related checkpoint | `docs/AI_QA_ASSISTANT_CHECKPOINT_B7_3D_AI_USER_GUIDE_ACCEPTANCE_CLOSURE_20261216.md` |
| Official design | `docs/AI_QA_ASSISTANT_CHECKPOINT_AI_WORKFLOW_INTEGRATION_DESIGN_20261215.md` §15, §16.1, §18 |
| Files changed | `core/ai_provider.py` (modified); `core/document_manager.py` (modified); `modules/ai_user_guide_generator.py` (modified); `tests/test_b7_4_ai_hardening.py` (new) |
| Files deliberately not changed | `agent.py`, `modules/ai_workflow.py`, `core/evidence_manager.py`, `core/security.py`, `core/document_viewer.py`, `tests/test_b2_5_document_viewer_path_safety.py`, `core/test_execution_engine.py` (D-2) |
| Backup | `backups/before_b7_4b_20261216_102405/` + `SHA256_MANIFEST.txt`, verified match before editing |
| Test commands executed | `pytest tests/test_b7_4_ai_hardening.py`; targeted regression batch; `tools/run_tests_isolated.py` |
| Next checkpoint recommendation | B7-5 (live provider + E2E, G17/G18) — BLOCKED until runtime available + user approval |

---

## 1. Baseline Git State

Sebelum perubahan, `git status` dan HEAD diverifikasi:

| Item | Nilai |
|---|---|
| Branch | `master` |
| HEAD | `f2e4d11299ff3f06ece3efc547153def8253db44` |
| origin/master | `f2e4d11299ff3f06ece3efc547153def8253db44` (sama dengan HEAD) |
| Ahead / behind | 0 / 0 |
| Modified tracked (sebelum) | 13 berkas (pre-existing, tidak diubah oleh B7-4B) |
| Staged | 0 |
| Untracked (sebelum) | 229 berkas |

Tidak ada perubahan tidak terduga. Baseline cocok dengan B7-4A. Seluruh 13 berkas tracked yang sudah dimodifikasi sebelumnya dan semua berkas untracked existing dipertahankan.

---

## 2. Backup Paths and Hash Verification

Backup dibuat sebelum edit apa pun:

| Item | Nilai |
|---|---|
| Direktori backup | `backups/before_b7_4b_20261216_102405/` |
| Berkas yang dibackup | `core/ai_provider.py`, `core/document_manager.py`, `modules/ai_user_guide_generator.py` + `SHA256_MANIFEST.txt` |
| SHA-256 `core/ai_provider.py` | `568f7d333f27f77f1b47ddcea74b5e0f19f61ea5aa54d8d4e4827b5d041c80c3` (cocok) |
| SHA-256 `core/document_manager.py` | `aae2220423228838e7b29f72c73578d14ffca26c1b4f7552e734e2863501ae23` (cocok) |
| SHA-256 `modules/ai_user_guide_generator.py` | `6d61f542f267eb0bda8a230a0ca1b0a3e8f15cfcb1684a7549331ec0dbd6cf5a` (cocok) |

Backup tidak menimpa atau menghapus direktori backup lama (termasuk `backups/before_b7_3b_20261215_171450/` dan `backups/before_b7_3d_20261216_095944/`). Tidak ada secret, credential, virtual environment, DataRoot, atau data klien yang disertakan.

---

## 3. Exact Files Changed

| Berkas | Perubahan | Kriteria |
|---|---|---|
| `core/ai_provider.py` | Tambah `CircuitBreaker` class (closed/open/half-open, threshold N=3, cooldown, thread-safe); tambah `_AI_NETWORK_GUARD_ENABLED` flag + `ai_network_request_allowed()` + `_safe_urlopen`/`_safe_build_opener` wrappers; integrasi circuit breaker ke `OllamaProvider.generate` dan `OpenRouterProvider._request`; gunakan `_safe_build_opener`/`_safe_urlopen` di provider | G12, G14 |
| `core/document_manager.py` | Tambah `_manifest_locks` + `_get_manifest_lock()` (threading.Lock per dokumen); tambah `idempotency_key` parameter ke `create_document` dan `create_version`; locking pada `create_version` read-modify-write; idempotensi scan sebelum membuat versi/dokumen baru | G15 |
| `modules/ai_user_guide_generator.py` | Tambah `idempotency_key` parameter ke `create_user_guide_web_draft`; teruskan ke `create_document`/`create_version` | G15 |
| `tests/test_b7_4_ai_hardening.py` | **Baru** — 18 tes G12/G14/G15 | G12, G14, G15 |

Tidak ada dependensi baru (hanya stdlib: `threading`, `time`).

---

## 4. G12 Implementation and Test Evidence

### G12 — AI disabled → no outbound network connection (socket guard)

**Implementasi** (`core/ai_provider.py`):
- `set_ai_network_guard(enabled)` — mengaktifkan/menonaktifkan guard tingkat modul.
- `ai_network_request_allowed(config)` — mengembalikan `False` saat AI disabled dan guard aktif.
- `_safe_urlopen(request, config, timeout)` — wrapper di sekitar `urllib.request.urlopen`; menolak panggilan saat AI disabled dengan `AIProviderUnavailable("AI dinonaktifkan; koneksi jaringan keluar tidak diizinkan.")`.
- `_safe_build_opener(*handlers, config)` — wrapper di sekitar `urllib.request.build_opener`; mengembalikan opener yang menegakkan guard pada setiap `.open()`.
- `OllamaProvider.status()` dan `.generate()` menggunakan `_safe_build_opener` dengan `config=self.config`.
- `OpenRouterProvider._request()` menggunakan `_safe_urlopen` dengan `config=self.config`.

Guard adalah **narrowly scoped**: hanya mempengaruhi transport AI (Ollama/OpenRouter via `urllib.request`), tidak memblokir jaringan untuk seluruh aplikasi, tidak monkey-patch socket secara global.

**Bukti uji** (`tests/test_b7_4_ai_hardening.py::G12NetworkIsolationTests`, 4 tes, semua PASS):
- `test_create_provider_returns_none_when_disabled` — `create_provider(AIConfig(enabled=False))` mengembalikan `None`.
- `test_ai_disabled_no_provider_created` — AI OFF tidak membuat provider (patch `create_provider` dengan `AssertionError` tidak terpanggil).
- `test_ai_disabled_blocks_network_transport` — `OllamaProvider` dan `OpenRouterProvider` dengan `enabled=False` menolak `generate()` dengan `AIProviderUnavailable`.
- `test_ai_enabled_mock_provider_works` — AI enabled dengan mock provider masih berfungsi.

---

## 5. G14 Circuit Breaker Design and State Transition Tests

### G14 — Timeout, oversized response, malformed JSON, circuit breaker

**Implementasi** (`core/ai_provider.py`):
- `CircuitBreaker` class dengan state `closed` / `open` / `half_open`:
  - `failure_threshold` (default 3), `cooldown_seconds` (default 30).
  - `allow_request()` — menolak saat open; transisi ke half-open setelah cooldown.
  - `record_failure()` — meningkatkan counter; buka circuit saat ambang tercapai; buka kembali saat half-open gagal.
  - `record_success()` — tutup circuit, reset counter.
  - Thread-safe dengan `threading.Lock`.
- `get_circuit_breaker(config)` — circuit breaker per konfigurasi (provider:endpoint:model), sehingga kegagalan satu endpoint tidak membedakan endpoint lain.
- `reset_circuit_breakers()` — test helper.
- Circuit breaker terintegrasi ke `OllamaProvider.generate()` dan `OpenRouterProvider.generate()`: `allow_request()` dicek sebelum panggilan; `record_failure()` pada setiap exception; `record_success()` pada respons valid.
- Perilaku existing preserved: `AIProviderTimeout`, `AIProviderInvalidResponse` (oversized/malformed JSON), deterministic fallback, AI OFF default — semua tidak diubah.

**Bukti uji** (`tests/test_b7_4_ai_hardening.py::G14CircuitBreakerTests`, 8 tes, semua PASS):
| Tes | State transition yang diuji |
|---|---|
| `test_circuit_breaker_opens_after_threshold_failures` | closed → open setelah 3 kegagalan |
| `test_circuit_breaker_rejects_call_when_open` | open menolak request tanpa kontak provider |
| `test_circuit_breaker_cooldown_permits_half_open` | open → half-open setelah cooldown |
| `test_circuit_breaker_successful_half_open_closes` | half-open → closed setelah sukses |
| `test_circuit_breaker_failed_half_open_returns_to_open` | half-open → open setelah gagal |
| `test_circuit_breaker_independent_instances_do_not_share_state` | dua circuit breaker tidak berbagi state |
| `test_circuit_breaker_no_unbounded_retry` | tidak ada retry loop tak terbatas |
| `test_provider_with_circuit_breaker_falls_back_when_open` | provider menolak saat circuit open |

Timeout, oversized response, dan malformed JSON tetap memicu fallback deterministik (sudah terimplementasi sebelum B7-4B, regression lolos).

---

## 6. G15 Locking and Idempotency Semantics

### G15 — Idempotency, concurrency safety, unique IDs, no lost manifest updates

**Implementasi** (`core/document_manager.py`):
- `_manifest_locks` + `_get_manifest_lock()` — `threading.Lock` per dokumen (key: `project_id:client_id:document_id`).
- `create_version()` — acquires manifest lock sebelum read-modify-write; mencegah lost update saat concurrent version creation.
- `create_document()` — idempotensi: scan dokumen existing untuk `idempotency_key` dalam `source_summary`; jika ditemukan, kembalikan dokumen existing tanpa membuat baru.
- `create_version()` — idempotensi: scan versi existing untuk `idempotency_key`; jika ditemukan, kembalikan versi existing.
- `idempotency_key` disimpan dalam `source_summary` versi yang ditulis untuk pencarian di masa depan.
- Semantic idempotensi: retry dengan key yang sama → kembalikan existing; operasi baru dengan key berbeda atau tanpa key → membuat dokumen/versi baru. Tidak deduplikasi berdasarkan konten.

**Implementasi** (`modules/ai_user_guide_generator.py`):
- `create_user_guide_web_draft(..., idempotency_key=None)` — parameter baru, teruskan ke `create_document`/`create_version`.

**Bukti uji** (`tests/test_b7_4_ai_hardening.py::G15ConcurrencyIdempotencyTests`, 7 tes, semua PASS):
| Tes | Hasil |
|---|---|
| `test_unique_document_ids` | Dua pemanggilan menghasilkan `document_id` yang berbeda |
| `test_version_sequence_integrity` | Versi bertambah (1 → 2) dengan `document_id` sama |
| `test_no_lost_updates_under_concurrency` | 5 thread concurrent membuat versi; `current_version` = 6, tidak ada error |
| `test_idempotent_retry_returns_same_document` | Retry dengan key sama → `document_id` sama, versi tetap 1 |
| `test_explicit_new_operation_creates_new_document` | Key berbeda → `document_id` berbeda |
| `test_atomic_persistence_under_simulated_failure` | v0001.json utuh, memiliki `content_sha256` dan `status` |

---

## 7. Test Commands and Actual Results

Semua tes dijalankan dengan temporary DataRoot (sintetis), tanpa live provider, tanpa DataRoot produksi.

### New B7-4 tests

```
.\.venv-scanner\Scripts\python.exe -m pytest tests/test_b7_4_ai_hardening.py --no-header -q
```
Hasil: **18 passed** (G12: 4, G14: 8, G15: 7), exit code 0.

### Targeted regression batch

```
.\.venv-scanner\Scripts\python.exe -m pytest tests/test_b7_4_ai_hardening.py tests/test_b7_3b_ai_user_guide_integration.py tests/test_b7_3d_ai_user_guide_acceptance.py tests/test_ai_user_guide_generator.py tests/test_b7_0_prerequisite_repair.py tests/test_b7_1_ai_off_contract.py tests/test_document_manager.py tests/test_documentation_generator.py tests/test_evidence_manager.py tests/test_agent_menu_and_restriction.py tests/test_b2_5_document_viewer_path_safety.py tests/test_ai_provider.py tests/test_ai_integration_manager.py tests/test_evidence_client_isolation_20g.py tests/test_b2_2_client_isolation_foundation.py tests/test_b2_3_client_isolation_runtime.py tests/test_project_data_isolation.py --no-header -q
```
Hasil: **306 passed, 27 subtests passed** dalam 12.92s, exit code 0.

Mencakup: tes B7-4 baru, B7-3B, B7-3D, generator lama, prasyarat B7-0, kontrak AI-off B7-1, manajemen dokumen, generator dokumentasi, manajemen evidence, menu agent, path safety OFFICE-10, provider AI, integrasi AI, isolasi klien/proyek. Tidak ada regresi terkait B7-0, B7-1, B7-2A, B7-2B, B7-3D.

### Official isolated runner

```
.\.venv-scanner\Scripts\python.exe tools\run_tests_isolated.py
```
Hasil aktual:
```
Ran 1128 tests in 142.901s
OK (skipped=1)
```
Exit code: **0**

Suite resmi naik dari 1110 (sebelum B7-4B) menjadi 1128 — tambahan 18 adalah tes B7-4 baru. Semua tes lolos.

---

## 8. OFFICE-10 Hash Comparison

| Berkas | Hash sebelum B7-4B | Hash sesudah B7-4B | Status |
|---|---|---|---|
| `core/document_viewer.py` | `71230de7a9f76f26eac55812744bb488c8773a22af6a37b5170ac8d72780faf2` | sama | **Tidak berubah** |
| `tests/test_b2_5_document_viewer_path_safety.py` | `71976b010027e862a368bec13e543af611fe4d5d3afe7bf757c7f64168d42e65` | sama | **Tidak berubah** |

OFFICE-10 tetap utuh.

---

## 9. Security Assessment

| Aspek | Status | Penjelasan |
|---|---|---|
| AI OFF default | **Terkunci** | `create_provider(enabled=False)` → `None`; provider cek `enabled` sebelum jaringan |
| Socket guard (G12) | **Terimplementasi** | `_safe_urlopen`/`_safe_build_opener` blokir `urllib.request` saat AI disabled + guard aktif; scoped hanya ke transport AI |
| Circuit breaker (G14) | **Terimplementasi** | `CircuitBreaker` closed/open/half-open; N=3; cooldown; thread-safe; per-konfigurasi |
| Tidak ada retry tak terbatas | **Terkunci** | Tidak ada retry loop; sekali coba, lalu fallback/penolakan |
| Tidak ada logging secret | **Terkunci** | Tidak ada secret yang ditulis ke log; pesan error generik |
| Client isolation | **Terjaga** | Tidak ada perubahan pada isolasi namespace |
| Evidence integrity | **Terjaga** | Tidak ada perubahan pada `evidence_manager.py` |
| OFFICE-10 | **Tidak berubah** | Hash diverifikasi sebelum/sesudah |

Tidak ada panggilan OpenRouter/Ollama hidup. Tidak ada konsumsi kuota API. Tidak ada data klien nyata.

---

## 10. Known Limitations

| Keterbatasan | Penjelasan |
|---|---|
| G17 (live provider smoke) | Belum dijalankan; tidak ada Ollama, dilarang live OpenRouter/Ollama. |
| G18 (E2E menu 7 AI + approve + DOCX) | Belum dijalankan; berada di B7-5, BLOCKED. |
| V1-C2.6 | Masih **NOT VERIFIED** — mock PASS tidak boleh menyatakan V1-C2.6 VERIFIED per design §16.2. |
| D-2 | `core/test_execution_engine.py:899-905` tetap REPORTED, tidak disentuh. |
| Circuit breaker state persistence | State berada dalam memori (thread-safe); hilang saat proses dimulai ulang. Cukup untuk satu run aplikasi. |
| Cross-process locking | `threading.Lock` menangani concurrency dalam satu proses. Untuk multi-proses, diperlukan file lock (dapat ditambahkan di B7-4B lanjutan jika diperlukan). |
| Full regression | Tidak diulang; hasil official isolated runner 1128 OK digunakan sebagai bukti suite resmi. |

---

## 11. G12/G14/G15 Acceptance Matrix

| Kriteria | Definisi asli (design §16.1) | Status | Bukti |
|---|---|---|---|
| **G12** | AI disabled → tidak ada koneksi keluar (socket guard) | **PASS** | 4 tes G12 lolos; `create_provider(enabled=False)` → `None`; provider menolak jaringan saat disabled; `_safe_urlopen`/`_safe_build_opener` sebagai guard |
| **G14** | Timeout, respons besar, JSON rusak, circuit breaker | **PASS** | 8 tes G14 lolos; `CircuitBreaker` closed/open/half-open; `AIProviderTimeout`, `AIProviderInvalidResponse` preserved; fallback deterministik |
| **G15** | Idempotensi & konkurensi: dua run tidak menimpa, ID unik | **PASS** | 7 tes G15 lolos; manifest locking; `idempotency_key`; unique ID via timestamp+uuid4; atomic write |

**Exit criteria B7-4 (`G12, G14, G15 PASS`): TERPENUHI (mock).**

---

## 12. Updated Roadmap Progress

Tidak ada acceptance evidence baru yang memenuhi syarat untuk menaikkan persentase (G17/G18 masih BLOCKED, V1-C2.6 masih NOT VERIFIED). Persentase baseline resmi 14 Des 2026 dipertahankan:

| Fase | Baseline 14 Des 2026 | Progres saat ini | Perubahan |
|---|---:|---:|---:|
| B0 | 100% | 100% | 0 |
| B1 | 95% | 95% | 0 |
| B2 | 70% | 70% | 0 |
| B3 | 75% | 75% | 0 |
| B4 | 35% | 35% | 0 (B7-4B selesai implementasi G12/G14/G15 mock, tapi G17/G18 blocked) |
| B5 | 90% | 90% | 0 |
| B6 | 85% | 85% | 0 |
| B7 | 80% | 80% | 0 |
| B8 | 100% | 100% | 0 |
| **Rata-rata B1–B8** | **78.75%** | **78.75%** | 0 |

B7-4B (hardening G12/G14/G15, mock) sekarang selesai. B7-5 (live provider + E2E G17/G18) adalah tahap berikutnya, tetap BLOCKED sampai runtime Ollama/model atau provider berizin tersedia dan local test site siap.

---

## 13. Recommended Next Checkpoint

**B7-5 — Live Provider & E2E (G17, G18)**

| Aspek | Isi |
|---|---|
| Tujuan | Jalankan G17 (live provider smoke: Ollama lokal + model, 1 halaman lokal) dan G18 (E2E menu 7 AI terhadap local test site, termasuk approve + DOCX). |
| Entry | Ollama terpasang + model (mis. `llama3.2:1b`) atau `OPENROUTER_API_KEY` dengan izin pengguna tertulis; local test site berjalan (mis. `http://127.0.0.1:8000/`); temporary DataRoot; otorisasi pengguna untuk request AI nyata. |
| Out of scope | B7-6 atau fase di luar roadmap B0–B8; perbaikan D-2 tanpa keputusan user; commit/push tanpa instruksi. |
| Exit | G17, G18 PASS (live/E2E); bukti E2E untuk V1-C2.6 candidate; OFFICE-10 unchanged; laporan checkpoint B7-5. |

Tidak ada pekerjaan B7-5 yang dimulai pada sesi ini.

---

## Appendix — Kepatuhan Batasan B7-4B

| Batasan | Status | Bukti |
|---|---|---|
| Hanya berkas dalam ruang lingkup yang diubah | **VERIFIED** | `core/ai_provider.py`, `core/document_manager.py`, `modules/ai_user_guide_generator.py`, tes baru saja |
| Protected files tidak disentuh | **VERIFIED** | `document_viewer.py`, `test_b2_5...`, `test_execution_engine.py` (D-2) tidak ada di diff |
| Tidak ada destructive Git | **VERIFIED** | Tidak ada reset/clean/restore/stash drop/checkout/rebase |
| Tidak ada commit/push/add | **VERIFIED** | Hanya inspeksi `git status` |
| Backup timestamped + SHA256 manifest terverifikasi | **VERIFIED** | `backups/before_b7_4b_20261216_102405/`, hash cocok |
| AI OFF default, tidak ada live OpenRouter/Ollama | **VERIFIED** | Tes AI-off lolos; tidak ada panggilan jaringan nyata |
| Tidak ada data klien ke cloud / tidak ada secret di log | **VERIFIED** | Temporary DataRoot; tidak ada credential nyata dalam laporan |
| Client isolation, evidence integrity, human review, no auto-approval | **VERIFIED** | Tes isolasi/evidence/approval lolos; gate approval dipertahankan |
| OFFICE-10 tidak berubah | **VERIFIED** | Hash sebelum/sesudah sama |
| Test-first (gagal sebelum, lolos sesudah) | **VERIFIED** | 12 gagal awal (G14+G15) → 18 lolos setelah perbaikan |

B7-4B selesai. Tidak ada pekerjaan lanjutan (B7-5) yang dimulai pada sesi ini.
