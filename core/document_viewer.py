"""Read-only A4 print preview for validated semantic QA document content."""
import math
import re
import struct
import tkinter as tk
from tkinter import ttk, messagebox
import tkinter.font as tkfont
from pathlib import Path

from core.evidence_manager import list_evidence, verify_evidence
from core.document_manager import get_document
from core.document_content_model import validate_document_content
from core.data_paths import get_projects_dir
from core.path_safety import resolve_project_directory, resolve_project_path


PAGE_W = 794
PAGE_H = 1123
MARGIN_X = 76
MARGIN_TOP = 76
MARGIN_BOTTOM = 68
CONTENT_W = PAGE_W - (2 * MARGIN_X)
CONTENT_BOTTOM = PAGE_H - MARGIN_BOTTOM
BLUE = "#1F4E78"
LIGHT_BLUE = "#D9EAF7"
GRID = "#8A9AA8"
TEXT = "#202124"

# One screenshot may use at most one content column/page, and one caption
# line plus its spacing must still fit underneath it.
CAPTION_RESERVE = 28
IMAGE_BOX_H = CONTENT_BOTTOM - MARGIN_TOP - CAPTION_RESERVE
PORTRAIT_IMAGE_W = 470
VIEWPORT_PATTERN = re.compile(r"(\d+)\s*[x×]\s*(\d+)")


def _png_dimensions(path):
    """Return (width, height) from a PNG IHDR header, or None when unreadable."""
    try:
        with open(path, "rb") as handle:
            header = handle.read(24)
    except OSError:
        return None
    if (
        len(header) < 24
        or header[:8] != b"\x89PNG\r\n\x1a\n"
        or header[12:16] != b"IHDR"
    ):
        return None
    width, height = struct.unpack(">II", header[16:24])
    if width <= 0 or height <= 0:
        return None
    return width, height


def _viewport_dimensions(metadata):
    """Return the recorded viewport size from evidence metadata, if present.

    Only values that were actually stored are used. Nothing is inferred about
    the device when the metadata is missing or malformed.
    """
    if not isinstance(metadata, dict):
        return None
    candidate = metadata.get("viewport")
    if candidate is None:
        candidate = (metadata.get("viewport_width"), metadata.get("viewport_height"))
    if not candidate or not isinstance(candidate, (str, dict, list, tuple)):
        return None
    if isinstance(candidate, str):
        match = VIEWPORT_PATTERN.search(candidate)
        if not match:
            return None
        width, height = int(match.group(1)), int(match.group(2))
    elif isinstance(candidate, dict):
        try:
            width, height = int(candidate["width"]), int(candidate["height"])
        except (KeyError, TypeError, ValueError):
            return None
    else:
        if len(candidate) != 2:
            return None
        try:
            width, height = int(candidate[0]), int(candidate[1])
        except (TypeError, ValueError):
            return None
    if width <= 0 or height <= 0:
        return None
    return width, height


def _orientation(width, height):
    """Return 'landscape' or 'portrait'; equal sides are not classified."""
    if width <= 0 or height <= 0:
        return None
    if width > height:
        return "landscape"
    if height > width:
        return "portrait"
    return None


def _fitted_subsample_zoom(width, height, box_width, box_height,
                           max_denominator=16):
    """Return (subsample, zoom) integers that shrink an image to fit a box.

    Tk only scales photo images by integer factors. A rational factor
    ``zoom / subsample`` keeps the original aspect ratio, never crops, and
    only ever downscales (no stretching). The drawn size always fits the box.
    """
    if width <= 0 or height <= 0:
        return 1, 1
    exact = min(box_width / width, box_height / height, 1.0)
    if exact >= 1:
        return 1, 1
    candidates = []
    for denominator in range(1, max_denominator + 1):
        numerator = int(exact * denominator)
        while numerator >= 1:
            drawn_w = math.ceil(width / denominator) * numerator
            drawn_h = math.ceil(height / denominator) * numerator
            if drawn_w <= box_width and drawn_h <= box_height:
                factor = numerator / denominator
                aspect = abs((drawn_w / drawn_h) - (width / height))
                candidates.append((factor, numerator, denominator, aspect))
                break
            numerator -= 1
    if not candidates:
        return max(1, math.ceil(width / box_width),
                   math.ceil(height / box_height)), 1
    best_factor = max(item[0] for item in candidates)
    # Stay near the largest usable factor, then prefer the integer factors
    # whose ceil rounding distorts the original aspect ratio the least.
    plausible = [item for item in candidates if item[0] >= best_factor * 0.95]
    _, numerator, denominator, _ = min(plausible, key=lambda item: item[3])
    return denominator, numerator


