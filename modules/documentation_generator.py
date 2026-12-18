"""Generate conservative QA document drafts from observed project reports."""
from datetime import datetime, timezone
import json

from core.data_paths import get_projects_dir
from core.project_manager import (
    PROJECTS_DIR,
    get_project,
    get_project_directory,
    validate_project_id,
)
from core.document_manager import create_document, list_documents, acknowledge_unverified
from core.document_content_model import create_document_content, make_section
from core.evidence_manager import list_evidence, verify_evidence
from core.test_case_model import get_test_case, list_test_cases


def _projects_dir(client_id=None):
    """Return the project base directory for a namespace.

    ``PROJECTS_DIR`` stays the legacy single-tenant base so existing callers
    and tests that patch this module attribute keep working. Client mode uses
    the DataRoot client namespace instead of the legacy location.
    """
    if client_id is None:
        return PROJECTS_DIR
    return get_projects_dir(client_id)


def _reports(project_id, client_id=None):
    validate_project_id(project_id)
    get_project(project_id, client_id=client_id)
    project_root = get_project_directory(project_id, client_id=client_id)
    root = (project_root / "reports").resolve()
    try:
        root.relative_to(project_root)
    except ValueError:
        raise ValueError("Folder laporan berada di luar proyek.") from None
    if not root.exists():
        return []
    if root.is_symlink():
        raise ValueError("Folder laporan tidak boleh berupa symbolic link.")
    records = []
    for path in sorted(root.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if payload.get("project_id") == project_id:
            records.append((path.name, payload))
    return records


def _evidence_for_page(project_id, page_url, evidence_records, client_id=None):
    for item in evidence_records:
        if item.get("evidence_type") != "screenshot":
            continue
        evidence_id = item.get("evidence_id")
        if item.get("page_url") == page_url and evidence_id and verify_evidence(
            project_id, evidence_id, client_id=client_id
        ):
            return evidence_id
    return None


def _report_result(records, inspection_type):
    for name, payload in records:
        if payload.get("inspection_type") == inspection_type:
            return name, payload.get("result") or {}
    return None, None


def _generic_uat_from_records(records):
    """Return a generic_uat-shaped result, falling back to unified_qa."""
    name, result = _report_result(records, "generic_uat")
    if result is not None and (result.get("pages") or []):
        return name, result
    # Fall back to the generic_uat embedded in a unified_qa report.
    uname, unified = _report_result(records, "unified_qa")
    if unified is not None:
        embedded = unified.get("generic_uat")
        if isinstance(embedded, dict) and (embedded.get("pages") or []):
            return (uname, embedded)
        # Last resort: build page observations from website_discovery.
        wd = unified.get("website_discovery")
        if isinstance(wd, dict) and (wd.get("pages") or []):
            pages = []
            for p in wd.get("pages") or []:
                if not isinstance(p, dict):
                    continue
                pages.append({
                    "page_url": p.get("url") or p.get("page_url"),
                    "http_status": p.get("http_status"),
                    "status": p.get("status"),
                    "component_summary": p.get("component_counts") or {},
                    "title": p.get("title"),
                })
            return (uname, {"pages": pages, "findings": (embedded or {}).get("findings") or []})
    if result is not None:
        return name, result
    return None, None


def _text(value, fallback="Belum tersedia"):
    if value is None or value == "":
        return fallback
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value)


def _page_rows(pages):
    rows = []
    for page in pages:
        rows.append([
            _text(page.get("page_url"), "-"),
            _text(page.get("http_status")),
            f"Needs Review (status inspeksi sumber: {_text(page.get('status'), 'Tidak tersedia')})",
            _text(page.get("component_summary"), "{}"),
        ])
    return rows or [["Belum ada halaman pada laporan", "-", "Needs Review", "{}"]]


def _latest_test_run(records):
    """Return the newest test_run result payload, or None."""
    for name, payload in records:
        if payload.get("inspection_type") == "test_run":
            return name, payload.get("result") or {}
    return None, None


