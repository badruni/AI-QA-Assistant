"""Viewport metadata for screenshot evidence captured from a live browser page.

The document preview decides whether evidence is desktop or mobile from the
recorded viewport first, and only falls back to the PNG dimensions when no
viewport was stored. Capture code therefore records the viewport that the
browser page actually used when the screenshot was taken.

Nothing is invented here: if the browser cannot report its viewport, no
viewport key is written, and a device name is stored only when the caller
knows it from the configuration it used.
"""


def page_viewport(page):
    """Return the live viewport of ``page`` as a new dict, or None.

    The size is read from the browser page object, so it follows the viewport
    the browser context was really created with instead of a hardcoded value.
    """
    try:
        size = page.viewport_size
    except Exception:
        return None
    if not isinstance(size, dict):
        return None
    width, height = size.get("width"), size.get("height")
    for value in (width, height):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            return None
    return {"width": width, "height": height}


def screenshot_metadata(base=None, page=None, device=None):
    """Merge viewport metadata into evidence metadata without overwriting it.

    ``base`` keeps its existing keys (for example ``inspection`` or
    ``page_type``). A stored ``viewport`` is left untouched, and ``device`` is
    written only when a caller genuinely knows the device identity.
    """
    metadata = dict(base) if isinstance(base, dict) else {}
    if page is not None and "viewport" not in metadata:
        viewport = page_viewport(page)
        if viewport is not None:
            metadata["viewport"] = viewport
    if isinstance(device, str) and device.strip() and "device" not in metadata:
        metadata["device"] = device.strip()
    return metadata