def image_layout(metadata, width, height, max_width=CONTENT_W,
                 max_height=IMAGE_BOX_H, portrait_width=PORTRAIT_IMAGE_W):
    """Return the page layout for one screenshot without touching the file.

    Device orientation is taken from recorded viewport metadata when it
    exists; otherwise only the image dimensions decide it. Desktop evidence
    keeps the full content column (landscape slot) while mobile evidence is
    bounded to a narrower portrait slot. Aspect ratio is always preserved.
    """
    if width <= 0 or height <= 0:
        return {"width": 0, "height": 0, "orientation": None}
    viewport = _viewport_dimensions(metadata)
    orientation = (
        _orientation(*viewport) if viewport else _orientation(width, height)
    )
    box_width = max_width
    if orientation == "portrait":
        box_width = min(portrait_width, max_width)
    subsample, zoom = _fitted_subsample_zoom(width, height, box_width, max_height)
    return {
        "width": math.ceil(width / subsample) * zoom,
        "height": math.ceil(height / subsample) * zoom,
        "orientation": orientation,
    }



class DocumentViewer:
    """A semantic-block A4 renderer. Zoom scales a fixed logical page layout."""

    def __init__(self, project_id, document_id, client_id=None):
        self.project_id = project_id
        self.document_id = document_id
        self.client_id = client_id
        # Fail-closed: klien harus aktif dan project milik klien.
        if client_id is not None:
            from core.client_registry import get_client
            client = get_client(client_id)
            if client.get("status") != "active":
                raise ValueError(f"Klien tidak aktif: {client_id}")
        record = get_document(project_id, document_id, client_id=client_id)
        self.manifest, self.version = record["manifest"], record["version"]
        self.content = validate_document_content(self.version["content"])
        self.zoom_percent = 100
        self.page_index = 0
        self._image_refs = []
        self.evidence_records = list_evidence(project_id, client_id=client_id)

        self.root = tk.Tk()
        self.root.title(f"Print Preview - {self.content['title']}")
        window_width, window_height = self._window_size()
        self.root.geometry(f"{window_width}x{window_height}")
        self.zoom_percent = self._fit_zoom(window_width)
        self._fonts = self._make_fonts()
        self.pages = self._paginate()
        self._build()
        self._draw_page()

    def _window_size(self):
        """Return a preview window size that still fits smaller screens."""
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        return (
            max(640, min(1100, screen_width - 80)),
            max(480, min(850, screen_height - 120)),
        )

    @staticmethod
    def _fit_zoom(window_width):
        """Pick a starting zoom that shows the full page width."""
        available = max(240, window_width - 70)
        return max(60, min(100, int(available * 100 / PAGE_W)))

    def _make_fonts(self):
        return {
            "title": tkfont.Font(self.root, family="Arial", size=20, weight="bold"),
            "h1": tkfont.Font(self.root, family="Arial", size=16, weight="bold"),
            "h2": tkfont.Font(self.root, family="Arial", size=13, weight="bold"),
            "h3": tkfont.Font(self.root, family="Arial", size=11, weight="bold"),
            "body": tkfont.Font(self.root, family="Arial", size=10),
            "body_bold": tkfont.Font(self.root, family="Arial", size=10, weight="bold"),
            "small": tkfont.Font(self.root, family="Arial", size=9),
            "table_header": tkfont.Font(self.root, family="Arial", size=9, weight="bold"),
            "table_body": tkfont.Font(self.root, family="Arial", size=9),
            "caption": tkfont.Font(self.root, family="Arial", size=9, slant="italic"),
        }

    def _wrap(self, text, font, max_width):
        words = str(text).split()
        if not words:
            return [""]
        lines, current = [], ""
        for word in words:
            candidate = word if not current else current + " " + word
            if font.measure(candidate) <= max_width:
                current = candidate
                continue
            if current:
                lines.append(current)
                current = ""
            fragment = ""
            for character in word:
                candidate_fragment = fragment + character
                if fragment and font.measure(candidate_fragment) > max_width:
                    lines.append(fragment)
                    fragment = character
                else:
                    fragment = candidate_fragment
            current = fragment
        if current:
            lines.append(current)
        return lines

    def _new_page(self, pages):
        pages.append([])
        return MARGIN_TOP

    def _evidence_image_path(self, record):
        """Resolve a registered evidence image inside the project evidence dir.

        Menggunakan resolve_project_directory/resolve_project_path agar traversal,
        absolute path, drive/UNC path, dan symlink escape ditolak sesuai kemampuan
        resolver yang ada. client_id menentukan namespace project yang diharapkan.
        """
        try:
            validated_client_id = self.client_id
            projects_dir = get_projects_dir(validated_client_id)
            project_root = resolve_project_directory(projects_dir, self.project_id)
            evidence_root = resolve_project_path(project_root, "evidence")
            image_path = resolve_project_path(evidence_root, record["file_path"])
        except (KeyError, OSError, ValueError):
            return None
        if image_path.is_symlink() or image_path.suffix.lower() != ".png":
            return None
        return image_path

    def _image_layout(self, evidence_id):
        """Measure one screenshot for pagination without decoding it in Tk."""
        record = next((item for item in self.evidence_records
                       if item.get("evidence_id") == evidence_id), None)
        if record is None:
            return None
        image_path = self._evidence_image_path(record)
        if image_path is None:
            return None
        size = _png_dimensions(image_path)
        if size is None:
            return None
        return image_layout(record.get("metadata"), size[0], size[1])

    def _paginate(self):
        pages = [[]]
        y = MARGIN_TOP
        operations = pages[-1]
        section_start_pages = []

        def new_page():
            nonlocal y, operations
            pages.append([])
            operations = pages[-1]
            y = MARGIN_TOP

        def ensure(height):
            nonlocal y
            if y + height > CONTENT_BOTTOM and operations:
                new_page()

        def add_text(text, font_key, before=0, after=6, indent=0, marker=None, align="left"):
            nonlocal y
            font = self._fonts[font_key]
            y += before
            lines = self._wrap(text, font, CONTENT_W - indent)
            line_h = max(font.metrics("linespace") + 3, 14)
            for index, line in enumerate(lines):
                ensure(line_h)
                operations.append({
                    "kind": "text", "x": MARGIN_X + indent, "y": y,
                    "text": line, "font": font_key,
                    "marker": marker if index == 0 else None,
                    "align": align,
                })
                y += line_h
            y += after

        # Cover page: centered title and project identity.
        y = 285
        add_text(self.content["title"], "title", after=18, align="center")
        add_text(self.project_id, "title", after=8, align="center")
        add_text("User Acceptance Testing", "h2", after=10, align="center")
        add_text(f"{self.version.get('version', 'Draft 1')} | {self.version.get('status', 'NEEDS_REVIEW')}",
                 "body", after=0, align="center")
        new_page()

        # Contents page generated from semantic section headings.
        add_text("Daftar Isi", "h1", after=18)
        toc_ops = operations
        for section in self.content["sections"]:
            add_text(section["title"], "body", after=8)
        new_page()

        for section in self.content["sections"]:
            section_start_pages.append((section["title"], len(pages)))
            add_text(section["title"], "h1", before=8, after=8)
            for block in section["blocks"]:
                kind = block["type"]
                if kind == "heading":
                    key = {1: "h1", 2: "h2", 3: "h3"}[block["level"]]
                    add_text(block["text"], key, before=8, after=6)
                elif kind == "paragraph":
                    add_text(block["text"], "body", before=2, after=9)
                elif kind in ("bullet_list", "numbered_list"):
                    for index, item in enumerate(block["items"], 1):
                        marker = "•" if kind == "bullet_list" else f"{index}."
                        add_text(item, "body", before=1, after=4, indent=20, marker=marker)
                elif kind == "table":
                    if block.get("caption"):
                        add_text(block["caption"], "caption", before=4, after=5)
                    headers = block["headers"]
                    col_count = len(headers)
                    widths = [CONTENT_W / col_count] * col_count
                    normalized_headers = [str(value).strip().lower() for value in headers]
                    if col_count == 2:
                        widths = [CONTENT_W * 0.32, CONTENT_W * 0.68]
                    elif col_count == 4 and any("paraf" in h or "tanda tangan" in h for h in normalized_headers):
                        widths = [CONTENT_W * 0.16, CONTENT_W * 0.22, CONTENT_W * 0.20, CONTENT_W * 0.42]
                    elif col_count >= 6:
                        widths = [CONTENT_W * 0.11] + [CONTENT_W * 0.89 / (col_count - 1)] * (col_count - 1)

                    def row_lines(values, font_key):
                        font = self._fonts[font_key]
                        return [self._wrap(value, font, max(24, width - 14))
                                for value, width in zip(values, widths)]

                    all_rows = [(headers, True)] + [(row, False) for row in block["rows"]]
                    for values, is_header in all_rows:
                        key = "table_header" if is_header else "table_body"
                        wrapped = row_lines(values, key)
                        line_count = max((len(cell) for cell in wrapped), default=1)
                        line_height = self._fonts[key].metrics("linespace") + 4
                        row_height = max(30, line_count * line_height + 14)
                        ensure(row_height)
                        operations.append({
                            "kind": "table_row", "x": MARGIN_X, "y": y,
                            "widths": widths, "height": row_height,
                            "cells": wrapped, "header": is_header,
                            "line_height": line_height,
                        })
                        y += row_height
                    y += 10
                elif kind == "image":
                    layout = self._image_layout(block["evidence_id"])
                    image_width = layout["width"] if layout else CONTENT_W
                    image_height = layout["height"] if layout else 24
                    ensure(image_height + 28)
                    operations.append({
                        "kind": "image",
                        "x": MARGIN_X + max(0, (CONTENT_W - image_width) // 2),
                        "y": y,
                        "width": image_width, "height": image_height,
                        "orientation": layout["orientation"] if layout else None,
                        "evidence_id": block["evidence_id"],
                        "caption": block.get("caption", ""),
                    })
                    y += image_height + 8
                    if block.get("caption"):
                        add_text(block["caption"], "caption", after=8)
                elif kind == "page_break":
                    new_page()

        # Append logical page references to the contents entries.
        toc_lines = [op for op in toc_ops if op.get("kind") == "text"]
        toc_font = self._fonts["body"]
        dot_width = max(1, toc_font.measure("."))
        for index, (title, page_number) in enumerate(section_start_pages):
            if index + 1 < len(toc_lines):
                page_label = str(page_number)
                occupied = toc_font.measure(title) + toc_font.measure(page_label) + toc_font.measure("  ")
                dot_count = max(3, int((CONTENT_W - occupied) / dot_width))
                toc_lines[index + 1]["text"] = f"{title}  {'.' * dot_count}  {page_label}"
        return pages or [[]]

    def _build(self):
        toolbar = ttk.Frame(self.root, padding=8)
        toolbar.pack(fill="x")
        ttk.Button(toolbar, text="◀ Sebelumnya", command=self._previous).pack(side="left")
        self.page_label = ttk.Label(toolbar, text="")
        self.page_label.pack(side="left", padx=12)
        ttk.Button(toolbar, text="Berikutnya ▶", command=self._next).pack(side="left")
        ttk.Button(toolbar, text="−", width=3, command=lambda: self._set_zoom(-10)).pack(side="left", padx=(20, 2))
        ttk.Button(toolbar, text="+", width=3, command=lambda: self._set_zoom(10)).pack(side="left")
        self.zoom_label = ttk.Label(toolbar, text="100%")
        self.zoom_label.pack(side="left", padx=8)
        ttk.Label(toolbar, text=f"Status: {self.version.get('status', '-')}").pack(side="right")
        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, background="#777777", highlightthickness=0)
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.root.bind("<Prior>", lambda _event: self._previous())
        self.root.bind("<Next>", lambda _event: self._next())

    def _draw_page(self):
        self.canvas.delete("all")
        scale = self.zoom_percent / 100
        page_w, page_h = int(PAGE_W * scale), int(PAGE_H * scale)
        origin_x, origin_y = 30, 25
        self.canvas.configure(scrollregion=(0, 0, page_w + 80, page_h + 60))
        self.canvas.create_rectangle(
            origin_x, origin_y, origin_x + page_w, origin_y + page_h,
            fill="white", outline="#333333"
        )
        self._image_refs = []

        def sx(value):
            return origin_x + int(value * scale)

        def sy(value):
            return origin_y + int(value * scale)

        for op in self.pages[self.page_index]:
            if op["kind"] == "text":
                base_font = self._fonts[op["font"]]
                font_size = max(5, int(round(base_font.cget("size") * scale)))
                weight = "bold" if base_font.cget("weight") == "bold" else "normal"
                slant = base_font.cget("slant")
                font = ("Arial", font_size, weight, slant)
                if op.get("marker"):
                    self.canvas.create_text(
                        sx(op["x"] - 18), sy(op["y"]), anchor="nw",
                        text=op["marker"], font=font, fill=TEXT
                    )
                if op.get("align") == "center":
                    self.canvas.create_text(
                        sx(PAGE_W / 2), sy(op["y"]), anchor="n",
                        text=op["text"], font=font, fill=TEXT,
                        width=max(100, int(CONTENT_W * scale)), justify="center"
                    )
                else:
                    self.canvas.create_text(
                        sx(op["x"]), sy(op["y"]), anchor="nw",
                        text=op["text"], font=font, fill=TEXT
                    )
            elif op["kind"] == "table_row":
                x, y = sx(op["x"]), sy(op["y"])
                row_h = max(1, int(op["height"] * scale))
                cursor = x
                fill = BLUE if op["header"] else "white"
                text_fill = "white" if op["header"] else TEXT
                font = ("Arial", max(5, int(round(9 * scale))),
                        "bold" if op["header"] else "normal")
                for width, lines in zip(op["widths"], op["cells"]):
                    cell_w = max(1, int(width * scale))
                    self.canvas.create_rectangle(
                        cursor, y, cursor + cell_w, y + row_h,
                        fill=fill, outline=GRID, width=1
                    )
                    horizontal_pad = max(2, int(round(6 * scale)))
                    vertical_pad = max(2, int(round(6 * scale)))
                    line_step = max(1, int(round(op.get("line_height", 15) * scale)))
                    for line_index, line in enumerate(lines):
                        line_y = y + vertical_pad + (line_index * line_step)
                        self.canvas.create_text(
                            cursor + horizontal_pad, line_y,
                            anchor="nw", text=line, font=font, fill=text_fill,
                            width=max(5, cell_w - (2 * horizontal_pad))
                        )
                    cursor += cell_w
            elif op["kind"] == "image":
                evidence_id = op["evidence_id"]
                record = next((item for item in self.evidence_records
                               if item.get("evidence_id") == evidence_id), None)
                if record and verify_evidence(self.project_id, evidence_id,
                                              client_id=self.client_id):
                    try:
                        image_path = self._evidence_image_path(record)
                        if image_path is None:
                            raise ValueError("Format evidence tidak didukung.")
                        photo = tk.PhotoImage(master=self.root, file=str(image_path))
                        box_w = max(1, int(op["width"] * scale))
                        box_h = max(1, int(op["height"] * scale))
                        subsample, zoom = _fitted_subsample_zoom(
                            photo.width(), photo.height(), box_w, box_h
                        )
                        if subsample > 1:
                            photo = photo.subsample(subsample, subsample)
                        if zoom > 1:
                            photo = photo.zoom(zoom, zoom)
                        self._image_refs.append(photo)
                        self.canvas.create_image(sx(op["x"]), sy(op["y"]),
                                                 anchor="nw", image=photo)
                    except (OSError, ValueError, KeyError, tk.TclError):
                        self.canvas.create_text(
                            sx(op["x"]), sy(op["y"]), anchor="nw",
                            text="[Evidence tidak dapat ditampilkan]",
                            font=("Arial", max(7, int(9 * scale))), fill="#aa0000"
                        )
                else:
                    self.canvas.create_text(
                        sx(op["x"]), sy(op["y"]), anchor="nw",
                        text="[Evidence tidak valid atau tidak ditemukan]",
                        font=("Arial", max(7, int(9 * scale))), fill="#aa0000"
                    )

        footer_y = sy(PAGE_H - 42)
        self.canvas.create_text(
            origin_x + page_w // 2, footer_y, text=str(self.page_index + 1),
            font=("Arial", max(7, int(9 * scale))), fill="#555555"
        )
        self.page_label.configure(text=f"Halaman {self.page_index + 1} dari {len(self.pages)}")
        self.zoom_label.configure(text=f"{self.zoom_percent}%")
        self.canvas.yview_moveto(0)

    def _previous(self):
        if self.page_index > 0:
            self.page_index -= 1
            self._draw_page()

    def _next(self):
        if self.page_index < len(self.pages) - 1:
            self.page_index += 1
            self._draw_page()

    def _set_zoom(self, delta):
        self.zoom_percent = min(150, max(60, self.zoom_percent + delta))
        self._draw_page()

    def show(self):
        self.root.mainloop()


def open_document_viewer(project_id, document_id, client_id=None):
    try:
        DocumentViewer(project_id, document_id, client_id=client_id).show()
    except tk.TclError as exc:
        raise RuntimeError("A4 Print Preview membutuhkan sesi desktop Windows aktif.") from exc
