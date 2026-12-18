
import json
import os
import queue
import subprocess
import threading
from dataclasses import replace
from pathlib import Path
from datetime import datetime, timedelta, timezone

WIB = timezone(timedelta(hours=7))
INDONESIAN_MONTHS = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)


def _parse_authorization_expiry_input(date_text, time_text):
    """Convert user-friendly DD-MM-YYYY and HH:MM WIB input to ISO 8601."""
    try:
        local_value = datetime.strptime(
            f"{date_text.strip()} {time_text.strip()}",
            "%d-%m-%Y %H:%M",
        ).replace(tzinfo=WIB)
    except (AttributeError, ValueError):
        raise ValueError(
            "Tanggal/waktu tidak valid. Gunakan DD-MM-YYYY dan HH:MM (WIB)."
        ) from None
    if local_value <= datetime.now(WIB):
        raise ValueError("Masa berlaku harus berada di masa depan.")
    return local_value.isoformat()


def _format_authorization_expiry(value):
    """Format stored ISO 8601 expiry as Indonesian date/time in WIB."""
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return value
        local_value = parsed.astimezone(WIB)
        month = INDONESIAN_MONTHS[local_value.month - 1]
        return (
            f"{local_value.day} {month} {local_value.year}, "
            f"{local_value:%H:%M} WIB"
        )
    except (AttributeError, TypeError, ValueError):
        return str(value)


from core.result_status import ResultStatus
from core.authorization_manager import (
    create_authorization, get_authorization, revoke_authorization,
    validate_authorization,
)
from core.progress_tracking import ProgressReporter
from core.report_manager import save_inspection_report
from core.evidence_manager import verify_evidence
from core.security import sanitize_text, sanitize_url
from core.path_safety import resolve_project_path
from core.evidence_viewer import (
    list_project_evidence,
    get_evidence_details,
    resolve_evidence_path,
)

from core.logger import (
    log_info,
    log_warning,
    log_error,
    log_exception
)

from core.project_manager import (
    create_project,
    list_projects,
    get_project
)
from core.client_registry import create_client, get_client, list_clients, update_client_status

from modules.frontend_scanner import (
    load_scanner_config,
    run_frontend_qa_workflow,
)
from modules.website_discovery import discover_website
from modules.generic_uat_inspection import inspect_generic_uat
from modules.authentication_discovery import inspect_authentication
from modules.qa_workflow import run_unified_qa_workflow
from core.test_run_manager import (
    create_test_run, execute_test_run, list_test_runs, get_test_run,
)
from core.test_case_model import (
    list_test_cases, set_test_case_review, ReviewStatus, update_test_case,
    TestCaseStore, Confidence,
)
from core.test_scenario_generator import generate_test_scenarios
from core.ai_provider import AIConfig, OllamaProvider, create_provider
from core.ai_scenario_generator import generate_ai_scenarios, generate_hybrid_scenarios
from modules.ai_scenario_enhancer import AIScenarioEnhancer, AIScenarioEnhancerConfig

from modules.documentation_generator import generate_document_draft
from core.document_viewer import open_document_viewer
from core.docx_renderer import render_approved_docx
from core.app_backup import create_backup, verify_backup, rollback, list_backups

ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "config" / "project_template.json"

# Konteks klien untuk project aktif (multi-client). None = mode legacy.
active_client_id = None


def show_menu(active_project_id=None):
    print("\n================================")
    print("       AI QA ASSISTANT")
    print("================================")
    print("1. Periksa konfigurasi template")
    print("2. Tampilkan struktur proyek")
    print("3. Kelola proyek klien")
    print("4. Jalankan Frontend QA Workflow")
    print("5. Jalankan Generic UAT Inspection")
    print("6. Jalankan Authentication Discovery")
    print("7. Documentation Generator")
    print("8. Evidence Viewer")
    print("9. Keluar")
    print("10. Unified QA Workflow (Frontend + Advanced Inspection)")
    print("11. Kelola Otorisasi QA")
    print("12. Test Run Manager (QA Test Management)")
    print("13. AI-Assisted Scenario Generator (Ollama lokal)")
    print("14. Review Test Cases (QA Approval)")
    print("15. Buka sesi browser manual (authorized session reuse)")
    print("16. Kelola Klien (multi-client)")
    print("17. Backup dan Rollback Aplikasi")
    print("18. Analisis AI Finding (AI Finding Analysis)")

    if active_project_id:
        print(f"\nProyek aktif: {active_project_id}")
    else:
        print("\nProyek aktif: Belum dipilih")
    if active_client_id:
        print(f"Client aktif: {active_client_id}")
    else:
        print("Client aktif: legacy (mode single-tenant)")


def check_template():
    print("\nMemeriksa konfigurasi...")

    if not TEMPLATE.exists():
        message = "File konfigurasi template tidak ditemukan."
        print("[ERROR]", message)

        log_error(
            activity="Memeriksa konfigurasi template",
            explanation=message,
            causes=[
                "File project_template.json belum dibuat atau lokasinya berubah."
            ],
            actions=[
                "Pastikan folder config tersedia.",
                "Pastikan file config/project_template.json tersedia."
            ]
        )
        return

    try:
        with TEMPLATE.open("r", encoding="utf-8-sig") as file:
            config = json.load(file)

        print("\nKonfigurasi berhasil dibaca.")
        print("Nama project :", config.get("project_name"))
        print("Frontend URL :", sanitize_url(config.get("base_url")))
        print("CMS URL      :", sanitize_url(config.get("cms_url")) if config.get("cms_url") else "(belum diatur)")
        print("Scanner      : belum dijalankan")

        log_info(
            "Memeriksa konfigurasi template",
            "File konfigurasi berhasil dibaca."
        )

    except json.JSONDecodeError as error:
        message = "Format file konfigurasi tidak valid."
        print("\n[ERROR]", message)
        print("Silakan periksa file config/project_template.json.")
        print("Detail error dapat diperiksa di folder logs.")

        log_error(
            activity="Membaca konfigurasi template",
            explanation=message,
            causes=[
                "Ada tanda koma, kutip, atau kurung JSON yang salah.",
                "Isi file mungkin bukan JSON yang valid."
            ],
            actions=[
                "Buka config/project_template.json.",
                "Periksa format JSON.",
                "Jalankan kembali aplikasi setelah diperbaiki."
            ],
            exception=error
        )

    except OSError as error:
        message = "File konfigurasi tidak dapat dibaca."
        print("\n[ERROR]", message)
        print("Detail error dapat diperiksa di folder logs.")

        log_exception(
            "Membaca konfigurasi template",
            error,
            message,
            ["Periksa izin akses dan kondisi file konfigurasi."]
        )


def show_structure():
    print("\nFolder proyek:")

    folders = [
        "core", "modules", "config", "projects",
        "templates", "reports", "backups", "docs"
    ]

    missing = []

    for name in folders:
        path = ROOT / name
        status = "OK" if path.is_dir() else "BELUM ADA"
        print(f"- {name}/ {status}")

        if not path.is_dir():
            missing.append(name)

    if missing:
        log_warning(
            "Memeriksa struktur proyek",
            "Beberapa folder proyek belum tersedia.",
            ["Buat kembali folder yang belum tersedia."]
        )
    else:
        log_info(
            "Memeriksa struktur proyek",
            "Semua folder utama tersedia."
        )


def show_project_list(client_id=None):
    projects = list_projects(client_id=client_id)

    ns_label = f"klien '{client_id}'" if client_id else "legacy"
    print("\n================================")
    print(f"       DAFTAR PROYEK ({ns_label})")
    print("================================")

    if not projects:
        print(f"Belum ada proyek untuk {ns_label}.")
        return

    for number, project in enumerate(projects, start=1):
        print(f"\n{number}. {project['project_name']}")
        print("   Project ID :", project["project_id"])
        print("   Frontend   :", sanitize_url(project["base_url"]))
        print("   CMS URL    :", sanitize_url(project["cms_url"]) if project["cms_url"] else "(belum diatur)")


def select_active_client():
    """Pilih klien aktif untuk mode multi-client.

    Mengembalikan client_id yang dipilih, atau None untuk mode legacy.
    Klien yang suspended tidak dapat dipilih.
    """
    global active_client_id

    clients = list_clients()
    if not clients:
        print("\nBelum ada klien yang terdaftar.")
        return None

    print("\n================================")
    print("       DAFTAR KLIEN")
    print("================================")
    for index, client in enumerate(clients, start=1):
        status = client.get("status", "unknown")
        print(f"{index}. {client['client_name']} (ID: {client['client_id']}, Status: {status})")
    print("0. Kembali ke mode legacy")

    choice = input("\nPilih klien (atau 0 untuk legacy): ").strip()
    if choice == "0":
        active_client_id = None
        print("\nMode legacy diaktifkan.")
        return None

    try:
        index = int(choice) - 1
        if index < 0 or index >= len(clients):
            print("\n[ERROR] Pilihan tidak valid.")
            return None
        client = clients[index]
        if client.get("status") != "active":
            print(f"\n[ERROR] Klien tidak aktif: {client['client_id']}")
            return None
        active_client_id = client["client_id"]
        print(f"\nKlien aktif: {client['client_name']} (ID: {active_client_id})")
        log_info(
            "Memilih klien aktif",
            f"Klien aktif diubah. Client ID: {active_client_id}",
        )
        return active_client_id
    except ValueError:
        print("\n[ERROR] Masukkan angka yang valid.")
        return None