def _discovery_result(records):
    """Return the newest discovery-like result (unified_qa or generic_uat)."""
    name, payload = _report_result(records, "unified_qa")
    if payload is not None:
        wd = payload.get("website_discovery")
        if isinstance(wd, dict) and wd.get("pages"):
            return name, wd
    # Fallback to generic_uat pages shaped like discovery pages.
    name, payload = _report_result(records, "generic_uat")
    if payload is not None and payload.get("pages"):
        return name, payload
    return None, None


def _status_to_uat(status):
    mapping = {
        "passed": "Sesuai",
        "failed": "Tidak sesuai",
        "blocked": "Belum bisa dicoba",
        "skipped": "Belum dicoba",
        "needs_review": "Needs Review",
        "timeout": "Belum bisa dicoba",
    }
    return mapping.get(str(status).lower(), "Belum dicoba")


def _category_label(value):
    labels = {
        "page_load": "Pemuatan halaman",
        "navigation": "Navigasi",
        "link_check": "Tautan",
        "image_check": "Gambar",
        "form_structure": "Formulir",
        "ui_component": "Komponen UI",
        "responsive": "Responsif",
        "accessibility": "Aksesibilitas",
        "authentication": "Autentikasi",
        "security": "Keamanan",
        "other": "Lainnya",
    }
    return labels.get(str(value), str(value))


