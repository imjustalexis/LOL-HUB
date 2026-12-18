from __future__ import annotations

import html
import multiprocessing
import os
import socket
import sys
import threading
import time
import webbrowser
from typing import Any
from urllib.parse import urlparse

from infra.logger import get_logger

logger = get_logger("popup_browser")

_DEBOUNCE_SECONDS = 1.2
_lock = threading.Lock()
_last_open_ts: float = 0.0
_cached_popup_hwnd: int | None = None
_active_process: multiprocessing.Process | None = None

_SWP_NOSIZE = 0x0001
_SWP_NOMOVE = 0x0002
_SWP_NOZORDER = 0x0004
_SWP_NOACTIVATE = 0x0010
_SWP_ASYNCWINDOWPOS = 0x4000


def _ok(message: str, data: Any = None) -> dict[str, Any]:
    return {"ok": True, "message": message, "data": data}


def _err(message: str, data: Any = None) -> dict[str, Any]:
    return {"ok": False, "message": message, "data": data}


def _validate_http_url(url: str) -> tuple[str | None, str | None]:
    cleaned = str(url or "").strip()
    if not cleaned:
        return None, "URL vazia."
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None, "URL inválida. Use http:// ou https://."
    return cleaned, None


def _check_connectivity(url: str, timeout: float = 2.5) -> bool:
    parsed = urlparse(url)
    host = parsed.hostname
    if not host:
        return False
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class _OfflineApi:
    """Mini interface exposta para a tela sem internet do mini-navegador."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._window: Any = None

    def attach_window(self, window: Any) -> None:
        self._window = window

    def open_external(self) -> None:
        webbrowser.open(self._url)

    def close(self) -> None:
        if self._window is not None:
            self._window.destroy()


def _build_offline_html(url: str) -> str:
    safe_url = html.escape(url, quote=True)
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LoL Hub — Sem conexão</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #06080A;
      color: #E6EDF3;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      display: flex;
      align-items: center;
      justify-content: center;
      min-height: 100vh;
      padding: 24px;
    }}
    .card {{
      max-width: 460px;
      width: 100%;
      background: #0D1117;
      border: 1px solid #1F2937;
      border-radius: 12px;
      padding: 24px;
      text-align: center;
    }}
    h1 {{ font-size: 1.05rem; margin-bottom: 10px; color: #F9FAFB; }}
    p {{ font-size: 0.9rem; color: #9CA3AF; margin-bottom: 14px; line-height: 1.45; }}
    .url {{
      font-family: Consolas, monospace;
      font-size: 0.8rem;
      color: #60A5FA;
      background: #06080A;
      border: 1px solid #1F2937;
      border-radius: 8px;
      padding: 8px 10px;
      word-break: break-all;
      margin-bottom: 18px;
    }}
    .actions {{ display: flex; gap: 10px; justify-content: center; }}
    button {{
      border: 1px solid #30363D;
      background: #161B22;
      color: #E6EDF3;
      padding: 9px 14px;
      border-radius: 8px;
      font-size: 0.85rem;
      cursor: pointer;
    }}
    button.primary {{
      background: #1F6FEB;
      border-color: #1F6FEB;
      color: #FFFFFF;
    }}
    button:hover {{ filter: brightness(1.1); }}
  </style>
</head>
<body>
  <div class="card">
    <h1>Sem conexão com a internet ou página indisponível</h1>
    <p>Não foi possível conectar ao destino no momento.</p>
    <div class="url">{safe_url}</div>
    <div class="actions">
      <button class="primary" onclick="window.pywebview.api.open_external()">Abrir no navegador padrão</button>
      <button onclick="window.pywebview.api.close()">Fechar</button>
    </div>
  </div>
</body>
</html>"""


def _apply_initial_bounds(win: Any, bounds: dict[str, int] | None) -> None:
    """Ajusta posição e tamanho iniciais sem mexer no estilo da janela."""
    if bounds is None or sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        hwnd: int | None = None
        native = getattr(win, "native", None)
        handle = getattr(native, "Handle", None)
        if handle is not None:
            try:
                hwnd = int(handle.ToInt64()) if hasattr(handle, "ToInt64") else int(handle)
            except Exception:
                hwnd = None

        if not hwnd:
            current_pid = os.getpid()
            found: list[int] = []
            enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

            def _cb(candidate: int, _lp: int) -> bool:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(candidate, ctypes.byref(pid))
                if pid.value == current_pid and user32.IsWindowVisible(candidate):
                    found.append(candidate)
                    return False
                return True

            user32.EnumWindows(enum_proc_type(_cb), 0)
            hwnd = found[0] if found else None

        if hwnd:
            user32.SetWindowPos(
                hwnd,
                0,
                int(bounds["x"]),
                int(bounds["y"]),
                int(bounds["width"]),
                int(bounds["height"]),
                _SWP_NOZORDER | _SWP_NOACTIVATE | _SWP_ASYNCWINDOWPOS,
            )
    except Exception:
        pass


