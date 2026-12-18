from __future__ import annotations

import multiprocessing
from pathlib import Path

import webview

from infra.logger import setup_logger
from infra.popup_browser import close_active_popup
from ui.bridge import Bridge


def main() -> None:
    setup_logger()
    bridge = Bridge()
    index_uri = (Path(__file__).resolve().parent / "ui" / "index.html").as_uri()

    window = webview.create_window(
        title="LOL HUB v1.0",
        url=index_uri,
        width=1120,
        height=740,
        min_size=(460, 600),
        maximized=True,
        background_color="#06080A",
        js_api=bridge,
    )
    bridge.attach_window(window)
    window.events.moved += lambda *_: bridge.sync_popup_position()
    window.events.resized += lambda *_: bridge.sync_popup_position()
    window.events.minimized += lambda *_: bridge.set_popup_visibility(False)
    window.events.restored += lambda *_: (bridge.set_popup_visibility(True), bridge.sync_popup_position())
    window.events.maximized += lambda *_: bridge.sync_popup_position()
    window.events.closing += lambda: close_active_popup()

    try:
        webview.start(debug=False)
    finally:
        close_active_popup()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()