def _make_uat_sections(project, result, evidence_records, test_run_result=None, client_id=None):
    pages = result.get("pages") or []
    findings = result.get("findings") or []
    project_name = project.get("project_name", "Belum tersedia")
    base_url = project.get("website_url") or project.get("web_url") or project.get("base_url") or (
        pages[0].get("page_url") if pages else "Belum tersedia"
    )
    project_id = project.get("project_id")

    # Resolve test cases for enrichment when a run exists.
    test_case_map = {}
    if project_id:
        try:
            for tc in list_test_cases(
                project_id,
                projects_dir=_projects_dir(client_id),
                client_id=client_id,
            ):
                test_case_map[tc.test_case_id] = tc
        except Exception:
            test_case_map = {}

    rows = []
    if test_run_result is not None:
        executions = test_run_result.get("execution_results") or []
        for er in executions:
            tc_id = er.get("test_case_id") or "-"
            tc = test_case_map.get(tc_id)
            steps_text = ""
            if tc is not None and tc.steps:
                steps_text = "; ".join(
                    f"{s.step_number}. {s.action.value} {s.target}".strip()
                    for s in tc.steps
                )
            elif er.get("executed_steps"):
                steps_text = "; ".join(
                    f"{s.get('step_number', '')}. {s.get('action', '')} {s.get('message', '')}".strip()
                    for s in (er.get("executed_steps") or [])
                )
            if not steps_text:
                steps_text = "Langkah belum tersedia"
            data_uji = "Tidak ditentukan"
            expected = tc.expected_result if tc is not None else "Tidak ditentukan"
            if not expected:
                expected = "Tidak ditentukan"
            actual = er.get("actual_result") or "Belum dicoba"
            module = _category_label(tc.category.value if tc is not None else "other")
            scenario = tc.title if tc is not None else tc_id
            evidence_ids = er.get("evidence_ids") or []
            evidence_text = ", ".join(evidence_ids) if evidence_ids else "Tidak ada"
            rows.append([
                tc_id,
                module,
                scenario,
                steps_text,
                data_uji,
                expected,
                actual,
                _status_to_uat(er.get("status")),
                evidence_text,
            ])
    else:
        rows = None

    if rows is None:
        # Fallback template (no test run yet).
        rows = [
            ["TBD-001", "Belum ditentukan", "Belum disusun", "Belum disusun",
             "Belum ditentukan", "Harus ditetapkan sebelum pengujian",
             "Belum diuji", "Belum dicoba", "Tidak ada"]
        ]

    sections = [
        make_section("1. Informasi Dokumen", [
            {"type": "table", "headers": ["Informasi", "Detail"], "rows": [
                ["Proyek", _text(project_name)],
                ["Aplikasi yang Diuji", "Website dan fitur yang termasuk dalam lingkup UAT (perlu konfirmasi)"],
                ["Alamat Website", _text(base_url)],
                ["Versi Dokumen", "Draft 1"],
                ["Tanggal Pembaruan", datetime.now(timezone.utc).date().isoformat()],
                ["Aktor Pengujian", "Pengunjung tanpa login; status member belum diverifikasi"],
                ["Lingkungan dan Versi Aplikasi", "Diisi sebelum pengujian"],
                ["Nama Penguji dan Periode UAT", "Diisi sebelum pengujian"],
            ]},
        ], "uat-document-info"),
        make_section("2. Pendahuluan", [
            {"type": "paragraph", "text": "Dokumen ini merupakan draft acuan User Acceptance Testing. Sumber awal berupa laporan observasi Generic UAT dan, bila tersedia, hasil Test Run aktual. Laporan inspeksi DOM tidak dengan sendirinya membuktikan fungsi bisnis berjalan sesuai harapan."},
            {"type": "heading", "text": "2.1 Tujuan Pengujian"},
            {"type": "paragraph", "text": "Menyiapkan pencatatan pengujian penerimaan terhadap fungsi website yang telah disepakati. Tujuan dan skenario final perlu dikonfirmasi oleh pemilik produk dan penguji."},
            {"type": "heading", "text": "2.2 Kriteria Penerimaan"},
            {"type": "paragraph", "text": "Kriteria penerimaan belum tersedia pada sumber inspeksi. Kriteria harus disepakati sebelum UAT; status Tidak sesuai, Belum bisa dicoba, Belum diuji, atau Tidak berlaku perlu ditinjau bersama pihak terkait."},
            {"type": "heading", "text": "2.3 Lingkup Pengujian"},
            {"type": "paragraph", "text": "Lingkup sementara dibatasi pada halaman yang tercatat dalam laporan Generic UAT. Modul, cakupan fungsional, dan pemisahan skenario Guest/Member belum ditetapkan oleh laporan tersebut."},
            {"type": "table", "headers": ["Halaman terobservasi", "HTTP", "Status inspeksi", "Komponen terdeteksi"], "rows": _page_rows(pages)},
            {"type": "heading", "text": "2.4 Ketentuan Pelaksanaan"},
            {"type": "bullet_list", "items": [
                "Lengkapi identitas penguji, lingkungan, versi aplikasi, akun uji, dan periode pelaksanaan sebelum UAT.",
                "Isi langkah pengujian, data uji, dan hasil yang diharapkan berdasarkan kebutuhan yang disetujui.",
                "Kolom status diisi setelah tindakan benar-benar diuji dan hasilnya diamati.",
                "Jangan melakukan submit form, transaksi, atau perubahan data tanpa otorisasi eksplisit.",
                "Catat kendala dan evidence menggunakan ID test case yang dapat ditelusuri.",
            ]},
        ], "uat-introduction"),
        make_section("3. Skenario Pengujian", [
            {"type": "paragraph", "text": "Daftar berikut berisi skenario dari hasil Test Run aktual bila tersedia; jika belum, merupakan kerangka pengisian. Laporan inspeksi DOM tidak menyediakan skenario fungsional, langkah uji, data uji, atau expected result."},
            {"type": "table", "headers": [
                "ID Test Case", "Modul / Fitur", "Skenario Pengujian", "Langkah Pengujian",
                "Data Uji", "Hasil yang Diharapkan", "Actual Result", "Status",
                "Evidence"
            ], "rows": rows},
        ], "uat-test-scenarios"),
        make_section("4. Catatan Pengujian", [
            {"type": "paragraph", "text": "Isi bagian ini setelah pelaksanaan UAT. Gunakan ID Test Case dari tabel skenario agar kendala dan evidence dapat ditelusuri."},
            {"type": "table", "headers": ["ID Test Case", "Yang Terjadi", "Catatan atau Kendala", "Foto atau Tautan"], "rows": [
                ["Belum ada catatan", "Belum diuji", "Diisi saat UAT", "Evidence ditambahkan setelah diverifikasi"]
            ]},
        ], "uat-test-notes"),
    ]

    # Summary counts
    summary_rows = []
    if test_run_result is not None and isinstance(test_run_result.get("summary"), dict):
        s = test_run_result.get("summary") or {}
        summary_rows = [
            ["Sesuai", str(s.get("passed", 0))],
            ["Tidak sesuai", str(s.get("failed", 0))],
            ["Belum bisa dicoba", str(s.get("blocked", 0))],
            ["Belum dicoba", str(s.get("skipped", 0))],
            ["Needs Review", str(s.get("needs_review", 0))],
            ["Tidak berlaku", "0"],
        ]
    else:
        summary_rows = [
            ["Sesuai", "Belum dihitung"],
            ["Tidak sesuai", "Belum dihitung"],
            ["Belum bisa dicoba", "Belum dihitung"],
            ["Belum dicoba", "1 template; jumlah final mengikuti test case"],
            ["Needs Review", "Belum dihitung"],
            ["Tidak berlaku", "Belum ditentukan"],
        ]

    sections.append(make_section("5. Persetujuan Hasil Pengujian", [
        {"type": "paragraph", "text": "Bagian persetujuan diisi setelah seluruh skenario yang disepakati ditinjau. Draft ini belum menyatakan aplikasi diterima."},
        {"type": "table", "headers": ["Rekap Status", "Jumlah"], "rows": summary_rows},
        {"type": "paragraph", "text": "Hasil akhir: Belum diputuskan (Diterima / Diterima bersyarat / Belum diterima)."},
        {"type": "paragraph", "text": "Catatan atau syarat yang perlu diselesaikan: diisi saat review."},
        {"type": "table", "headers": ["Peran", "Nama", "Tanggal", "Paraf atau Tanda Tangan"], "rows": [
            ["Penguji", "Diisi", "Diisi", "Diisi"],
            ["Pendamping dari tim", "Diisi", "Diisi", "Diisi"],
            ["Wakil pengguna", "Diisi", "Diisi", "Diisi"],
        ]},
    ], "uat-approval"))

    for page in pages:
        url = page.get("page_url") if isinstance(page, dict) else getattr(page, "page_url", None)
        if not url and isinstance(page, dict):
            url = page.get("url")
        evidence_id = _evidence_for_page(
            project.get("project_id"), url, evidence_records, client_id=client_id
        ) if url else None
        if evidence_id:
            sections.append(make_section("Evidence observasi", [
                {"type": "image", "evidence_id": evidence_id, "caption": f"Screenshot observasi: {url}", "alt": "Screenshot halaman yang diamati"}
            ]))

    unverified = []
    if test_run_result is not None:
        unverified = [
            "Tujuan, kriteria penerimaan, dan ruang lingkup final perlu disetujui.",
            "Skenario Guest/Member, langkah, data uji, dan expected result sebagian perlu konfirmasi.",
            "Bagian member harus diperbarui hanya setelah alur member diamati.",
        ]
    else:
        unverified = [
            "Tujuan, kriteria penerimaan, dan ruang lingkup final perlu disetujui.",
            "Skenario Guest/Member, langkah, data uji, dan expected result belum tersedia dari laporan Generic UAT.",
            "Actual result dan status setiap test case harus diisi setelah pengujian nyata.",
            "Status halaman pada laporan Generic UAT adalah status inspeksi, bukan bukti keberhasilan fungsi bisnis.",
        ]
    return sections, unverified