def manage_clients(active_project_id):
    """Manajemen klien: daftar, buat, dan ubah status klien."""
    while True:
        print("\n================================")
        print("       KELOLA KLIEN")
        print("================================")
        print("1. Daftar klien")
        print("2. Buat klien baru")
        print("3. Ubah status klien (aktif/suspend)")
        print("4. Pilih klien aktif")
        print("0. Kembali")
        choice = input("\nPilih menu: ").strip()

        try:
            if choice == "0":
                return active_project_id
            elif choice == "1":
                clients = list_clients()
                if not clients:
                    print("\nBelum ada klien yang terdaftar.")
                    continue
                print("\nDAFTAR KLIEN")
                for index, client in enumerate(clients, start=1):
                    status = client.get("status", "unknown")
                    marker = " (AKTIF)" if client.get("client_id") == active_client_id else ""
                    print(
                        f"{index}. {client['client_name']} "
                        f"(ID: {client['client_id']}, Status: {status}){marker}"
                    )
            elif choice == "2":
                client_id = input("Client ID: ").strip()
                client_name = input("Nama klien: ").strip()
                try:
                    client = create_client(client_id, client_name)
                    print(f"\nKlien berhasil dibuat: {client['client_id']}")
                    print(f"Status: {client['status']}")
                    log_info(
                        "Membuat klien baru",
                        f"Client ID: {client['client_id']}, Nama: {client['client_name']}",
                    )
                except (ValueError, FileExistsError) as error:
                    print(f"\n[ERROR] {sanitize_text(error)}")
                    log_warning(
                        "Membuat klien baru",
                        "Pembuatan klien tidak dapat dilanjutkan.",
                    )
            elif choice == "3":
                clients = list_clients()
                if not clients:
                    print("\nBelum ada klien yang terdaftar.")
                    continue
                print("\nDAFTAR KLIEN")
                for index, client in enumerate(clients, start=1):
                    print(
                        f"{index}. {client['client_name']} "
                        f"(ID: {client['client_id']}, Status: {client.get('status', 'unknown')})"
                    )
                sel = input("\nPilih nomor klien: ").strip()
                try:
                    idx = int(sel) - 1
                    if idx < 0 or idx >= len(clients):
                        print("\n[ERROR] Pilihan tidak valid.")
                        continue
                    target = clients[idx]
                    print(f"\nKlien: {target['client_name']} (ID: {target['client_id']})")
                    print(f"Status saat ini: {target.get('status', 'unknown')}")
                    new_status = input("Status baru (active/suspended): ").strip().lower()
                    if new_status not in ("active", "suspended"):
                        print("\n[ERROR] Status harus 'active' atau 'suspended'.")
                        continue
                    update_client_status(target["client_id"], new_status)
                    print(f"\nStatus klien diubah menjadi: {new_status}")
                    log_info(
                        "Ubah status klien",
                        f"Client ID: {target['client_id']}, Status baru: {new_status}",
                    )
                    if target["client_id"] == active_client_id and new_status != "active":
                        print(
                            "\n[PERINGATAN] Klien aktif sekarang suspended. "
                            "Proyek klien ini tidak dapat diakses hingga diaktifkan kembali."
                        )
                        active_client_id = None
                except (ValueError, IndexError) as error:
                    print(f"\n[ERROR] {sanitize_text(error)}")
            elif choice == "4":
                select_active_client()
            else:
                print("Pilihan tidak valid.")
        except Exception as error:
            print("\n[ERROR] Terjadi kesalahan dalam manajemen klien.")
            log_exception(
                "Mengelola klien",
                error,
                "Manajemen klien mengalami kesalahan yang tidak tertangani.",
            )


def create_client_project():
    print("\n================================")
    print("       BUAT PROYEK KLIEN")
    print("================================")

    global active_client_id

    project_id = input("Project ID: ").strip()
    project_name = input("Nama proyek/klien: ").strip()
    base_url = input("Frontend URL: ").strip()
    cms_url = input("CMS URL (boleh kosong): ").strip()
    client_id = input("Client ID (kosongkan untuk mode legacy): ").strip()

    try:
        resolved_client_id = client_id if client_id else None
        if resolved_client_id is not None:
            # Klien harus terdaftar dan active (fail-closed; tidak auto-buat).
            try:
                client = get_client(resolved_client_id)
            except FileNotFoundError:
                buat = input(
                    f"Klien '{resolved_client_id}' belum terdaftar. Buat baru? (y/N): "
                ).strip().lower()
                if buat == "y":
                    client_name = input("Nama klien: ").strip()
                    client = create_client(resolved_client_id, client_name)
                    print(f"Klien baru dibuat: {client['client_id']}")
                else:
                    print("\n[ERROR] Pembuatan proyek dibatalkan: klien tidak terdaftar.")
                    return
            if client.get("status") != "active":
                print(f"\n[ERROR] Klien tidak aktif: {resolved_client_id}")
                return
        project_dir = create_project(
            project_id=project_id,
            project_name=project_name,
            base_url=base_url,
            cms_url=cms_url,
            client_id=resolved_client_id,
        )
        active_client_id = resolved_client_id

        print("\nProyek berhasil dibuat.")
        print("Lokasi:", project_dir)
        if resolved_client_id:
            print("Client ID:", resolved_client_id)

        log_info(
            "Membuat proyek klien",
            f"Proyek baru berhasil dibuat. Project ID: {project_id}"
        )

    except (ValueError, FileExistsError, FileNotFoundError) as error:
        print("\n[ERROR]", sanitize_text(error))

        log_warning(
            "Membuat proyek klien",
            "Pembuatan proyek tidak dapat dilanjutkan."
        )

    except Exception as error:
        print("\n[ERROR] Terjadi kegagalan saat membuat proyek.")
        print("Detail dapat diperiksa di folder logs.")

        log_exception(
            "Membuat proyek klien",
            error,
            "Pembuatan proyek mengalami kesalahan."
        )


def select_active_project(client_id=None):
    """Pilih proyek aktif.

    Jika client_id diberikan, cari proyek dalam namespace klien tersebut.
    Jika None, cari di namespace legacy. active_client_id akan disetel
    sesuai dengan namespace yang dipilih.

    Klien yang suspended tidak dapat digunakan.
    Tidak ada fallback diam ke legacy.
    """
    global active_client_id

    if client_id is not None:
        # Mode multi-client: verifikasi klien terdaftar dan active.
        try:
            client = get_client(client_id)
        except FileNotFoundError:
            print(f"\n[ERROR] Klien tidak terdaftar: {client_id}")
            return None
        if client.get("status") != "active":
            print(f"\n[ERROR] Klien tidak aktif: {client_id}")
            return None
        active_client_id = client_id
    elif active_client_id is not None:
        # Gunakan active_client_id yang sudah disetel sebelumnya.
        client_id = active_client_id

    projects = list_projects(client_id=client_id)

    ns_label = f"klien '{client_id}'" if client_id else "legacy"
    if not projects:
        print(f"\nBelum ada proyek untuk {ns_label}.")
        return None

    show_project_list(client_id=client_id)

    project_id = input(
        "\nMasukkan Project ID yang ingin diaktifkan: "
    ).strip()

    try:
        project = get_project(project_id, client_id=client_id)
        # Simpan client_id dari config jika legacy, atau client_id yang digunakan.
        resolved_client_id = client_id if client_id is not None else project.get("client_id")
        active_client_id = resolved_client_id

        print("\nProyek berhasil dipilih.")
        print("Proyek aktif:", project["project_name"])
        if active_client_id:
            print("Client ID:", active_client_id)

        log_info(
            "Memilih proyek aktif",
            f"Proyek aktif diubah. Project ID: {project_id}, Client ID: {active_client_id or '-'}",
        )

        return project_id

    except (ValueError, FileNotFoundError, json.JSONDecodeError) as error:
        print("\n[ERROR] Proyek tidak dapat dipilih.")
        print("Detail:", sanitize_text(error))

        log_warning(
            "Memilih proyek aktif",
            "Project ID tidak ditemukan atau konfigurasi proyek tidak valid.",
        )

        return None


def show_active_project(active_project_id):
    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        print("Pilih proyek terlebih dahulu.")
        return

    try:
        project = get_project(active_project_id, client_id=active_client_id)

        print("\n================================")
        print("       DETAIL PROYEK AKTIF")
        print("================================")
        print("Project ID :", project.get("project_id"))
        print("Nama       :", project.get("project_name"))
        print("Frontend   :", sanitize_url(project.get("base_url")))
        print("CMS URL    :", sanitize_url(project.get("cms_url")) if project.get("cms_url") else "(belum diatur)")
        print("Dibuat     :", project.get("created_at", "(tidak tersedia)"))

    except Exception as error:
        print("\n[ERROR] Detail proyek tidak dapat dibaca.")

        log_exception(
            "Menampilkan detail proyek",
            error,
            "Konfigurasi proyek aktif tidak dapat dibaca."
        )


def _frontend_qa_terminal_status(result, report_error=None):
    if report_error is not None:
        return "failed"
    if result.status == ResultStatus.ACCESS_RESTRICTED:
        return "stopped"
    if result.status in (
        ResultStatus.FAILED,
        ResultStatus.BLOCKED,
        ResultStatus.TIMEOUT,
    ):
        return "failed"
    if not getattr(result, "evidence_ids", ()):
        return "failed"
    return "completed"


def _display_progress_event(event, previous_stage=None):
    if previous_stage is not None and event.stage != previous_stage:
        print()

    count = ""
    if event.current is not None and event.total is not None:
        count = f" | item {event.current}/{event.total}"
    elif event.current is not None:
        count = f" | item {event.current} (total belum diketahui)"
    else:
        count = " | total belum diketahui"

    print(
        f"\r[{event.status.upper()}] {event.stage}{count} | {event.activity}",
        end="",
        flush=True,
    )
    return event.stage