def _run_popup_process(
    title: str,
    url: str,
    bounds: dict[str, int] | None = None,
) -> None:
    """Executa a janela do mini-navegador em processo filho isolado."""
    import webview
    from webview.menu import MenuAction

    is_frameless = bounds is not None
    win_width = int(bounds["width"]) if bounds and "width" in bounds else 1040
    win_height = int(bounds["height"]) if bounds and "height" in bounds else 700
    win_x = int(bounds["x"]) if bounds and "x" in bounds else None
    win_y = int(bounds["y"]) if bounds and "y" in bounds else None

    if not _check_connectivity(url):
        offline_api = _OfflineApi(url)
        win = webview.create_window(
            title=f"LoL Hub — {title}",
            html=_build_offline_html(url),
            width=win_width,
            height=win_height,
            x=win_x,
            y=win_y,
            min_size=(380, 380),
            frameless=is_frameless,
            easy_drag=False,
            on_top=False,
            background_color="#06080A",
            js_api=offline_api,
        )
        win.events.shown += lambda *_: _apply_initial_bounds(win, bounds)
        offline_api.attach_window(win)
        webview.start(private_mode=True)
        return

    win = webview.create_window(
        title=f"LoL Hub — {title}",
        url=url,
        width=win_width,
        height=win_height,
        x=win_x,
        y=win_y,
        min_size=(380, 380),
        frameless=is_frameless,
        easy_drag=False,
        on_top=False,
        background_color="#06080A",
    )
    win.events.shown += lambda *_: _apply_initial_bounds(win, bounds)

    if is_frameless:
        webview.start(private_mode=True)
        return

    menu_items = [
        MenuAction("Abrir no navegador padrão", lambda: webbrowser.open(url)),
        MenuAction("Fechar", lambda: win.destroy()),
    ]
    webview.start(menu=menu_items, private_mode=True)


def is_popup_alive() -> bool:
    """Retorna True se houver um processo de mini-navegador ativo."""
    with _lock:
        return _active_process is not None and _active_process.is_alive()


def _find_popup_hwnd() -> int | None:
    """Localiza o identificador da janela do processo do mini-navegador."""
    global _cached_popup_hwnd
    if sys.platform != "win32":
        return None
    with _lock:
        proc = _active_process
    if proc is None or not proc.is_alive() or proc.pid is None:
        _cached_popup_hwnd = None
        return None

    target_pid = proc.pid
    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        if _cached_popup_hwnd and user32.IsWindow(_cached_popup_hwnd):
            return _cached_popup_hwnd
        _cached_popup_hwnd = None

        titled_matches: list[int] = []
        visible_matches: list[int] = []
        enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _callback(hwnd: int, _lparam: int) -> bool:
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value != target_pid:
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if buf.value.startswith("LoL Hub"):
                    titled_matches.append(hwnd)
                    return False
            if user32.IsWindowVisible(hwnd):
                visible_matches.append(hwnd)
            return True

        user32.EnumWindows(enum_proc_type(_callback), 0)
        hwnd = titled_matches[0] if titled_matches else (visible_matches[0] if visible_matches else None)
        if hwnd:
            _cached_popup_hwnd = hwnd
        return hwnd
    except Exception:
        return None


def bring_popup_to_front() -> None:
    """Traz o mini-navegador para cima do LoL Hub de forma assíncrona."""
    if sys.platform != "win32" or not is_popup_alive():
        return
    try:
        import ctypes

        hwnd = _find_popup_hwnd()
        if hwnd:
            user32 = ctypes.windll.user32
            user32.ShowWindowAsync(hwnd, 8)
            user32.SetWindowPos(
                hwnd,
                0,
                0,
                0,
                0,
                0,
                _SWP_NOSIZE | _SWP_NOMOVE | _SWP_NOACTIVATE | _SWP_ASYNCWINDOWPOS,
            )
    except Exception:
        pass