def _make_web_guide_sections(project, result, evidence_records, client_id=None):
    pages = result.get("pages") or []
    project_name = project.get("project_name", "Belum tersedia")
    base_url = project.get("base_url") or project.get("website_url") or project.get("web_url") or (
        (pages[0].get("page_url") if isinstance(pages[0], dict) else getattr(pages[0], "url", None))
        if pages else "Belum tersedia"
    )
    project_id = project.get("project_id")

    nav_rows = []
    seen_links = set()
    for page in pages:
        if isinstance(page, dict):
            src = page.get("page_url") or page.get("url") or "-"
            links = page.get("internal_links") or []
        else:
            src = getattr(page, "url", None) or getattr(page, "page_url", None) or "-"
            links = getattr(page, "internal_links", ()) or ()
        for link in links:
            if link in seen_links:
                continue
            seen_links.add(link)
            nav_rows.append([src, link])
    if not nav_rows:
        nav_rows = [["Belum ada navigasi yang diamati", "Tidak tersedia"]]

    page_rows = []
    component_rows = []
    type_counts = {}
    for page in pages:
        if isinstance(page, dict):
            url = page.get("page_url") or page.get("url") or "-"
            title = page.get("title") or "-"
            http_status = page.get("http_status")
            page_type = page.get("page_type") or "unknown"
            counts = page.get("component_counts") or {}
        else:
            url = getattr(page, "url", None) or getattr(page, "page_url", None) or "-"
            title = getattr(page, "title", None) or "-"
            http_status = getattr(page, "http_status", None)
            page_type = getattr(page, "page_type", None) or "unknown"
            counts = getattr(page, "component_counts", None) or {}
        page_rows.append([url, title, page_type, _text(http_status), json.dumps(counts, sort_keys=True) if counts else "{}"])
        type_counts[page_type] = type_counts.get(page_type, 0) + 1
        if counts:
            component_rows.append([url, ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))])

    if not page_rows:
        page_rows = [["Belum ada halaman pada laporan", "-", "-", "-", "{}"]]
    if not component_rows:
        component_rows = [["Belum ada komponen yang diamati", "Tidak tersedia"]]

    structure_rows = [[ptype, str(count)] for ptype, count in sorted(type_counts.items())] or [["Tidak tersedia", "0"]]

    sections = [
        make_section("Ruang Lingkup", [
            {"type": "paragraph", "text": "Panduan ini disusun dari hasil Website Discovery aktual. Isi, navigasi, dan komponen didokumentasikan sebagaimana diamati; langkah operasional hanya ditulis bila dapat dibuktikan dari observasi."},
            {"type": "paragraph", "text": "Bagian pengunjung dan member dipisahkan hanya apabila alur member telah dikonfirmasi. Keberadaan autentikasi pada website tidak otomatis membuktikan seluruh fitur member."},
        ], "web-guide-scope"),
        make_section("1. Informasi Website", [
            {"type": "table", "headers": ["Informasi", "Detail"], "rows": [
                ["Proyek", _text(project_name)],
                ["Alamat Website", _text(base_url)],
                ["Jumlah halaman diamati", str(len(pages))],
                ["Sumber observasi", "Website Discovery (Unified QA)"],
            ]},
        ], "web-guide-info"),
        make_section("2. Ringkasan Struktur", [
            {"type": "paragraph", "text": "Ringkasan berikut mengelompokkan halaman berdasarkan klasifikasi konservatif dari URL dan komponen DOM."},
            {"type": "table", "headers": ["Jenis halaman", "Jumlah"], "rows": structure_rows},
        ], "web-guide-structure"),
        make_section("3. Daftar Halaman", [
            {"type": "paragraph", "text": "Daftar berikut menunjukkan halaman yang benar-benar diamati. Tujuan bisnis halaman harus dikonfirmasi sebelum dijadikan instruksi pengguna."},
            {"type": "table", "headers": ["URL Halaman", "Judul", "Jenis", "HTTP", "Komponen"], "rows": page_rows},
        ], "web-guide-pages"),
        make_section("4. Navigasi dan Hubungan Halaman", [
            {"type": "paragraph", "text": "Tautan internal yang diamati selama discovery. Tidak ada asumsi tentang urutan penggunaan."},
            {"type": "table", "headers": ["Halaman sumber", "Tautan internal yang diamati"], "rows": nav_rows},
        ], "web-guide-navigation"),
        make_section("5. Komponen dan Fitur yang Ditemukan", [
            {"type": "paragraph", "text": "Komponen berikut tercatat dari penghitungan DOM. Keberadaan komponen tidak membuktikan fungsi bisnis selesai."},
            {"type": "table", "headers": ["URL Halaman", "Komponen teramati"], "rows": component_rows},
        ], "web-guide-components"),
        make_section("6. Cara Penggunaan Berdasarkan Observasi", [
            {"type": "paragraph", "text": "Langkah operasional per fitur belum dapat ditulis dari observasi DOM saja. Panduan ini mencatat jalur navigasi yang benar-benar diamati (lihat bagian 4) dan elemen yang tersedia (bagian 5)."},
            {"type": "paragraph", "text": "Tambahkan instruksi pengguna hanya setelah alur pengguna diverifikasi secara manual dan disetujui reviewer."},
        ], "web-guide-usage"),
        make_section("7. Screenshot yang Tersedia", [
            {"type": "paragraph", "text": "Screenshot hanya disertakan apabila terdaftar pada Evidence Manager dan lolos verifikasi integritas."},
        ], "web-guide-evidence"),
    ]
    for page in pages:
        if isinstance(page, dict):
            url = page.get("page_url") or page.get("url")
        else:
            url = getattr(page, "url", None) or getattr(page, "page_url", None)
        evidence_id = _evidence_for_page(
            project_id, url, evidence_records, client_id=client_id
        ) if url else None
        if evidence_id:
            sections.append(make_section("Screenshot halaman website", [
                {"type": "image", "evidence_id": evidence_id, "caption": str(url), "alt": "Screenshot halaman website"}
            ]))
    return sections, [
        "Tujuan halaman dan navigasi perlu dikonfirmasi melalui eksplorasi manual.",
        "Instruksi fitur dan langkah penggunaan belum diverifikasi.",
        "Bagian member harus diperbarui hanya setelah alur member diamati.",
    ]


