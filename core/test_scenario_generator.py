"""Rule-based Test Scenario Generator (Checkpoint U2).

Transforms Website Discovery and inspection results into structured Test Cases
(core/test_case_model.py). No AI/LLM, no browser, no network.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Optional
from urllib.parse import urlsplit

from core.test_case_model import (
    TestCase, TestStep, TestStepAction, TestCaseCategory,
    AutomationStatus, GeneratedBy, Confidence, create_test_case,
    update_test_case,
)
from core.security import sanitize_text


def _now():
    return datetime.now(timezone.utc).isoformat()


def _page_url(page):
    if isinstance(page, dict):
        return page.get("url") or page.get("final_url") or ""
    return getattr(page, "url", None) or getattr(page, "final_url", None) or ""


def _page_status(page):
    if isinstance(page, dict):
        return page.get("status")
    return getattr(page, "status", None)


def _status_str(v):
    if v is None:
        return ""
    val = getattr(v, "value", v)
    return str(val).lower()

def _component_counts(page):
    if isinstance(page, dict):
        raw = page.get("component_counts")
    else:
        raw = getattr(page, "component_counts", None)
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return raw
    if hasattr(raw, "__dict__"):
        return dict(vars(raw))
    return {}


def _internal_links(discovery_result):
    if discovery_result is None:
        return []
    if isinstance(discovery_result, dict):
        pages = discovery_result.get("pages") or ()
        links = discovery_result.get("internal_links") or ()
    else:
        pages = getattr(discovery_result, "pages", ()) or ()
        links = getattr(discovery_result, "internal_links", ()) or ()
    out = []
    for p in (links or ()):
        if isinstance(p, str):
            out.append(p)
    # also collect from pages
    for page in (pages or ()):
        if isinstance(page, dict):
            for l in (page.get("internal_links") or ()):
                if isinstance(l, str):
                    out.append(l)
        else:
            for l in (getattr(page, "internal_links", ()) or ()):
                if isinstance(l, str):
                    out.append(l)
    # dedup preserve order
    seen = set()
    result = []
    for u in out:
        if u not in seen:
            seen.add(u)
            result.append(u)
    return result


def _discovery_pages(discovery_result):
    if discovery_result is None:
        return []
    if isinstance(discovery_result, dict):
        return list(discovery_result.get("pages") or ())
    return list(getattr(discovery_result, "pages", ()) or ())


def _dedup_key(category, source_pages, title):
    return (str(category), tuple(sorted(source_pages or ())), str(title).strip().lower())


def _existing_cases(store):
    cases = {}
    try:
        for tc in store.list_test_cases():
            cases[_dedup_key(tc.category, tc.source_pages, tc.title)] = tc
    except Exception:
        pass
    return cases


def _is_refreshable(existing):
    """Only untouched rule-based cases may be refreshed by a regeneration.

    Approved or rejected cases carry a human decision and are never rewritten.
    """
    if getattr(existing, "reviewed_at", "") or getattr(existing, "reviewed_by", ""):
        return False
    review = getattr(existing, "review_status", None)
    if str(getattr(review, "value", review)).lower() != "needs_review":
        return False
    generated = getattr(existing, "generated_by", None)
    return str(getattr(generated, "value", generated)).lower() == GeneratedBy.RULE_BASED.value


def _steps_signature(steps):
    return tuple(
        (s.step_number, s.action.value, s.target, s.expected, s.value)
        for s in (steps or ())
    )


def _refresh_case(existing, candidate, projects_dir):
    """Rewrite the generated body of an unreviewed case. Returns True if changed."""
    updates = {}
    if _steps_signature(existing.steps) != _steps_signature(candidate.steps):
        updates["steps"] = [s.to_dict() for s in candidate.steps]
    if existing.expected_result != candidate.expected_result:
        updates["expected_result"] = candidate.expected_result
    if existing.description != candidate.description:
        updates["description"] = candidate.description
    existing_auto = getattr(existing.automation_status, "value", existing.automation_status)
    candidate_auto = getattr(candidate.automation_status, "value", candidate.automation_status)
    if existing_auto != candidate_auto:
        updates["automation_status"] = candidate.automation_status
    if not updates:
        return False
    update_test_case(
        existing.project_id,
        existing.test_case_id,
        projects_dir=projects_dir,
        **updates,
    )
    return True


def _join_labels(labels):
    labels = list(labels)
    if len(labels) <= 1:
        return "".join(labels)
    if len(labels) == 2:
        return labels[0] + " dan " + labels[1]
    return ", ".join(labels[:-1]) + ", dan " + labels[-1]


def generate_test_scenarios(
    discovery_result=None,
    image_results=None,
    link_results=None,
    generic_uat_result=None,
    auth_result=None,
    project_id=None,
    store=None,
    projects_dir=None,
):
    """Generate Test Cases from discovery/inspection results.

    Returns dict: {"test_cases": [TestCase,...], "created": int, "skipped": int,
    "duplicates": int, "refreshed": int}.
    """
    scenarios = []
    created = 0
    skipped = 0
    duplicates = 0
    refreshed = 0
    existing_cases = {}
    if store is not None:
        existing_cases = _existing_cases(store)
    refresh_root = store.project_dir.parent if store is not None else None

    new_keys = set()

    def _add(tc, key):
        nonlocal created, duplicates, refreshed, skipped
        if key in new_keys:
            duplicates += 1
            skipped += 1
            return False
        existing = existing_cases.get(key)
        if existing is not None:
            if _is_refreshable(existing) and _refresh_case(existing, tc, refresh_root):
                refreshed += 1
                return False
            duplicates += 1
            skipped += 1
            return False
        new_keys.add(key)
        scenarios.append(tc)
        created += 1
        return True

    # 1. Page Load scenarios (from discovered pages)
    pages = _discovery_pages(discovery_result)
    for page in pages:
        url = _page_url(page)
        status = _page_status(page)
        if not url:
            skipped += 1
            continue
        # Create page load scenario for all discovered pages
        title = f"Page load: {url}"
        key = _dedup_key(TestCaseCategory.PAGE_LOAD, (url,), title)
        steps = (TestStep(step_number=1, action=TestStepAction.NAVIGATE, target=url,
                          expected="Halaman dapat diakses dan merespons HTTP 2xx."),
                 TestStep(step_number=2, action=TestStepAction.INSPECT, target="document.title",
                          expected="Judul halaman tersedia."),
                 TestStep(step_number=3, action=TestStepAction.SCREENSHOT, target="",
                          expected="Screenshot halaman terdaftar sebagai evidence eksekusi."))

        auto = AutomationStatus.EXECUTABLE
        conf = Confidence.HIGH if str(status).lower() == "passed" else Confidence.LOW
        tc = TestCase(
            test_case_id="TC-TMP-20261130-0000",  # placeholder, assigned on persist
            project_id=project_id or "",
            title=title,
            description="Skenario otomatis berdasarkan Website Discovery: memeriksa halaman dapat diakses.",
            category=TestCaseCategory.PAGE_LOAD,
            source_pages=(url,),
            preconditions=("Website dapat diakses.",),
            steps=steps,
            expected_result="Halaman merespons HTTP 2xx dan judul tersedia.",
            automation_status=auto,
            generated_by=GeneratedBy.RULE_BASED,
            confidence=conf,
            created_at=_now(),
            updated_at=_now(),
        )
        # ID assigned later if persisting; for now keep placeholder replaced by store
        _add(tc, key)

    # 2. Internal Navigation scenarios
    links = _internal_links(discovery_result)
    for link in links:
        title = f"Navigation: {link}"
        key = _dedup_key(TestCaseCategory.NAVIGATION, (link,), title)
        steps = (TestStep(step_number=1, action=TestStepAction.NAVIGATE, target=link,
                          expected="Halaman tujuan dapat diakses."),)
        tc = TestCase(
            test_case_id="TC-TMP-20261130-0000",
            project_id=project_id or "",
            title=title,
            description="Skenario otomatis: memeriksa navigasi internal.",
            category=TestCaseCategory.NAVIGATION,
            source_pages=(link,),
            preconditions=("Halaman sumber dapat diakses.",),
            steps=steps,
            expected_result="Tautan internal merespons HTTP 2xx.",
            automation_status=AutomationStatus.EXECUTABLE,
            generated_by=GeneratedBy.RULE_BASED,
            confidence=Confidence.HIGH,
            created_at=_now(),
            updated_at=_now(),
        )
        _add(tc, key)

    # 3. Image Inspection scenarios
    imgs = list(image_results or [])
    if imgs:
        broken = [r for r in imgs if _status_str(getattr(r, "status", None)) == "failed"]
        title = "Image inspection: verify images load"
        src = tuple(sorted(set(_page_url(p) for p in pages if _page_url(p)))) or ()
        key = _dedup_key(TestCaseCategory.IMAGE_CHECK, src, title)
        if not src:
            # No discovered page means there is no valid navigation target.
            skipped += 1
        else:
            home = src[0]
            tc = TestCase(
                test_case_id="TC-TMP-20261130-0000",
                project_id=project_id or "",
                title=title,
                description="Skenario otomatis: memeriksa seluruh gambar merespons HTTP 2xx dan dapat didekode.",
                category=TestCaseCategory.IMAGE_CHECK,
                source_pages=src,
                preconditions=("Halaman dapat diakses.",),
                steps=(TestStep(step_number=1, action=TestStepAction.NAVIGATE, target=home,
                                expected="Halaman dapat diakses dan merespons HTTP 2xx."),
                       TestStep(step_number=2, action=TestStepAction.INSPECT, target="img",
                                expected="Semua gambar valid.")),
                expected_result="Semua gambar merespons HTTP 2xx dan dapat didekode browser.",
                automation_status=AutomationStatus.EXECUTABLE,
                generated_by=GeneratedBy.RULE_BASED,
                confidence=Confidence.HIGH,
                created_at=_now(),
                updated_at=_now(),
            )
            _add(tc, key)
        for r in broken:
            url = getattr(r, "image_url", None) or ""
            t = f"Broken image: {url}"
            k = _dedup_key(TestCaseCategory.IMAGE_CHECK, (url,), t)
            tc2 = TestCase(
                test_case_id="TC-TMP-20261130-0000",
                project_id=project_id or "",
                title=t,
                description="Skenario otomatis: gambar tidak dapat dimuat (HTTP error).",
                category=TestCaseCategory.IMAGE_CHECK,
                source_pages=(url,),
                preconditions=("Halaman dapat diakses.",),
                steps=(),
                expected_result="Temuan discovery: gambar mengembalikan HTTP error dan perlu ditinjau.",
                automation_status=AutomationStatus.UNSUPPORTED,
                generated_by=GeneratedBy.RULE_BASED,
                confidence=Confidence.HIGH,
                created_at=_now(),
                updated_at=_now(),
            )
            _add(tc2, k)

    # 4. Link Inspection scenarios
    links = list(link_results or [])
    if links:
        broken_links = [r for r in links if _status_str(getattr(r, "status", None)) == "failed"]
        title = "Link inspection: verify internal links"
        src = tuple(sorted(set(_page_url(p) for p in pages if _page_url(p)))) or ()
        key = _dedup_key(TestCaseCategory.LINK_CHECK, src, title)
        if not src:
            skipped += 1
        else:
            home = src[0]
            tc = TestCase(
                test_case_id="TC-TMP-20261130-0000",
                project_id=project_id or "",
                title=title,
                description="Skenario otomatis: memeriksa seluruh tautan pada halaman.",
                category=TestCaseCategory.LINK_CHECK,
                source_pages=src,
                preconditions=("Halaman dapat diakses.",),
                steps=(TestStep(step_number=1, action=TestStepAction.NAVIGATE, target=home,
                                expected="Halaman dapat diakses dan merespons HTTP 2xx."),
                       TestStep(step_number=2, action=TestStepAction.INSPECT, target="a[href]",
                                expected="Semua tautan valid.")),
                expected_result=(
                    "Tautan internal merespons HTTP 2xx; anchor memiliki target pada halaman."
                ),
                automation_status=AutomationStatus.EXECUTABLE,
                generated_by=GeneratedBy.RULE_BASED,
                confidence=Confidence.HIGH,
                created_at=_now(),
                updated_at=_now(),
            )
            _add(tc, key)
        for r in broken_links:
            url = getattr(r, "link_url", None) or ""
            t = f"Broken link: {url}"
            k = _dedup_key(TestCaseCategory.LINK_CHECK, (url,), t)
            tc2 = TestCase(
                test_case_id="TC-TMP-20261130-0000",
                project_id=project_id or "",
                title=t,
                description="Skenario otomatis: tautan tidak dapat diakses (HTTP error).",
                category=TestCaseCategory.LINK_CHECK,
                source_pages=(url,),
                preconditions=("Halaman dapat diakses.",),
                steps=(),
                expected_result="Temuan discovery: tautan mengembalikan HTTP error dan perlu ditinjau.",
                automation_status=AutomationStatus.UNSUPPORTED,
                generated_by=GeneratedBy.RULE_BASED,
                confidence=Confidence.HIGH,
                created_at=_now(),
                updated_at=_now(),
            )
            _add(tc2, k)

    # 5. UI Structure scenarios (from component counts)
    ui_selectors = []
    ui_home = ""
    for page in pages:
        cc = _component_counts(page) or {}
        page_found = []
        if cc.get("navigation"):
            page_found.append("nav")
        if cc.get("buttons"):
            page_found.append("button")
        if cc.get("forms"):
            page_found.append("form")
        if page_found and not ui_home:
            ui_home = _page_url(page)
        for selector in page_found:
            if selector not in ui_selectors:
                ui_selectors.append(selector)
    ui_selectors = [s for s in ("nav", "button", "form") if s in ui_selectors]
    if ui_selectors:
        src = tuple(sorted(set(_page_url(p) for p in pages if _page_url(p)))) or ()
        home = ui_home or (src[0] if src else "")
        labels = {"nav": "navigasi", "button": "tombol", "form": "form"}
        human = [labels[s] for s in ui_selectors]
        if not home:
            skipped += 1
        else:
            title = "UI structure: verify key components present"
            key = _dedup_key(TestCaseCategory.UI_COMPONENT, src, title)
            tc = TestCase(
                test_case_id="TC-TMP-20261130-0000",
                project_id=project_id or "",
                title=title,
                description=(
                    "Skenario otomatis (heuristic): memeriksa keberadaan "
                    + _join_labels(human) + "."
                ),
                category=TestCaseCategory.UI_COMPONENT,
                source_pages=src,
                preconditions=("Halaman dapat diakses.",),
                steps=(TestStep(step_number=1, action=TestStepAction.NAVIGATE, target=home,
                                expected="Halaman dapat diakses dan merespons HTTP 2xx."),
                       TestStep(step_number=2, action=TestStepAction.INSPECT,
                                target=", ".join(ui_selectors),
                                expected="Komponen terdeteksi.")),
                expected_result=(
                    "Elemen " + _join_labels(human) + " terdeteksi pada halaman."
                ),
                automation_status=AutomationStatus.EXECUTABLE,
                generated_by=GeneratedBy.RULE_BASED,
                confidence=Confidence.MEDIUM,
                created_at=_now(),
                updated_at=_now(),
            )
            _add(tc, key)

    # 6. Basic Accessibility scenarios (from UAT findings)
    uat = generic_uat_result
    uat_findings = []
    if uat is not None:
        uat_findings = getattr(uat, "findings", ()) or []
    if uat_findings:
        src = tuple(sorted(set(getattr(f, "page_url", "") for f in uat_findings if getattr(f, "page_url", "")))) or ()
        title = "Accessibility: verify labels, alt, and href"
        key = _dedup_key(TestCaseCategory.ACCESSIBILITY, src, title)
        tc = TestCase(
            test_case_id="TC-TMP-20261130-0000",
            project_id=project_id or "",
            title=title,
            description="Skenario otomatis (heuristic): memeriksa atribut aksesibilitas berdasarkan temuan UAT.",
            category=TestCaseCategory.ACCESSIBILITY,
            source_pages=src,
            preconditions=("Halaman dapat diakses.",),
            steps=(TestStep(step_number=1, action=TestStepAction.INSPECT, target="a, button, input, img", expected="Atribut aksesibilitas terdeteksi."),),
            expected_result="Tautan, tombol, input, dan gambar memiliki label/alt/href yang memadai.",
            automation_status=AutomationStatus.NEEDS_REVIEW,
            generated_by=GeneratedBy.RULE_BASED,
            confidence=Confidence.MEDIUM,
            created_at=_now(),
            updated_at=_now(),
        )
        _add(tc, key)

    # 7. Authentication scenario (observation, needs_review)
    auth = auth_result
    if auth is not None:
        classification = getattr(auth, "classification", None)
        if classification == "LOGIN_DETECTED":
            pages = getattr(auth, "pages", ()) or ()
            src = tuple(sorted(set(getattr(p, "page_url", "") for p in pages if getattr(p, "page_url", "")))) or ()
            if not src:
                src = tuple(sorted(set(_page_url(p) for p in pages if _page_url(p)))) or ()
            title = "Authentication: login form present (observation)"
            key = _dedup_key(TestCaseCategory.AUTHENTICATION, src, title)
            tc = TestCase(
                test_case_id="TC-TMP-20261130-0000",
                project_id=project_id or "",
                title=title,
                description="Skenario otomatis (observation): indikasi login terdeteksi. Bukan bug.",
                category=TestCaseCategory.AUTHENTICATION,
                source_pages=src,
                preconditions=("Halaman dapat diakses.",),
                steps=(TestStep(step_number=1, action=TestStepAction.INSPECT, target="form, input[type=password]", expected="Indikasi login terdeteksi."),),
                expected_result="Indikasi autentikasi terdeteksi (observasi, bukan bug).",
                automation_status=AutomationStatus.NEEDS_REVIEW,
                generated_by=GeneratedBy.RULE_BASED,
                confidence=Confidence.MEDIUM,
                created_at=_now(),
                updated_at=_now(),
            )
            _add(tc, key)

    # Assign IDs and persist if store provided
    if store is None:
        _date = datetime.now(timezone.utc).strftime("%Y%m%d")
        _pid = project_id or "TMP"
        for i, tc in enumerate(scenarios):
            # replace placeholder id
            object.__setattr__(tc, "test_case_id", f"TC-{_pid}-{_date}-{i+1:04d}")
    final_cases = []
    persisted = 0
    errors = []
    for index, tc in enumerate(scenarios):
        if store is not None:
            try:
                base_dir = store.project_dir.parent if store is not None else None
                created_tc = create_test_case(
                    project_id=project_id or tc.project_id,
                    title=tc.title,
                    description=tc.description,
                    category=tc.category,
                    source_pages=tc.source_pages,
                    preconditions=tc.preconditions,
                    steps=[s.to_dict() for s in tc.steps],
                    expected_result=tc.expected_result,
                    automation_status=tc.automation_status,
                    generated_by=tc.generated_by,
                    confidence=tc.confidence,
                    projects_dir=base_dir,
                )
                final_cases.append(created_tc)
                persisted += 1
            except Exception as exc:
                errors.append(str(exc))
                try:
                    object.__setattr__(
                        tc, "test_case_id",
                        f"TC-TMP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{index + 1:04d}",
                    )
                except Exception:
                    pass
                final_cases.append(tc)
        else:
            final_cases.append(tc)

    return {
        "test_cases": final_cases,
        "created": (persisted if store is not None else len(final_cases)),
        "skipped": skipped,
        "duplicates": duplicates,
        "refreshed": refreshed,
        "total_candidates": len(scenarios) + skipped + duplicates,
        "errors": len(errors),
        "error_messages": errors,
    }