def hide_popup_window() -> None:
    """Oculta o mini-navegador de forma assíncrona (durante o arraste ou minimização)."""
    if sys.platform != "win32" or not is_popup_alive():
        return
    try:
        import ctypes

        hwnd = _find_popup_hwnd()
        if hwnd:
            ctypes.windll.user32.ShowWindowAsync(hwnd, 0)
    except Exception:
        pass


def show_popup_at_bounds(bounds: dict[str, int]) -> None:
    """Reposiciona e reexibe o mini-navegador na frente do LoL Hub após parar de arrastar."""
    if sys.platform != "win32" or not is_popup_alive():
        return
    try:
        import ctypes

        hwnd = _find_popup_hwnd()
        if hwnd:
            user32 = ctypes.windll.user32
            user32.SetWindowPos(
                hwnd,
                0,
                int(bounds["x"]),
                int(bounds["y"]),
                int(bounds["width"]),
                int(bounds["height"]),
                _SWP_NOACTIVATE | _SWP_ASYNCWINDOWPOS,
            )
            user32.ShowWindowAsync(hwnd, 8)
    except Exception:
        pass


def sync_popup_visibility_with_focus(
    main_pid: int,
    main_hwnd: int | None = None,
    force_show: bool = False,
    suppress_until: float = 0.0,
) -> None:
    """Traz o mini-navegador para cima apenas quando solicitado."""
    if force_show and time.monotonic() >= suppress_until:
        bring_popup_to_front()


def sync_popup_bounds(bounds: dict[str, int]) -> None:
    """Sincroniza posição e tamanho do mini-navegador de forma assíncrona."""
    if sys.platform != "win32" or not is_popup_alive():
        return
    try:
        import ctypes

        hwnd = _find_popup_hwnd()
        if hwnd:
            ctypes.windll.user32.SetWindowPos(
                hwnd,
                0,
                int(bounds["x"]),
                int(bounds["y"]),
                int(bounds["width"]),
                int(bounds["height"]),
                _SWP_NOZORDER | _SWP_NOACTIVATE | _SWP_ASYNCWINDOWPOS,
            )
    except Exception:
        pass


def set_popup_visible(visible: bool) -> None:
    """Exibe ou oculta o mini-navegador ao minimizar ou restaurar o programa principal."""
    if sys.platform != "win32" or not is_popup_alive():
        return
    try:
        import ctypes

        hwnd = _find_popup_hwnd()
        if hwnd:
            if visible:
                ctypes.windll.user32.ShowWindowAsync(hwnd, 8)
                bring_popup_to_front()
            else:
                ctypes.windll.user32.ShowWindowAsync(hwnd, 0)
    except Exception:
        pass


def lower_popup_topmost() -> None:
    """Mantido por compatibilidade."""
    return


def close_active_popup() -> None:
    """Encerra qualquer processo popup ativo."""
    global _active_process, _cached_popup_hwnd
    with _lock:
        proc = _active_process
        _active_process = None
        _cached_popup_hwnd = None

    if proc is not None and proc.is_alive():
        try:
            proc.terminate()
            proc.join(timeout=1.5)
            logger.info("Mini-navegador encerrado.")
        except Exception:
            logger.exception("Falha ao encerrar processo popup ativo")


def open_popup(
    title: str,
    url: str,
    bounds: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Abre um link em mini-navegador isolado em processo separado."""
    global _last_open_ts, _cached_popup_hwnd, _active_process

    valid_url, url_error = _validate_http_url(url)
    if url_error or valid_url is None:
        return _err(url_error or "URL inválida.")

    clean_title = str(title or "Mini-Browser").strip() or "Mini-Browser"
    now = time.monotonic()

    with _lock:
        if _active_process is not None and _active_process.is_alive():
            if (now - _last_open_ts) < _DEBOUNCE_SECONDS:
                logger.info("Duplo clique ignorado no mini-navegador.")
                return _ok("Mini-navegador já está abrindo.")

            try:
                _active_process.terminate()
                _active_process.join(timeout=1.5)
            except Exception:
                logger.exception("Erro ao encerrar janela anterior")
            _active_process = None

        ctx = multiprocessing.get_context("spawn")
        proc = ctx.Process(
            target=_run_popup_process,
            args=(clean_title, valid_url, bounds),
            daemon=True,
        )
        proc.start()
        _active_process = proc
        _last_open_ts = now
        _cached_popup_hwnd = None

    logger.info("Mini-navegador aberto: %s (%s)", clean_title, valid_url)
    return _ok(f"Mini-navegador aberto: {clean_title}")