def _make_cms_guide_sections(project, records):
    cms_reports = [(name, payload.get("result") or {}) for name, payload in records
                   if payload.get("inspection_type") == "cms_exploration"]
    cms_url = project.get("cms_url")
    rows = [
        ["CMS URL", _text(cms_url)],
        ["Laporan eksplorasi CMS", ", ".join(name for name, _ in cms_reports) if cms_reports else "Belum tersedia"],
        ["Login dan dashboard", "Belum diverifikasi"],
        ["Menu dan submenu", "Belum diamati"],
        ["Field dan tombol", "Belum diamati"],
        ["Prosedur tambah/edit/hapus", "Belum diverifikasi; tidak ada operasi data yang dijalankan"],
    ]
    sections = [
        make_section("Ruang Lingkup", [
            {"type": "paragraph", "text": "Panduan ini mengikuti struktur User Guide CMS: akses login, dashboard, navigasi menu, penjelasan field/tombol, dan langkah penggunaan fitur. Nama menu dan instruksi harus mengikuti tampilan CMS yang benar-benar diamati."},
            {"type": "paragraph", "text": "Data, angka, dan status pada screenshot harus berasal dari evidence aktual. Jangan gunakan contoh sebagai fakta konfigurasi klien."},
        ], "cms-guide-scope"),
        make_section("VERSION HISTORY", [
            {"type": "table", "headers": ["Version", "Date", "Author", "Change Log"], "rows": [
                ["Draft 1", datetime.now(timezone.utc).date().isoformat(), "Belum ditentukan", "Inisiasi kerangka; menunggu eksplorasi CMS"]
            ]},
        ], "cms-guide-version"),
        make_section("1. Login", [
            {"type": "paragraph", "text": "Langkah login belum dapat ditulis karena halaman login CMS dan prosedurnya belum diverifikasi. Jangan memasukkan kredensial ke dokumen atau log."},
        ], "cms-guide-login"),
        make_section("2. Dashboard", [
            {"type": "paragraph", "text": "Deskripsi dashboard, ringkasan, navigasi, dan kontrol akun menunggu observasi CMS."},
        ], "cms-guide-dashboard"),
        make_section("3. Menu dan Pengelolaan Konten", [
            {"type": "paragraph", "text": "Nama menu/submenu, fungsi halaman, field, tombol, serta prosedur tambah/edit/hapus akan ditambahkan berdasarkan eksplorasi read-only dan verifikasi yang diizinkan."},
            {"type": "table", "headers": ["Item", "Kondisi Sumber"], "rows": rows},
        ], "cms-guide-management"),
    ]
    unverified = [
        "Login dan dashboard CMS belum diverifikasi.",
        "Menu, submenu, field, tombol, dan hak akses belum diamati.",
        "Prosedur tambah/edit/hapus belum diverifikasi; tidak ada operasi data yang dijalankan.",
    ]
    return sections, unverified, bool(cms_reports), [name for name, _ in cms_reports]