def _display_unified_qa_progress(event, state):
    """Print menu 10 progress as one line per stage change or milestone.

    Menu 10 chains many stages and can receive dozens of per-item events per
    stage, so it does not redraw one line in place. A line is printed only when
    a stage starts, when another third of its items is done, and when the stage
    reaches a terminal state. Every line comes from a real event, so the
    display never overstates progress.
    """
    if event.status == "waiting":
        return

    count = ""
    if event.current is not None and event.total is not None:
        count = f"{event.current}/{event.total}"

    terminal = event.status in ("completed", "failed", "stopped")
    stage_changed = state.get("stage") != event.stage
    if stage_changed:
        state["stage"] = event.stage
        state["shown"] = 0

    if stage_changed or terminal:
        line = f"[{event.status.upper()}] {event.stage}: {event.activity}"
        if count:
            line += f" ({count})"
        print(line)
        if stage_changed and count:
            step = max(1, event.total // 3)
            state["shown"] = (event.current // step) * step
        return

    if not count or event.current >= event.total:
        return

    step = max(1, event.total // 3)
    milestone = (event.current // step) * step
    if milestone > state.get("shown", 0):
        state["shown"] = milestone
        print(f"[{event.status.upper()}] {event.stage}: {count}")


def _project_authorization_allowed(config):
    """Fail closed before standalone scanner menus make network requests."""
    try:
        allowed, reason = validate_authorization(
            config.project_id,
            config.base_url,
            required_scope=["frontend", "read_only"],
        )
    except Exception:
        allowed, reason = False, "authorization_check_failed"
    if not allowed:
        safe_reason = sanitize_text(str(reason or "authorization_invalid"))
        print(
            "\n[BLOCKED] Pemindaian tidak dimulai karena otorisasi tidak valid "
            f"({safe_reason})."
        )
        print("Gunakan menu 11 untuk membuat atau memeriksa otorisasi proyek.")
        log_warning(
            "Authorization Preflight",
            f"Pemindaian diblokir sebelum request: {safe_reason}.",
        )
        return False
    return True


def run_frontend_homepage_scanner(active_project_id):
    print("\n================================")
    print("     FRONTEND QA WORKFLOW")
    print("================================")

    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        print("Silakan pilih proyek yang akan diperiksa.")

        active_project_id = select_active_project()

        if not active_project_id:
            print("\nScanner tidak dijalankan.")
            return None

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
        if not _project_authorization_allowed(config):
            return active_project_id

        print("\nMemulai siklus QA frontend...")
        print("Proyek:", config.project_name)
        print("Project ID:", config.project_id)

        progress_events = queue.Queue()
        outcome = {}

        def run_workflow():
            reporter = ProgressReporter(progress_events.put)
            reporter.emit(
                "Frontend QA", "waiting", "Menyiapkan worker scanner."
            )
            try:
                result = run_frontend_qa_workflow(config, progress=reporter)
                outcome["result"] = result

                reporter.emit(
                    "Report Generation", "waiting",
                    "Menunggu hasil inspeksi untuk disimpan.",
                )
                reporter.emit(
                    "Report Generation", "running",
                    "Menyimpan laporan frontend_qa.", 0, 1,
                )
                try:
                    outcome["report_path"] = save_inspection_report(
                        active_project_id, "frontend_qa", result,
                        client_id=active_client_id,
                    )
                except Exception as report_error:
                    outcome["report_error"] = report_error
                    reporter.emit(
                        "Report Generation", "failed",
                        "Laporan gagal disimpan; hasil inspeksi tetap tersedia.",
                        0, 1,
                    )
                else:
                    reporter.emit(
                        "Report Generation", "completed",
                        "Laporan frontend_qa tersimpan.", 1, 1,
                    )

                report_error = outcome.get("report_error")
                overall = _frontend_qa_terminal_status(result, report_error)
                if result.status == ResultStatus.ACCESS_RESTRICTED:
                    activity = "Workflow berhenti karena akses dibatasi."
                elif overall == "failed":
                    activity = (
                        "Workflow selesai diproses dengan hasil QA "
                        f"{result.status.value}; evidence verified: "
                        f"{len(getattr(result, 'evidence_ids', ())) }/1; "
                        f"report saved: {'no' if report_error else 'yes'}."
                    )
                else:
                    activity = (
                        "Workflow selesai diproses; hasil QA: "
                        f"{result.status.value}; evidence verified: "
                        f"{len(getattr(result, 'evidence_ids', ())) }/1."
                    )
                reporter.emit("Frontend QA", overall, activity)
            except Exception as error:
                outcome["error"] = error
                reporter.emit(
                    "Frontend QA", "failed",
                    "Workflow gagal sebelum seluruh tahap selesai.",
                )
            finally:
                progress_events.put(None)

        progress_events.put(
            ProgressReporter().emit(
                "Frontend QA", "waiting", "Menunggu scanner dimulai."
            )
        )
        worker = threading.Thread(
            target=run_workflow,
            name="frontend-qa-worker",
            daemon=True,
        )
        worker.start()

        last_stage = None
        while True:
            event = progress_events.get()
            if event is None:
                break
            last_stage = _display_progress_event(event, last_stage)
        print()
        worker.join()

        if "error" in outcome:
            raise outcome["error"]
        result = outcome["result"]
        report_path = outcome.get("report_path")
        report_error = outcome.get("report_error")

        if report_path is not None:
            print("Laporan JSON :", report_path)
        if report_error is not None:
            print(
                "[WARNING] Laporan Frontend QA gagal disimpan. "
                "Hasil inspeksi tetap tersedia."
            )
            log_warning(
                "Frontend QA Workflow",
                "Hasil inspeksi tersedia, tetapi laporan JSON gagal disimpan.",
            )

        print("\n================================")
        print("       HASIL PEMERIKSAAN")
        print("================================")
        print("Project ID :", result.project_id)
        print("HTTP Status:", result.homepage.http_status or "(tidak tersedia)")
        print("Page Title :", sanitize_text(result.homepage.page_title) if result.homepage.page_title else "(tidak tersedia)")
        print("Final URL  :", sanitize_url(result.homepage.final_url) if result.homepage.final_url else "(tidak tersedia)")
        print("Status     :", result.status.value)
        print("Homepage   :", result.homepage.status.value, "-", result.homepage.message)
        print("Gambar     :", result.image_status.value if result.image_status else "Skipped",
              f"({len(result.image_results)} item) - {result.image_message}")
        print("Tautan     :", result.link_status.value if result.link_status else "Skipped",
              f"({len(result.link_results)} item) - {result.link_message}")
        if result.stopped_reason:
            print("Penghentian:", result.stopped_reason)

        if result.homepage.screenshot_path:
            print("Screenshot :", result.homepage.screenshot_path)
        else:
            print("Screenshot : Tidak tersedia")

        log_info(
            "Frontend QA Workflow",
            (
                f"Siklus QA frontend selesai. "
                f"Project ID: {active_project_id}, "
                f"Status: {result.status.value}"
            )
        )

    except (ValueError, FileNotFoundError, json.JSONDecodeError) as error:
        print("\n[ERROR] Scanner tidak dapat dijalankan.")
        print("Detail:", sanitize_text(error))

        log_warning(
            "Frontend Homepage Scanner",
            "Konfigurasi proyek tidak memenuhi persyaratan scanner."
        )

    except Exception as error:
        print("\n[ERROR] Terjadi kesalahan saat menjalankan scanner.")
        print("Detail error dapat diperiksa di folder logs.")

        log_error(
            activity="Frontend Homepage Scanner",
            explanation="Pemeriksaan homepage mengalami kegagalan.",
            causes=[
                "Browser atau scanner mengalami kendala.",
                "Konfigurasi atau lingkungan aplikasi bermasalah."
            ],
            actions=[
                "Periksa folder logs.",
                "Pastikan instalasi Playwright dan Chromium tersedia."
            ]
        )

    return active_project_id


def run_authentication_discovery(active_project_id):
    print("\n================================")
    print("       AUTHENTICATION DISCOVERY")
    print("================================")

    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("\nAuthentication Discovery tidak dijalankan.")
            return None

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
        if not _project_authorization_allowed(config):
            return active_project_id
        print("\nTahap 1/2: Website Discovery...")
        discovery = discover_website(config)
        print("Discovery status:", discovery.status.value)
        print("Halaman ditemukan:", len(discovery.pages))

        if discovery.status == ResultStatus.ACCESS_RESTRICTED:
            print("\nAuthentication Discovery dihentikan karena akses dibatasi.")
            log_warning(
                "Authentication Discovery",
                "Tahap dilewati karena Website Discovery berstatus Access Restricted."
            )
            return active_project_id

        print("\nTahap 2/2: Deteksi indikasi autentikasi (read-only)...")
        result = inspect_authentication(config, discovery)
        try:
            report_path = save_inspection_report(
                active_project_id, "authentication_discovery", result,
                client_id=active_client_id,
            )
            print("Laporan JSON :", report_path)
        except Exception as report_error:
            print("[WARNING] Laporan Authentication Discovery gagal disimpan. Hasil inspeksi tetap tersedia.")
            log_warning(
                "Authentication Discovery",
                "Hasil inspeksi tersedia, tetapi laporan JSON gagal disimpan."
            )
        print("\n================================")
        print("       HASIL AUTHENTICATION DISCOVERY")
        print("================================")
        print("Project ID    :", result.project_id)
        print("Status        :", result.status.value)
        print("Klasifikasi   :", result.classification)
        print("Confidence    :", result.confidence)
        print("Halaman       :", len(result.pages))
        print("Selesai       :", result.completed)
        print("Pesan         :", result.message)

        for item in result.pages:
            print("\n- URL:", sanitize_url(item.page_url))
            print("  HTTP:", item.http_status or "(tidak tersedia)")
            print("  Status:", item.status.value)
            if item.signals:
                print("  Indikasi:", item.signals)
            print("  Catatan:", item.message)

        log_info(
            "Authentication Discovery",
            (
                f"Project ID: {active_project_id}, "
                f"Classification: {result.classification}, "
                f"Status: {result.status.value}, Pages: {len(result.pages)}"
            )
        )
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as error:
        print("\n[ERROR] Authentication Discovery tidak dapat dijalankan.")
        print("Detail:", sanitize_text(error))
        log_warning(
            "Authentication Discovery",
            "Konfigurasi proyek tidak memenuhi persyaratan."
        )
    except Exception as error:
        print("\n[ERROR] Terjadi kendala saat Authentication Discovery.")
        print("Detail error dapat diperiksa di folder logs.")
        log_exception(
            "Authentication Discovery",
            error,
            "Pemeriksaan indikasi autentikasi mengalami kendala."
        )

    return active_project_id
def run_generic_uat_inspection(active_project_id):
    print("\n================================")
    print("       GENERIC UAT INSPECTION")
    print("================================")

    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        print("Silakan pilih proyek yang akan diperiksa.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("\nGeneric UAT tidak dijalankan.")
            return None

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
        if not _project_authorization_allowed(config):
            return active_project_id

        print("\nTahap 1/2: Website Discovery...")
        discovery = discover_website(config)
        print("Discovery status:", discovery.status.value)
        print("Halaman ditemukan:", len(discovery.pages))

        if discovery.status == ResultStatus.ACCESS_RESTRICTED:
            print("\nGeneric UAT dihentikan karena Website Discovery mendeteksi pembatasan akses.")
            log_warning(
                "Generic UAT Inspection",
                "Tahap dilewati karena Website Discovery berstatus Access Restricted."
            )
            return active_project_id

        if not discovery.pages:
            print("Tidak ada halaman yang dapat diproses.")
            return active_project_id

        print("\nTahap 2/2: Generic UAT DOM Inspection...")
        result = inspect_generic_uat(config, discovery)
        try:
            report_path = save_inspection_report(
                active_project_id, "generic_uat", result,
                client_id=active_client_id,
            )
            print("Laporan JSON :", report_path)
        except Exception as report_error:
            print("[WARNING] Laporan Generic UAT gagal disimpan. Hasil inspeksi tetap tersedia.")
            log_warning(
                "Generic UAT Inspection",
                "Hasil inspeksi tersedia, tetapi laporan JSON gagal disimpan."
            )

        print("\n================================")
        print("       HASIL GENERIC UAT")
        print("================================")
        print("Project ID :", result.project_id)
        print("Status     :", result.status.value)
        print("Halaman    :", len(result.pages))
        print("Temuan     :", len(result.findings))
        print("Selesai    :", result.completed)
        print("Pesan      :", result.message)

        for page_result in result.pages:
            print("\n- URL:", sanitize_url(page_result.page_url))
            print("  HTTP:", page_result.http_status or "(tidak tersedia)")
            print("  Status:", page_result.status.value)
            print("  Komponen:", page_result.component_summary)
            if page_result.screenshot_path:
                print("  Evidence:", page_result.screenshot_path)

        if result.findings:
            print("\nINDIKASI UNTUK DITINJAU")
            for number, finding in enumerate(result.findings, start=1):
                print(f"{number}. [{finding.category}] {sanitize_text(finding.element)}")
                print("   URL   :", sanitize_url(finding.page_url))
                print("   Detail:", sanitize_text(finding.issue))
                print("   Status:", finding.status.value)

        log_info(
            "Generic UAT Inspection",
            (
                f"Inspeksi selesai. Project ID: {active_project_id}, "
                f"Status: {result.status.value}, "
                f"Halaman: {len(result.pages)}, "
                f"Temuan: {len(result.findings)}"
            )
        )

    except (ValueError, FileNotFoundError, json.JSONDecodeError) as error:
        print("\n[ERROR] Generic UAT tidak dapat dijalankan.")
        print("Detail:", sanitize_text(error))
        log_warning(
            "Generic UAT Inspection",
            "Konfigurasi proyek tidak memenuhi persyaratan inspeksi."
        )
    except Exception as error:
        print("\n[ERROR] Terjadi kesalahan saat Generic UAT.")
        print("Detail error dapat diperiksa di folder logs.")
        log_error(
            activity="Generic UAT Inspection",
            explanation="Inspeksi DOM mengalami kegagalan.",
            causes=[
                "Browser atau scanner mengalami kendala.",
                "Konfigurasi atau lingkungan aplikasi bermasalah."
            ],
            actions=[
                "Periksa folder logs.",
                "Pastikan instalasi Playwright dan Chromium tersedia."
            ]
        )

    return active_project_id


def manage_project_authorization(active_project_id):
    """View, create, or revoke this project's explicit QA authorization."""
    if not active_project_id:
        active_project_id = select_active_project()
        if not active_project_id:
            print("\nPengelolaan otorisasi dibatalkan: belum ada proyek aktif.")
            return None

    config = load_scanner_config(active_project_id, client_id=active_client_id)
    while True:
        print("\n================================")
        print("       OTORISASI QA PROJECT")
        print("================================")
        print("Project ID :", active_project_id)
        print("Target     :", sanitize_url(config.base_url))
        print("1. Lihat status otorisasi")
        print("2. Buat / perbarui otorisasi")
        print("3. Cabut otorisasi aktif")
        print("0. Kembali")

        choice = input("\nPilih menu: ").strip()
        try:
            if choice == "0":
                break
            if choice == "1":
                record = get_authorization(active_project_id, client_id=active_client_id)
                if record is None:
                    print("[INFO] Belum ada otorisasi untuk proyek ini.")
                else:
                    print("Status       :", record.get("status", "unknown"))
                    print("Target       :", sanitize_url(record.get("target_url")))
                    print("Diberikan oleh:", sanitize_text(record.get("authorized_by", "")))
                    print("Scope        :", ", ".join(record.get("scope", [])))
                    print("Berlaku sampai:", _format_authorization_expiry(record.get("expires_at", "")))
                    print(
                        "Konfirmasi admin:",
                        "Ya" if record.get("admin_access_confirmed") else "Tidak",
                    )
            elif choice == "2":
                print("\nOtorisasi hanya boleh dibuat jika Anda memiliki izin eksplisit.")
                print("Target diambil dari konfigurasi proyek dan tidak dapat diganti di sini.")
                confirmation = input(
                    "Ketik YA untuk mengonfirmasi izin pengujian pada target ini: "
                ).strip()
                if confirmation != "YA":
                    print("[INFO] Pembuatan otorisasi dibatalkan.")
                    continue
                authorized_by = input("Nama pemberi otorisasi: ").strip()
                while True:
                    expiry_date = input(
                        "Tanggal kedaluwarsa (DD-MM-YYYY): "
                    ).strip()
                    expiry_time = input(
                        "Waktu kedaluwarsa (24 jam, WIB, HH:MM): "
                    ).strip()
                    try:
                        expires_at = _parse_authorization_expiry_input(
                            expiry_date, expiry_time
                        )
                        break
                    except ValueError as error:
                        print("[ERROR]", sanitize_text(error))
                        print("Silakan masukkan tanggal dan waktu kembali.")
                admin_answer = input(
                    "Apakah administrator sudah mengonfirmasi akses resmi/"
                    "allowlisting bila diperlukan? (y/N): "
                ).strip().lower()
                if admin_answer not in ("", "y", "n"):
                    print("[ERROR] Jawaban admin harus y atau n.")
                    continue
                record = create_authorization(
                    active_project_id,
                    config.base_url,
                    authorized_by,
                    ["frontend", "read_only"],
                    expires_at,
                    admin_access_confirmed=(admin_answer == "y"),
                    client_id=active_client_id,
                )
                print("[SUCCESS] Otorisasi tersimpan untuk proyek ini.")
                print("Authorization ID:", record["authorization_id"])
                print("Berlaku sampai   :", _format_authorization_expiry(record["expires_at"]))
            elif choice == "3":
                record = get_authorization(active_project_id, client_id=active_client_id)
                if current is None or current.get("status") != "active":
                    print("[INFO] Tidak ada otorisasi aktif untuk dicabut.")
                    continue
                print("Target:", sanitize_url(current.get("target_url")))
                confirmation = input(
                    "Ketik YA untuk mencabut otorisasi aktif: "
                ).strip()
                if confirmation != "YA":
                    print("[INFO] Pencabutan dibatalkan.")
                    continue
                revoked_by = input("Nama pencabut otorisasi: ").strip()
                reason = input("Alasan pencabutan (boleh kosong): ").strip()
                revoke_authorization(active_project_id, revoked_by, reason, client_id=active_client_id)
                print("[SUCCESS] Otorisasi aktif telah dicabut.")
            else:
                print("Pilihan tidak valid.")
        except (ValueError, OSError) as error:
            print("[ERROR] Pengelolaan otorisasi gagal:", sanitize_text(error))
    return active_project_id


def run_unified_qa_inspection(active_project_id):
    """Run and save the complete project-scoped QA workflow."""
    print("\n================================")
    print("       UNIFIED QA WORKFLOW")
    print("================================")
    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("\nUnified QA Workflow tidak dijalankan.")
            return None

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
        progress_events = queue.Queue()
        observed_events = []
        outcome = {}

        def publish(event):
            observed_events.append(event)
            progress_events.put(event)

        def run_workflow():
            reporter = ProgressReporter(publish)
            reporter.emit(
                "Unified QA Workflow", "waiting",
                "Menunggu Unified QA Workflow dimulai.",
            )
            reporter.emit(
                "Unified QA Workflow", "running",
                "Menjalankan seluruh tahap inspeksi proyek.",
            )
            try:
                result = run_unified_qa_workflow(config, progress=reporter)
                outcome["result"] = result
                reporter.emit(
                    "Report Generation", "waiting",
                    "Menunggu hasil Unified QA untuk disimpan.",
                )
                reporter.emit(
                    "Report Generation", "running",
                    "Menyimpan laporan unified_qa.", 0, 1,
                )
                try:
                    outcome["report_path"] = save_inspection_report(
                        active_project_id, "unified_qa", result,
                        client_id=active_client_id,
                    )
                except Exception as report_error:
                    outcome["report_error"] = report_error
                    reporter.emit(
                        "Report Generation", "failed",
                        "Laporan Unified QA gagal disimpan.", 0, 1,
                    )
                else:
                    reporter.emit(
                        "Report Generation", "completed",
                        "Laporan unified_qa tersimpan.", 1, 1,
                    )

                evidence_failed = any(
                    event.stage == "Unified Evidence Collection"
                    and event.status == "failed"
                    for event in observed_events
                )
                result_status = getattr(result.status, "value", result.status)
                if outcome.get("report_error") is not None or evidence_failed:
                    terminal = "failed"
                elif result_status == ResultStatus.ACCESS_RESTRICTED.value:
                    terminal = "stopped"
                elif result_status in (
                    ResultStatus.FAILED.value,
                    ResultStatus.BLOCKED.value,
                    ResultStatus.TIMEOUT.value,
                ):
                    terminal = "failed"
                else:
                    terminal = "completed"
                reporter.emit(
                    "Unified QA Workflow", terminal,
                    "Workflow selesai diproses; hasil QA: "
                    f"{result_status}; report saved: "
                    f"{'no' if outcome.get('report_error') else 'yes'}; "
                    f"evidence verified: {len(result.evidence_ids)}.",
                )
            except Exception as error:
                outcome["error"] = error
                reporter.emit(
                    "Unified QA Workflow", "failed",
                    "Unified QA gagal sebelum seluruh tahap selesai.",
                )
            finally:
                progress_events.put(None)

        progress_events.put(ProgressReporter().emit(
            "Unified QA Workflow", "waiting", "Menunggu worker Unified QA."
        ))
        worker = threading.Thread(
            target=run_workflow,
            name="unified-qa-worker",
            daemon=True,
        )
        worker.start()
        progress_state = {}
        while True:
            event = progress_events.get()
            if event is None:
                break
            _display_unified_qa_progress(event, progress_state)
        worker.join()
        if "error" in outcome:
            raise outcome["error"]

        result = outcome["result"]
        report_path = outcome.get("report_path")
        report_error = outcome.get("report_error")

        print("\n================================")
        print("       RINGKASAN HASIL")
        print("================================")
        print("Project ID  :", result.project_id)
        print("Status      :", result.status.value)
        for stage in result.stages:
            label = stage.status.value if stage.status else "Skipped"
            print(f"{stage.name:26}: {label} — {stage.message}")
        print("Evidence IDs:", ", ".join(result.evidence_ids) or "Tidak ada")
        if report_path is not None:
            print("Laporan QA  :", report_path)
        if report_error is not None:
            print(
                "[WARNING] Laporan Unified QA gagal disimpan. "
                "Hasil inspeksi tetap tersedia."
            )
            log_warning(
                "Unified QA Workflow",
                "Hasil tersedia, tetapi laporan QA gagal disimpan.",
            )
        log_info(
            "Unified QA Workflow",
            f"Project ID: {result.project_id}, Status: {result.status.value}",
        )
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as error:
        print("\n[ERROR] Unified QA tidak dapat dijalankan.")
        print("Detail:", sanitize_text(error))
        log_warning(
            "Unified QA Workflow",
            "Konfigurasi proyek tidak memenuhi persyaratan inspeksi.",
        )
    except Exception as error:
        print("\n[ERROR] Terjadi kendala saat Unified QA Workflow.")
        print("Detail error dapat diperiksa di folder logs.")
        log_exception(
            "Unified QA Workflow", error,
            "Siklus QA mengalami kendala yang tidak tertangani.",
        )
    return active_project_id

def project_manager_menu(active_project_id):
    while True:
        print("\n================================")
        print("          PROJECT MANAGER")
        print("================================")
        print("1. Buat proyek klien baru")
        print("2. Lihat daftar proyek")
        print("3. Pilih proyek aktif")
        print("4. Lihat detail proyek aktif")
        print("5. Kembali ke menu utama")

        choice = input("\nPilih menu: ").strip()

        try:
            if choice == "1":
                create_client_project()

            elif choice == "2":
                show_project_list()

            elif choice == "3":
                selected_project = select_active_project()

                if selected_project:
                    active_project_id = selected_project

            elif choice == "4":
                show_active_project(active_project_id)

            elif choice == "5":
                return active_project_id

            else:
                print("Pilihan tidak valid.")
                log_warning(
                    "Project Manager",
                    "Pengguna memilih menu yang tidak tersedia."
                )

        except Exception as error:
            print("\n[ERROR] Terjadi kesalahan pada Project Manager.")
            print("Detail dapat diperiksa di folder logs.")

            log_exception(
                "Menjalankan Project Manager",
                error,
                "Project Manager mengalami kesalahan yang tidak tertangani."
            )


def open_screenshot_file(screenshot_path):
    """Open a screenshot with the Windows default app, falling back to Explorer."""
    start_file = getattr(os, "startfile", None)
    if start_file is None:
        raise OSError("Membuka file otomatis hanya didukung pada Windows.")
    try:
        start_file(str(screenshot_path))
    except OSError as exc:
        # Windows modern can have a working AppX default association even when
        # os.startfile raises WinError 1155. Explorer honors that association.
        if getattr(exc, "winerror", None) != 1155:
            raise
        subprocess.Popen(["explorer.exe", str(screenshot_path)])


def run_evidence_viewer(active_project_id):
    """Interactive, read-only evidence viewer for the active project."""
    print("\n================================")
    print("          EVIDENCE VIEWER")
    print("================================")

    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        print("Silakan pilih proyek yang evidence-nya ingin dilihat.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("\nEvidence Viewer tidak dijalankan.")
            return None

    while True:
        print("\n--- EVIDENCE VIEWER ---")
        print("Project ID:", active_project_id)
        print("1. Daftar evidence")
        print("2. Detail evidence")
        print("3. Buka screenshot")
        print("4. Verifikasi integritas evidence")
        print("5. Kembali ke menu utama")
        choice = input("\nPilih menu: ").strip()

        if choice == "1":
            records = list_project_evidence(active_project_id, client_id=active_client_id)
            if not records:
                print("\nBelum ada evidence terdaftar untuk proyek ini.")
                continue
            print("\nDAFTAR EVIDENCE")
            for index, record in enumerate(records, start=1):
                print(
                    f"{index}. [{record.get('evidence_type', '-')}] "
                    f"{record.get('title') or '(tanpa judul)'}"
                )
                print("   ID     :", record.get("evidence_id", "-"))
                print("   Source :", record.get("source", "-"))
                print("   File   :", record.get("file_path", "-"))

        elif choice == "2":
            evidence_id = input("Evidence ID: ").strip()
            record = get_evidence_details(active_project_id, evidence_id, client_id=active_client_id)
            print("\nDETAIL EVIDENCE")
            for field in (
                "evidence_id", "project_id", "evidence_type", "source",
                "title", "page_url", "file_path", "file_size", "sha256",
                "created_at", "related_finding_ids", "metadata",
            ):
                print(f"{field:20}: {record.get(field)}")

        elif choice == "3":
            evidence_id = input("Evidence ID screenshot: ").strip()
            record = get_evidence_details(active_project_id, evidence_id, client_id=active_client_id)
            if record.get("evidence_type") != "screenshot":
                print("Evidence yang dipilih bukan screenshot.")
                continue
            screenshot_path = resolve_evidence_path(active_project_id, evidence_id, client_id=active_client_id)
            try:
                open_screenshot_file(screenshot_path)
            except OSError as exc:
                print(f"Gagal membuka screenshot: {exc}")
                continue
            print("Permintaan membuka screenshot dikirim ke Windows:", screenshot_path)

        elif choice == "4":
            evidence_id = input("Evidence ID yang diverifikasi: ").strip()
            if verify_evidence(active_project_id, evidence_id, client_id=active_client_id):
                print("Hasil verifikasi: VALID (SHA-256 cocok).")
            else:
                print("Hasil verifikasi: TIDAK VALID (file hilang atau hash berbeda).")

        elif choice == "5":
            break
        else:
            print("Pilihan tidak valid.")

    return active_project_id


def run_documentation_generator(active_project_id):
    """Create/review/preview/export project documentation drafts."""
    from core.test_execution_engine import execute_test_case, open_manual_browser_session
    from modules.documentation_generator import (
        generate_document_draft, list_project_document_drafts, acknowledge_unverified,
    )
    from modules.ai_user_guide_generator import create_user_guide_web_draft
    from core.document_viewer import open_document_viewer
    from core.docx_renderer import render_approved_docx
    from core.document_manager import approve_document, get_document

    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("Documentation Generator tidak dijalankan.")
            return None

    while True:
        print("\n--- DOCUMENTATION GENERATOR ---")
        print("Project ID:", active_project_id)
        print("1. Buat draft UAT Website (UAT_Web)")
        print("2. Buat draft UAT CMS (UAT_CMS)")
        print("3. Buat draft User Guide Web")
        print("4. Buat draft User Guide CMS")
        print("5. Daftar dan review dokumen")
        print("6. Kembali")
        print("7. Buat draft User Guide Web (AI User Guide Generator)")
        choice = input("Pilih menu: ").strip()
        if choice == "6":
            break
        if choice in ("1", "2", "3", "4"):
            doc_type = {"1": "UAT_Web", "2": "UAT_CMS", "3": "User_Guide_Web", "4": "User_Guide_CMS"}[choice]
            try:
                record = generate_document_draft(active_project_id, doc_type, client_id=active_client_id)
                manifest, version = record["manifest"], record["version"]
                doc_id = manifest["document_id"]
                print("\nDraft dibuat:", doc_id)
                print("Status:", version["status"])
                print("Bagian perlu ditinjau:", len(version.get("unverified_sections", [])))
                if version.get("unverified_sections"):
                    for item in version["unverified_sections"]:
                        print("-", item)
                if input("Buka A4 Print Preview? (y/n): ").strip().lower() == "y":
                    open_document_viewer(active_project_id, doc_id,
                                         client_id=active_client_id)
                print("DOCX final belum dibuat. Persetujuan hanya tersedia setelah seluruh bagian diverifikasi.")
            except Exception as error:
                print("\n[INFO] Draft tidak dapat dibuat:", sanitize_text(error))
        elif choice == "5":
            docs = list_project_document_drafts(active_project_id, client_id=active_client_id)
            if not docs:
                print("Belum ada dokumen.")
                continue
            for index, item in enumerate(docs, 1):
                print(f"{index}. [{item['status']}] {item['document_type']} - {item['title']}")
                print("   ID:", item["document_id"], "| Versi:", item["current_version"])
            selected = input("Masukkan nomor dokumen (kosong untuk kembali): ").strip()
            if not selected:
                continue
            try:
                number = int(selected)
                item = docs[number - 1]
                doc_id = item["document_id"]
                action = input("Aksi: [1] Preview [2] Acknowledge unverified [3] Approve [4] Export DOCX [Enter] kembali: ").strip()
                if action == "1":
                    open_document_viewer(active_project_id, doc_id,
                                         client_id=active_client_id)
                elif action == "2":
                    current = get_document(active_project_id, doc_id, client_id=active_client_id)["version"]
                    if not current.get("unverified_sections"):
                        print("Tidak ada bagian yang belum diverifikasi.")
                    else:
                        for item in current.get("unverified_sections") or []:
                            print("-", item)
                        reviewer = input("Nama reviewer (non-sensitif): ").strip()
                        note = input("Catatan acknowledgment: ").strip()
                        try:
                            updated = acknowledge_unverified(active_project_id, doc_id, reviewer, note, client_id=active_client_id)
                            print("Bagian ditandai terverifikasi. Unverified tersisa:",
                                  len(updated["version"].get("unverified_sections", [])))
                        except ValueError as error:
                            print("[INFO]", sanitize_text(error))
                elif action == "3":
                    current = get_document(active_project_id, doc_id, client_id=active_client_id)["version"]
                    if current.get("unverified_sections"):
                        print("Persetujuan ditolak: masih ada bagian yang belum diverifikasi.")
                        print("Gunakan opsi 2 untuk acknowledgment eksplisit per bagian.")
                    elif input("Konfirmasi: Anda telah memeriksa isi dan evidence? (y/n): ").strip().lower() == "y":
                        approved = approve_document(active_project_id, doc_id, client_id=active_client_id)
                        print("Versi disetujui:", approved["version"].get("status"))
                elif action == "4":
                    output = render_approved_docx(active_project_id, doc_id, client_id=active_client_id)
                    print("DOCX dibuat:", output)
            except (ValueError, IndexError, OSError, RuntimeError) as error:
                print("[INFO] Aksi dokumen tidak dapat diselesaikan:", sanitize_text(error))
        elif choice == "7":
            try:
                record = create_user_guide_web_draft(
                    active_project_id, client_id=active_client_id
                )
                manifest, version = record["manifest"], record["version"]
                print("\nDraft dibuat:", manifest["document_id"])
                print("Status:", version["status"])
                print("Bagian perlu ditinjau:", len(version.get("unverified_sections", [])))
                for item in version.get("unverified_sections", []):
                    print("-", item)
                print("Draft tetap NEEDS_REVIEW sampai reviewer mengakui seluruh bagian.")
            except Exception as error:
                print("\n[INFO] Draft AI User Guide tidak dapat dibuat:",
                      sanitize_text(str(error)))
        else:
            print("Pilihan tidak valid.")
    return active_project_id

def run_test_run_menu(active_project_id):
    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("\nTest Run tidak dijalankan.")
            return active_project_id

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
    except Exception as error:
        print("\n[ERROR] Konfigurasi proyek tidak valid.")
        print("Detail:", sanitize_text(error))
        return active_project_id

    if not _project_authorization_allowed(config):
        return active_project_id

    cases = list_test_cases(active_project_id, client_id=active_client_id)
    if not cases:
        print("\nBelum ada Test Case untuk proyek ini.")
        print("Buat Test Case terlebih dahulu melalui modul Test Case.")
        return active_project_id

    approved = [c for c in cases if c.review_status == ReviewStatus.APPROVED
                and c.automation_status.value == "executable"]
    print(f"\nTest Case tersedia: {len(cases)}")
    for c in cases:
        print(f"  - {c.test_case_id}: {c.title} ({c.automation_status.value}, review={c.review_status.value})")

    if not approved:
        print("\nTidak ada test case yang approved dan executable.")
        print("Gunakan menu 14 untuk menyetujui skenario terlebih dahulu.")
        return active_project_id

    run = create_test_run(active_project_id, [c.test_case_id for c in approved], client_id=active_client_id)
    print(f"\nTest Run dibuat: {run.run_id} (hanya approved & executable)")

    base_url = config.base_url
    project_dir = config.project_dir
    profile_dir = resolve_project_path(project_dir, "browser_profile")

    print("\nMenjalankan Test Run...")
    run = execute_test_run(
        active_project_id, run.run_id, base_url, project_dir,
        timeout_ms=30000, max_steps=100, save_report=True,
        require_authorization=True, require_approval=True,
        profile_dir=profile_dir, headless=True,
        client_id=active_client_id,
    )

    summary = run.summary or {}
    print("\n================================")
    print("       HASIL TEST RUN")
    print("================================")
    print("Run ID   :", run.run_id)
    print("Status   :", run.status)
    if getattr(run, "blocked_reason", ""):
        print("Blocked  :", run.blocked_reason)
    print("Total    :", summary.get("total", 0))
    print("Passed   :", summary.get("passed", 0))
    print("Failed   :", summary.get("failed", 0))
    print("Blocked  :", summary.get("blocked", 0))
    print("Skipped  :", summary.get("skipped", 0))
    print("Needs Rv :", summary.get("needs_review", 0))
    if run.report_path:
        print("Report   :", run.report_path)

    runs = list_test_runs(active_project_id)
    print(f"\nRiwayat Test Run: {len(runs)} run")

    return active_project_id


def run_ai_scenario_menu(active_project_id):
    """Generate scenarios from the latest Unified QA report using local-only AI."""
    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("AI Scenario Generator tidak dijalankan.")
            return active_project_id

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
        project_dir = Path(config.project_dir)
        reports_dir = project_dir / "reports"
        reports = sorted(
            reports_dir.glob("unified_qa_*.json"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        ) if reports_dir.is_dir() else []
        if not reports:
            print("\nBelum ada laporan Unified QA.")
            print("Jalankan menu 10 terlebih dahulu untuk mengumpulkan data discovery.")
            return active_project_id

        with reports[0].open("r", encoding="utf-8") as handle:
            report = json.load(handle)
        if report.get("project_id") != active_project_id:
            print("\n[BLOCKED] Project ID laporan tidak sesuai dengan proyek aktif.")
            return active_project_id
        result = report.get("result") or {}
        discovery = result.get("website_discovery")
        if not isinstance(discovery, dict) or not discovery.get("pages"):
            print("\nLaporan terbaru tidak memiliki data Website Discovery.")
            print("Jalankan ulang Unified QA jika discovery sebelumnya tidak berhasil.")
            return active_project_id

        frontend = result.get("frontend") or {}

        # Convert the JSON report tree to attribute-access objects expected by U2.
        from types import SimpleNamespace

        def _as_objects(value):
            if isinstance(value, dict):
                return SimpleNamespace(**{key: _as_objects(item) for key, item in value.items()})
            if isinstance(value, list):
                return [_as_objects(item) for item in value]
            return value

        discovery = _as_objects(discovery)
        image_results = _as_objects(frontend.get("image_results") or [])
        link_results = _as_objects(frontend.get("link_results") or [])
        generic_uat = _as_objects(result.get("generic_uat"))
        auth_result = _as_objects(result.get("authentication_discovery"))
        store = TestCaseStore(project_dir, active_project_id)

        print("\n================================")
        print("     AI SCENARIO GENERATOR")
        print("================================")
        print("Sumber data :", reports[0].name)
        print("Halaman     :", len(discovery.pages or []))
        print("Model lokal :", os.environ.get("AI_QA_AI_MODEL", "llama3.2:1b"))
        print("1. Rule-based (tanpa AI)")
        print("2. AI-assisted (Ollama lokal)")
        print("3. Hybrid (rule-based + AI)")
        mode = input("Pilih mode: ").strip()
        if mode not in ("1", "2", "3"):
            print("Mode tidak valid.")
            return active_project_id

        provider = None
        ai_config = AIConfig.from_env() if mode in ("2", "3") else AIConfig()
        if mode in ("2", "3"):
            if not ai_config.enabled:
                enable = input("AI belum aktif. Aktifkan untuk sesi aplikasi ini? (y/n): ").strip().lower()
                if enable != "y":
                    print("AI tidak diaktifkan. Tidak ada request ke Ollama.")
                    if mode == "2":
                        return active_project_id
                else:
                    os.environ["AI_QA_AI_ENABLED"] = "1"
                    ai_config = AIConfig.from_env()
            if ai_config.enabled:
                provider = OllamaProvider(ai_config)
                status = provider.status()
                print("Status Ollama:", status["reason"])
                if not status["available"]:
                    print("Tidak ada request pembuatan skenario. Periksa Ollama dan model lokal.")
                    if mode == "2":
                        return active_project_id

        common = {
            "discovery_result": discovery,
            "image_results": image_results,
            "link_results": link_results,
            "generic_uat_result": generic_uat,
            "auth_result": auth_result,
            "project_id": active_project_id,
            "store": store,
            "projects_dir": project_dir.parent,
        }
        if mode == "1":
            output = generate_test_scenarios(**common)
        elif mode == "2":
            output = generate_ai_scenarios(**common, provider=provider, config=ai_config)
        else:
            output = generate_hybrid_scenarios(**common, provider=provider, config=ai_config)

        # M4: AI Scenario Enhancement - enhance generated scenarios with AI narration.
        # Enhancement is additive: original steps, status, and review state are kept.
        ai_enhanced = False
        if ai_config and ai_config.enabled:
            try:
                from core.ai_provider import AIConfig as AIProviderConfig

                enhancer_cfg = AIScenarioEnhancerConfig.from_env()
                provider_check = create_provider(AIProviderConfig(
                    enabled=True,
                    provider=enhancer_cfg.provider,
                    endpoint=enhancer_cfg.endpoint,
                    model=enhancer_cfg.model,
                ))
                if provider_check.is_available():
                    enhancer = AIScenarioEnhancer(enhancer_cfg)
                    scenarios_to_enhance = []
                    for test_case in output.get("test_cases", []):
                        item = (
                            test_case.to_dict()
                            if hasattr(test_case, "to_dict")
                            else dict(test_case)
                        )
                        if "title" in item or "description" in item:
                            scenarios_to_enhance.append(item)
                    if scenarios_to_enhance:
                        enhanced_result = enhancer.enhance_scenarios(scenarios_to_enhance)
                        originals = list(output.get("test_cases", []))
                        enhanced_cases = list(originals)
                        applied = 0
                        for index, item in enumerate(enhanced_result.enhanced_scenarios):
                            if index >= len(originals):
                                break
                            original = originals[index]
                            notes = sanitize_text(
                                str(item.get("enhancement_notes") or "")
                            ).strip()
                            observations = item.get("ai_observations")
                            if observations:
                                extra = sanitize_text(str(observations)).strip()
                                if extra:
                                    notes = (notes + " " + extra).strip()
                            description = original.description
                            if notes and notes not in description:
                                description = (
                                    description + " | Catatan AI: " + notes
                                )[:1000]
                            try:
                                confidence = Confidence(
                                    str(item.get("ai_confidence", "")).lower()
                                )
                            except (TypeError, ValueError):
                                confidence = original.confidence
                            enhanced_cases[index] = replace(
                                original,
                                description=description,
                                confidence=confidence,
                            )
                            applied += 1
                        if applied:
                            output["test_cases"] = enhanced_cases
                            ai_enhanced = True
            except Exception as error:
                log_warning(
                    "AI Scenario Enhancement",
                    "Peningkatan narasi AI dilewati: "
                    + sanitize_text(str(error))[:200],
                )
                ai_enhanced = False

        
        print("\nHasil Scenario Generation")
        print("Dibuat     :", output.get("created", 0))
        print("Dilewati   :", output.get("skipped", 0))
        print("Duplikat   :", output.get("duplicates", 0))
        if output.get("errors"):
            print("Gagal simpan:", output.get("errors"))
            for msg in (output.get("error_messages") or []):
                print("  -", sanitize_text(msg))
        print("Test Case tersimpan di project:", active_project_id)
        print("Catatan: seluruh skenario AI berstatus needs_review.")
        log_info(
            "AI Scenario Generation",
            f"Project ID: {active_project_id}; mode: {mode}; "
            f"created: {output.get('created', 0)}; skipped: {output.get('skipped', 0)}.",
        )
    except Exception as error:
        print("\n[ERROR] Scenario generation tidak dapat diselesaikan.")
        print("Detail aman:", sanitize_text(error)[:200])
        log_warning("AI Scenario Generation", "Scenario generation gagal atau dihentikan.")

    return active_project_id


def run_test_case_review_menu(active_project_id):
    """Review and approve/reject generated test scenarios."""
    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            return active_project_id

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
        project_dir = Path(config.project_dir)
    except Exception as error:
        print("\n[ERROR] Konfigurasi proyek tidak valid:", sanitize_text(error))
        return active_project_id

    from core.test_case_model import list_test_cases, set_test_case_review, ReviewStatus

    while True:
        cases = list_test_cases(active_project_id, projects_dir=project_dir.parent, client_id=active_client_id)
        if not cases:
            print("\nBelum ada Test Case untuk proyek ini.")
            return active_project_id

        print("\n--- REVIEW TEST CASES ---")
        print("Project ID:", active_project_id)
        pending = [c for c in cases if c.review_status != ReviewStatus.APPROVED]
        print(f"Total: {len(cases)} | Pending/Rejected: {len(pending)}")
        for index, c in enumerate(cases, 1):
            print(
                f"{index}. [{c.review_status.value}] {c.test_case_id} - {c.title} "
                f"({c.automation_status.value}, {c.category.value})"
            )

        selected = input("Masukkan nomor test case (kosong untuk kembali): ").strip()
        if not selected:
            break
        try:
            number = int(selected)
            c = cases[number - 1]
        except (ValueError, IndexError):
            print("Pilihan tidak valid.")
            continue

        print("\nDetail:")
        print("ID      :", c.test_case_id)
        print("Judul   :", c.title)
        print("Kategori:", c.category.value)
        print("Status  :", c.review_status.value)
        print("Expected:", c.expected_result)
        print("Steps   :")
        for s in c.steps:
            print(f"  {s.step_number}. {s.action.value} {s.target} {s.value}".strip())

        action = input("Aksi: [1] Approve [2] Reject [3] Needs Review [Enter] kembali: ").strip()
        if action == "1":
            reviewer = input("Nama reviewer (non-sensitif): ").strip()
            note = input("Catatan (opsional): ").strip()
            try:
                updated = set_test_case_review(
                    active_project_id, c.test_case_id, ReviewStatus.APPROVED,
                    reviewer=reviewer, note=note, projects_dir=project_dir.parent,
                )
                print("Disetujui:", updated.test_case_id, "oleh", updated.reviewed_by)
            except ValueError as error:
                print("[INFO]", sanitize_text(error))
        elif action == "2":
            reviewer = input("Nama reviewer (non-sensitif): ").strip()
            note = input("Alasan penolakan: ").strip()
            try:
                updated = set_test_case_review(
                    active_project_id, c.test_case_id, ReviewStatus.REJECTED,
                    reviewer=reviewer, note=note, projects_dir=project_dir.parent,
                )
                print("Ditolak:", updated.test_case_id)
            except ValueError as error:
                print("[INFO]", sanitize_text(error))
        elif action == "3":
            try:
                updated = set_test_case_review(
                    active_project_id, c.test_case_id, ReviewStatus.NEEDS_REVIEW,
                    reviewer="", note="", projects_dir=project_dir.parent,
                )
                print("Dipertahankan sebagai needs_review:", updated.test_case_id)
            except ValueError as error:
                print("[INFO]", sanitize_text(error))
        else:
            continue

    return active_project_id


def run_manual_browser_session_menu(active_project_id):
    """Open a headed persistent browser context for authorized manual login."""
    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            return active_project_id

    try:
        config = load_scanner_config(active_project_id, client_id=active_client_id)
        project_dir = Path(config.project_dir)
    except Exception as error:
        print("\n[ERROR] Konfigurasi proyek tidak valid:", sanitize_text(error))
        return active_project_id

    profile_dir = resolve_project_path(project_dir, "browser_profile")
    print("Profile path:", profile_dir)
    start_url = config.base_url
    print("URL awal:", start_url)
    print("Sesi ini menggunakan authorization yang sudah tercatat.")
    try:
        open_manual_browser_session(
            active_project_id, profile_dir, start_url,
            on_ready=lambda: input("Selesai login? Tekan Enter untuk menutup sesi browser..."),
        )
        print("Sesi browser ditutup. Profile tersimpan untuk run berikutnya.")
    except PermissionError as error:
        print("[BLOCKED]", sanitize_text(error))
    except Exception as error:
        print("[ERROR]", sanitize_text(error))
    return active_project_id


def backup_and_rollback_menu():
    """Menu untuk backup dan rollback aplikasi (non-user data).

    Fungsi ini menyediakan antarmuka berbasis teks untuk:
    1. Membuat backup aplikasi (source code, bukan data pengguna).
    2. Daftar backup yang tersedia.
    3. Memverifikasi integritas backup.
    4. Melakukan dry-run rollback.
    5. Melakukan rollback sebenarnya (ke aplikasi sintetik/terpisah).

    Semua operasi menggunakan temporary directory untuk pengujian dan
    tidak menyentuh DataRoot pengguna.
    """
    import tempfile
    from pathlib import Path

    backup_root = None

    while True:
        print("\n-------------------------------")
        print("   Backup dan Rollback Aplikasi")
        print("-------------------------------")
        print("1. Buat backup aplikasi")
        print("2. Daftar backup yang tersedia")
        print("3. Verifikasi integritas backup")
        print("4. Dry-run rollback (tidak mengubah file)")
        print("5. Jalankan rollback (ke aplikasi sintetik)")
        print("0. Kembali ke menu utama")

        choice = input("\nPilih menu: ").strip()

        try:
            if choice == "1":
                print("\nMembuat backup aplikasi...")
                print("Backup akan disimpan di luar DataRoot pengguna.")
                temp_root = Path(tempfile.mkdtemp(prefix="app_backup_"))
                br = temp_root / "backups"
                br.mkdir(parents=True, exist_ok=True)
                manifest = create_backup(br)
                backup_root = br
                print(f"Backup ID     : {manifest['backup_id']}")
                print(f"Waktu         : {manifest['timestamp']}")
                print(f"Jumlah file   : {manifest['file_count']}")
                print(f"Revision Git  : {manifest.get('git_revision') or '(tidak tersedia)'}")
                print(f"Lokasi backup : {br}")
                print("Backup berhasil dibuat.")

            elif choice == "2":
                if backup_root is None:
                    print("\nBelum ada backup root yang ditentukan. Buat backup terlebih dahulu.")
                    continue
                backups = list_backups(backup_root)
                if not backups:
                    print("\nBelum ada backup yang tersedia.")
                else:
                    print("\nDaftar backup:")
                    for b in backups:
                        print(f"  ID     : {b['backup_id']}")
                        print(f"  Waktu  : {b['timestamp']}")
                        print(f"  File   : {b['file_count']}")
                        print(f"  Git    : {b.get('git_revision') or '(tidak tersedia)'}")
                        print(f"  Path   : {b['path']}")
                        print()

            elif choice == "3":
                if backup_root is None:
                    print("\nBelum ada backup root yang ditentukan.")
                    continue
                backups = list_backups(backup_root)
                if not backups:
                    print("\nBelum ada backup yang tersedia.")
                    continue
                for b in backups:
                    v = verify_backup(Path(b["path"]))
                    status = "VALID" if v["valid"] else "INVALID"
                    print(f"\nBackup: {b['backup_id']} -> {status}")
                    if v["errors"]:
                        for e in v["errors"]:
                            print(f"  - {e}")

            elif choice == "4":
                if backup_root is None:
                    print("\nBelum ada backup root yang ditentukan.")
                    continue
                backups = list_backups(backup_root)
                if not backups:
                    print("\nBelum ada backup yang tersedia.")
                    continue
                print("\nPilih backup untuk dry-run:")
                for i, b in enumerate(backups, 1):
                    print(f"  {i}. {b['backup_id']}")
                sel = input("Pilihan: ").strip()
                try:
                    idx = int(sel) - 1
                    selected = backups[idx]
                except (ValueError, IndexError):
                    print("Pilihan tidak valid.")
                    continue
                target = Path(tempfile.mkdtemp(prefix="rollback_test_"))
                _make_synthetic_app_target(target)
                result = rollback(Path(b["path"]), target, dry_run=True)
                print(f"\nDry-run rollback: {'BERHASIL' if result['ok'] else 'GAGAL'}")
                print(f"File yang akan dipulihkan: {len(result['restored_files'])}")
                if result["errors"]:
                    for e in result["errors"]:
                        print(f"  - {e}")

            elif choice == "5":
                if backup_root is None:
                    print("\nBelum ada backup root yang ditentukan.")
                    continue
                backups = list_backups(backup_root)
                if not backups:
                    print("\nBelum ada backup yang tersedia.")
                    continue
                print("\nPilih backup untuk rollback:")
                for i, b in enumerate(backups, 1):
                    print(f"  {i}. {b['backup_id']}")
                sel = input("Pilihan: ").strip()
                try:
                    idx = int(sel) - 1
                    selected = backups[idx]
                except (ValueError, IndexError):
                    print("Pilihan tidak valid.")
                    continue
                print("\n[PERINGATAN] Rollback hanya dilakukan pada aplikasi sintetik")
                print("             di temporary directory. DataRoot pengguna tidak disentuh.")
                konfirmasi = input("Lanjutkan rollback? (ketik 'YA'): ").strip()
                if konfirmasi != "YA":
                    print("Rollback dibatalkan.")
                    continue
                target = Path(tempfile.mkdtemp(prefix="rollback_real_"))
                _make_synthetic_app_target(target)
                result = rollback(Path(b["path"]), target, dry_run=False)
                print(f"\nRollback: {'BERHASIL' if result['ok'] else 'GAGAL'}")
                print(f"File dipulihkan: {len(result['restored_files'])}")
                if result["pre_backup_dir"]:
                    print(f"Cadangan sebelum rollback: {result['pre_backup_dir']}")
                if result["errors"]:
                    for e in result["errors"]:
                        print(f"  - {e}")

            elif choice == "0":
                break

            else:
                print("Pilihan tidak valid.")

        except Exception as error:
            print(f"\n[ERROR] {error}")
            log_error(
                activity="Backup dan Rollback Aplikasi",
                explanation=str(error),
                causes=["Terjadi kesalahan saat menjalankan operasi backup/rollback."],
                actions=["Periksa log untuk detail lebih lanjut."],
            )


def _make_synthetic_app_target(target: Path) -> None:
    """Buat aplikasi sintetik minimal untuk tujuan pengujian rollback."""
    target.mkdir(parents=True, exist_ok=True)
    (target / "agent.py").write_text("print('synthetic agent')\n", encoding="utf-8")
    (target / "requirements.txt").write_text("playwright==1.65.1\n", encoding="utf-8")
    core_dir = target / "core"
    core_dir.mkdir()
    (core_dir / "data_paths.py").write_text("APP_ROOT = Path('.')\n", encoding="utf-8")


def ai_finding_analysis_menu(active_project_id):
    """Run AI finding analysis on the latest Unified QA report.

    Alur:
    1. Cari laporan Unified QA terbaru
    2. Validasi project/client
    3. Jalankan analyze_findings_for_report
    4. Simpan sidecar dan tampilkan hasil

    """
    if not active_project_id:
        print("\nBelum ada proyek aktif.")
        active_project_id = select_active_project()
        if not active_project_id:
            print("AI Finding Analysis tidak dijalankan.")
            return active_project_id

    try:
        from pathlib import Path
        from modules.ai_workflow import analyze_findings_for_report

        config = load_scanner_config(active_project_id, client_id=active_client_id)
        project_dir = Path(config.project_dir)
        reports_dir = project_dir / "reports"
        reports = sorted(
            reports_dir.glob("unified_qa_*.json"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        ) if reports_dir.is_dir() else []
        if not reports:
            print("\nBelum ada laporan Unified QA.")
            print("Jalankan menu 10 terlebih dahulu untuk mengumpulkan data discovery.")
            return active_project_id

        with reports[0].open("r", encoding="utf-8") as handle:
            report = json.load(handle)
        if report.get("project_id") != active_project_id:
            print("\n[BLOCKED] Project ID laporan tidak sesuai dengan proyek aktif.")
            return active_project_id

        result = report.get("result") or {}
        print("\n=== AI Finding Analysis ===")
        print("Laporan: " + reports[0].name)
        print("Jumlah temuan: " + str(len(result.get("findings", []))))

        # Validasi sederhana
        if not result.get("findings"):
            print("\nTemukan tidak ada temuan di laporan ini.")
            return active_project_id

        # Jalankan analisis AI off (default)
        # AI tetap OFF secara default; konfigurasi environment dapat mengaktifkannya.
        from modules.ai_integration import AIIntegrationConfig

        ai_enabled = os.environ.get("AI_QA_AI_ENABLED", "").strip().lower() in {
            "1", "true", "yes", "on"
        }
        ai_config = AIIntegrationConfig(
            ai_enabled=ai_enabled,
            ai_provider=os.environ.get("AI_QA_AI_PROVIDER", "ollama").strip() or "ollama",
            ai_model=os.environ.get("AI_QA_AI_MODEL", "qwen2.5:3b").strip() or "qwen2.5:3b",
            ai_endpoint=os.environ.get(
                "AI_QA_AI_ENDPOINT", "http://localhost:11434"
            ).strip() or "http://localhost:11434",
        )
        record = analyze_findings_for_report(
            active_project_id, reports[0],
            client_id=active_client_id, ai_config=ai_config,
        )

        print("\n=== Hasil ===")
        print(f"Schema: {record.schema_version}")
        print(f"Analysis Mode: {record.analysis_mode}")
        print(f"AI OFF: ai_enabled={record.ai_enabled}, ai_used={record.ai_used}")
        print(f"Review Status: {record.review_status}")
        print("Sidecar analisis tidak disimpan (mode Menu 18).")
        print("\nUntuk merview, gunakan menu 14 (Review Test Cases) atau menu manual.")
    except Exception as error:
        print("\n[ERROR] AI Finding Analysis gagal:")
        print("Detail: " + str(error))

    return active_project_id


def main():
    active_project_id = None

    log_info(
        "Menjalankan aplikasi",
        "AI QA Assistant berhasil dimulai."
    )

    while True:
        show_menu(active_project_id)
        choice = input("\nPilih menu: ").strip()

        try:
            if choice == "1":
                check_template()

            elif choice == "2":
                show_structure()

            elif choice == "3":
                active_project_id = project_manager_menu(
                    active_project_id
                )

            elif choice == "4":
                active_project_id = run_frontend_homepage_scanner(
                    active_project_id
                )
            
            elif choice == "5":
                active_project_id = run_generic_uat_inspection(
                    active_project_id
                )

            elif choice == "6":
                active_project_id = run_authentication_discovery(active_project_id)

            elif choice == "7":
                active_project_id = run_documentation_generator(active_project_id)

            elif choice == "8":
                active_project_id = run_evidence_viewer(active_project_id)

            elif choice == "9":
                log_info(
                    "Menutup aplikasi",
                    "Pengguna menutup AI QA Assistant secara normal."
                )
                print("AI QA Assistant ditutup.")
                break

            elif choice == "10":
                active_project_id = run_unified_qa_inspection(active_project_id)

            elif choice == "11":
                active_project_id = manage_project_authorization(active_project_id)

            elif choice == "12":
                active_project_id = run_test_run_menu(active_project_id)

            elif choice == "13":
                active_project_id = run_ai_scenario_menu(active_project_id)

            elif choice == "14":
                active_project_id = run_test_case_review_menu(active_project_id)

            elif choice == "15":
                active_project_id = run_manual_browser_session_menu(active_project_id)

            elif choice == "16":
                active_project_id = manage_clients(active_project_id)

            elif choice == "17":
                backup_and_rollback_menu()
            elif choice == "18":
                active_project_id = ai_finding_analysis_menu(active_project_id)

            else:
                print("Pilihan tidak valid.")
                log_warning(
                    "Memilih menu",
                    "Pengguna memasukkan pilihan menu yang tidak tersedia."
                )

        except Exception as error:
            print("\n[ERROR] Terjadi kesalahan pada aplikasi.")
            print("Silakan periksa folder logs.")

            log_exception(
                "Menjalankan menu aplikasi",
                error,
                "Aplikasi mengalami kesalahan yang tidak tertangani.",
                [
                    "Jangan menghapus file log.",
                    "Periksa log untuk petunjuk penanganan."
                ]
            )


if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        log_warning(
            "Menghentikan aplikasi",
            "Aplikasi dihentikan menggunakan keyboard (Ctrl+C)."
        )
        print("\nAplikasi dihentikan.")

    except Exception as error:
        print("\n[ERROR] Aplikasi mengalami kesalahan fatal.")
        print("Silakan periksa folder logs.")

        log_exception(
            "Kesalahan fatal aplikasi",
            error,
            "Aplikasi berhenti akibat kesalahan yang tidak tertangani."
        )