def generate_document_draft(project_id, document_type, client_id=None):
    """Create a conservative, template-shaped draft without inferring test outcomes.

    Args:
        project_id: Project identifier.
        document_type: One of UAT, UAT_Web, UAT_CMS, User_Guide_Web,
            User_Guide_CMS.
        client_id: Optional client namespace. When provided, the project,
            reports, evidence, test cases, and stored document are resolved
            inside that client's namespace. When None (default), the legacy
            single-tenant namespace is used, preserving previous behavior.
    """
    if document_type not in ("UAT", "UAT_Web", "UAT_CMS", "User_Guide_Web", "User_Guide_CMS"):
        raise ValueError("Jenis dokumen tidak didukung.")
    # Backward-compatible alias: legacy "UAT" is the Website UAT.
    if document_type == "UAT":
        document_type = "UAT_Web"
    project = get_project(project_id, client_id=client_id)
    project["project_id"] = project_id
    records = _reports(project_id, client_id=client_id)
    evidence_records = list_evidence(project_id, client_id=client_id)
    titles = {
        "UAT_Web": "Dokumen User Acceptance Testing - Website",
        "UAT_CMS": "Dokumen User Acceptance Testing - CMS",
        "User_Guide_Web": "Panduan Penggunaan Website",
        "User_Guide_CMS": "Panduan Penggunaan Web CMS",
    }
    title = titles[document_type]
    sources = []
    cms_source_available = False
    target_scope = "web" if document_type.endswith("_Web") else "cms"

    if document_type == "UAT_Web":
        # Prefer actual Test Run results; fall back to Generic UAT observations.
        # Generic UAT may be embedded in a Unified QA report, so resolve it
        # from either source to keep page data consistent.
        test_run_name, test_run_result = _latest_test_run(records)
        report_name, result = _generic_uat_from_records(records)
        if result is None and test_run_result is None:
            raise ValueError("BLOCKED: laporan Generic UAT belum tersedia. Jalankan Generic UAT Inspection terlebih dahulu.")
        if report_name is not None:
            sources.append(report_name)
        if test_run_name is not None:
            sources.append(test_run_name)
        if result is None:
            result = {"pages": [], "findings": []}
        sections, unverified = _make_uat_sections(
            project, result, evidence_records, test_run_result, client_id=client_id
        )
        status = "NEEDS_REVIEW"
    elif document_type == "UAT_CMS":
        sections, unverified, cms_source_available, cms_sources = _make_cms_guide_sections(project, records)
        sources.extend(cms_sources)
        status = "NEEDS_REVIEW" if cms_source_available else "BLOCKED"
    elif document_type == "User_Guide_Web":
        # Prefer discovery from Unified QA; fall back to Generic UAT pages.
        report_name, result = _discovery_result(records)
        if result is None:
            raise ValueError("BLOCKED: laporan Generic UAT/observasi website belum tersedia.")
        sources.append(report_name)
        sections, unverified = _make_web_guide_sections(
            project, result, evidence_records, client_id=client_id
        )
        status = "NEEDS_REVIEW"
    else:
        sections, unverified, cms_source_available, cms_sources = _make_cms_guide_sections(project, records)
        sources.extend(cms_sources)
        status = "NEEDS_REVIEW" if cms_source_available else "BLOCKED"

    metadata = {
        "project_id": project_id,
        "project_name": project.get("project_name", project_id),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_note": "Draft berbasis sumber yang tersedia; bagian yang belum diverifikasi ditandai untuk review.",
        "target_scope": target_scope,
        "template_reference": {
            "UAT_Web": "Sample-UAT.docx",
            "UAT_CMS": "Sample-UAT.docx",
            "User_Guide_Web": "Struktur panduan website; perlu eksplorasi website",
            "User_Guide_CMS": "Sample-User_Guide_CMS.docx",
        }[document_type],
    }
    content = create_document_content(
        document_type=document_type,
        title=title,
        sections=sections,
        metadata=metadata,
        page_settings={
            "size": "A4", "orientation": "portrait",
            "margin_top_mm": 20, "margin_bottom_mm": 20,
            "margin_left_mm": 20, "margin_right_mm": 20,
        },
    )
    return create_document(
        project_id=project_id,
        document_type=document_type,
        title=f"{title} - {project.get('project_name', project_id)}",
        content=content,
        status=status,
        source_summary={"report_files": sources, "evidence_count": len(evidence_records)},
        unverified_sections=unverified,
        client_id=client_id,
    )


def list_project_document_drafts(project_id, document_type=None, client_id=None):
    """List project documents, optionally scoped to a client namespace."""
    return list_documents(project_id, document_type, client_id=client_id)
