from __future__ import annotations

import json
import os
import sys
import threading
import time
import webbrowser
from typing import Any
from urllib.parse import urlparse

from core.config_manager import ConfigManager
from core.links_registry import LinksRegistry
from infra.logger import get_logger
from infra.popup_browser import (
    bring_popup_to_front,
    close_active_popup,
    hide_popup_window,
    is_popup_alive,
    open_popup as launch_popup,
    set_popup_visible,
    show_popup_at_bounds,
)

logger = get_logger("bridge")


class Bridge:
    """Adaptador fino ligando a interface ao núcleo e ao mini-navegador."""

    def __init__(self) -> None:
        self._config = ConfigManager()
        self._links = LinksRegistry()
        self._window: Any = None
        self._cached_main_hwnd: int | None = None
        self._active_popup_title: str = ""
        self._active_popup_url: str = ""
        self._suppress_focus_until: float = 0.0
        self._reposition_lock = threading.Lock()
        self._reposition_timer: threading.Timer | None = None
        self._is_repositioning: bool = False

    def attach_window(self, window: Any) -> None:
        self._window = window
        self._cached_main_hwnd = self._get_main_hwnd()

    def _get_main_hwnd(self) -> int | None:
        if self._window is None or sys.platform != "win32":
            return None
        if self._cached_main_hwnd is not None:
            return self._cached_main_hwnd

        try:
            native = getattr(self._window, "native", None)
            handle = getattr(native, "Handle", None)
            if handle is not None:
                hwnd = int(handle.ToInt64()) if hasattr(handle, "ToInt64") else int(handle)
                self._cached_main_hwnd = hwnd
                return hwnd
        except Exception:
            pass

        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            current_pid = os.getpid()
            found: list[int] = []
            enum_proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

            def _cb(hwnd: int, _lp: int) -> bool:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value != current_pid:
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buf, length + 1)
                    if buf.value.startswith("LoL Hub"):
                        found.append(hwnd)
                        return False
                return True

            user32.EnumWindows(enum_proc_type(_cb), 0)
            if found:
                self._cached_main_hwnd = found[0]
                return found[0]
            return None
        except Exception:
            return None

    def _compute_inset_bounds(self) -> dict[str, int] | None:
        if self._window is None:
            return None

        if sys.platform == "win32":
            hwnd = self._get_main_hwnd()
            if hwnd:
                try:
                    import ctypes
                    from ctypes import wintypes

                    user32 = ctypes.windll.user32
                    rect = wintypes.RECT()
                    pt = wintypes.POINT(0, 0)
                    if user32.GetClientRect(hwnd, ctypes.byref(rect)) and user32.ClientToScreen(hwnd, ctypes.byref(pt)):
                        dpi = 96
                        try:
                            dpi_val = user32.GetDpiForWindow(hwnd)
                            if dpi_val:
                                dpi = int(dpi_val)
                        except Exception:
                            dpi = 96

                        client_w = int(rect.right - rect.left)
                        client_h = int(rect.bottom - rect.top)
                        client_x = int(pt.x)
                        client_y = int(pt.y)
                        scale = dpi / 96.0
                        bar_px = round(54 * scale)
                        margin_x = round(max(10 * scale, client_w * 0.02))
                        margin_bottom = round(max(10 * scale, client_h * 0.02))
                        return {
                            "x": client_x + margin_x,
                            "y": client_y + bar_px,
                            "width": max(380, client_w - margin_x * 2),
                            "height": max(360, client_h - bar_px - margin_bottom),
                        }
                except Exception:
                    pass

        try:
            win_x = self._window.x
            win_y = self._window.y
            win_w = self._window.width
            win_h = self._window.height
            margin_x = 12 if win_w < 600 else 18
            top_offset = 90
            bottom_margin = 16
            return {
                "width": max(380, int(win_w) - margin_x * 2),
                "height": max(380, int(win_h) - top_offset - bottom_margin),
                "x": int(win_x) + margin_x,
                "y": int(win_y) + top_offset,
            }
        except Exception:
            return None

    def _cancel_reposition_timer(self) -> None:
        with self._reposition_lock:
            if self._reposition_timer is not None:
                self._reposition_timer.cancel()
                self._reposition_timer = None
            self._is_repositioning = False

    def _finish_reposition(self) -> None:
        with self._reposition_lock:
            self._reposition_timer = None
            self._is_repositioning = False

        if not is_popup_alive():
            return
        bounds = self._compute_inset_bounds()
        if bounds is not None:
            show_popup_at_bounds(bounds)

    @staticmethod
    def _ok(message: str, data: Any = None) -> dict[str, Any]:
        return {"ok": True, "message": message, "data": data}

    @staticmethod
    def _err(message: str, data: Any = None) -> dict[str, Any]:
        return {"ok": False, "message": message, "data": data}

    # ------------------------------------------------------------------
    # Hub
    # ------------------------------------------------------------------
    def get_hub_data(self) -> dict[str, Any]:
        try:
            res = self._links.get_hub_data()
            if not res.get("ok"):
                return res

            raw = res.get("data") or {}
            leagues = []
            for item in raw.get("leagues", []):
                name = item.get("name") or item.get("id") or ""
                region = item.get("region") or ""
                default_title = f"{name} — {region}" if region else name
                leagues.append(
                    {
                        "id": item.get("id", name),
                        "name": name,
                        "title": item.get("title") or default_title,
                        "subtitle": item.get("subtitle") or "Transmissão oficial",
                        "live": bool(item.get("live", False)),
                        "url": item.get("url", ""),
                    }
                )

            rioters = [
                {
                    "handle": item.get("handle") or item.get("title") or "",
                    "url": item.get("url", ""),
                }
                for item in raw.get("rioters", [])
            ]

            leakers = [
                {
                    "handle": item.get("handle") or item.get("title") or "",
                    "role": item.get("role") or item.get("subtitle") or "",
                    "url": item.get("url", ""),
                }
                for item in raw.get("leakers", [])
            ]

            normalized = {
                "selected_league": raw.get("selected_league", ""),
                "leagues": leagues,
                "pinned_official": raw.get("pinned_official", []),
                "rioters": rioters,
                "leakers": leakers,
                "quick_links": raw.get("quick_links", []),
            }
            return self._ok(res.get("message", "Dados do Hub carregados."), normalized)
        except Exception as exc:
            logger.exception("Erro em Bridge.get_hub_data")
            return self._err(f"Erro ao carregar dados do Hub: {exc}")

    def select_league(self, league_id: str) -> dict[str, Any]:
        try:
            res = self._links.set_selected_league(league_id)
            if not res.get("ok"):
                return res
            return self._ok(res.get("message", "Liga selecionada."), {"selected_league": league_id})
        except Exception as exc:
            logger.exception("Erro em Bridge.select_league")
            return self._err(f"Erro ao selecionar liga: {exc}")

    def add_quick_link(self, name: str, url: str) -> dict[str, Any]:
        try:
            res = self._links.add_quick_link(name, url)
            if not res.get("ok"):
                return res
            hub_res = self._links.get_hub_data()
            quick_links = (hub_res.get("data") or {}).get("quick_links", []) if hub_res.get("ok") else []
            return self._ok(res.get("message", "Atalho adicionado."), {"quick_links": quick_links})
        except Exception as exc:
            logger.exception("Erro em Bridge.add_quick_link")
            return self._err(f"Erro ao adicionar atalho: {exc}")

    def remove_quick_link(self, name: str) -> dict[str, Any]:
        try:
            hub_res = self._links.get_hub_data()
            quick_links = (hub_res.get("data") or {}).get("quick_links", []) if hub_res.get("ok") else []
            key = str(name or "").strip().lower()
            target_id = next(
                (
                    item.get("id")
                    for item in quick_links
                    if str(item.get("id", "")).lower() == key
                    or str(item.get("name", "")).lower() == key
                ),
                name,
            )
            res = self._links.remove_quick_link(str(target_id))
            if not res.get("ok"):
                return res
            updated_hub = self._links.get_hub_data()
            updated_links = (updated_hub.get("data") or {}).get("quick_links", []) if updated_hub.get("ok") else []
            return self._ok(res.get("message", "Atalho removido."), {"quick_links": updated_links})
        except Exception as exc:
            logger.exception("Erro em Bridge.remove_quick_link")
            return self._err(f"Erro ao remover atalho: {exc}")

    def open_popup(self, title: str, url: str) -> dict[str, Any]:
        try:
            self._cancel_reposition_timer()
            self._active_popup_title = str(title or "").strip()
            self._active_popup_url = str(url or "").strip()
            return launch_popup(title, url, bounds=self._compute_inset_bounds())
        except Exception as exc:
            logger.exception("Erro em Bridge.open_popup")
            return self._err(f"Erro ao abrir mini-navegador: {exc}")

    def open_active_popup_external(self) -> dict[str, Any]:
        try:
            if not self._active_popup_url:
                return self._err("Nenhum link ativo no mini-navegador.")
            url = self._active_popup_url
            self._suppress_focus_until = time.monotonic() + 1.2
            self._cancel_reposition_timer()
            close_active_popup()
            webbrowser.open(url)
            return self._ok("Aberto no navegador padrão.")
        except Exception as exc:
            logger.exception("Erro em Bridge.open_active_popup_external")
            return self._err(f"Erro ao abrir navegador padrão: {exc}")

    def sync_popup_position(self) -> None:
        """Esconde o popup durante o arraste/redimensionamento e reexibe 0,25s após parar."""
        if not is_popup_alive():
            return

        with self._reposition_lock:
            first_move = not self._is_repositioning
            self._is_repositioning = True
            if self._reposition_timer is not None:
                self._reposition_timer.cancel()
            timer = threading.Timer(0.12, self._finish_reposition)
            timer.daemon = True
            self._reposition_timer = timer
            timer.start()

        if first_move:
            hide_popup_window()

    def set_popup_visibility(self, visible: bool) -> None:
        if not visible:
            self._cancel_reposition_timer()
        set_popup_visible(visible)

    def sync_popup_focus(self, force_show: bool = False) -> dict[str, Any]:
        if force_show and time.monotonic() >= self._suppress_focus_until and not self._is_repositioning:
            bring_popup_to_front()
        return {"ok": True}

    def focus_popup(self) -> dict[str, Any]:
        return self.sync_popup_focus(force_show=True)

    def is_popup_open(self) -> dict[str, Any]:
        return self._ok("Status do mini-navegador.", {"open": is_popup_alive()})

    def close_popup(self) -> dict[str, Any]:
        self._cancel_reposition_timer()
        close_active_popup()
        return {"ok": True, "message": "Mini-navegador fechado."}

    def open_external(self, url: str) -> dict[str, Any]:
        try:
            cleaned = str(url or "").strip()
            parsed = urlparse(cleaned)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                return self._err("URL inválida. Use http:// ou https://.")
            webbrowser.open(cleaned)
            return self._ok("Aberto no navegador padrão.")
        except Exception as exc:
            logger.exception("Erro em Bridge.open_external")
            return self._err(f"Erro ao abrir navegador padrão: {exc}")

    # ------------------------------------------------------------------
    # Configs
    # ------------------------------------------------------------------
    def _read_active_profile(self) -> str:
        settings = self._config._load_settings()
        return str(settings.get("active_profile") or "nenhum")

    def _save_active_profile(self, name: str) -> None:
        settings = self._config._load_settings()
        settings["active_profile"] = name
        tmp_path = self._config.settings_path.with_suffix(".tmp")
        self._config.settings_path.parent.mkdir(parents=True, exist_ok=True)
        with tmp_path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(settings, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp_path, self._config.settings_path)

    def get_config_state(self) -> dict[str, Any]:
        try:
            lol_path = str(self._config.get_lol_config_path())
            active_profile = self._read_active_profile()

            profiles_res = self._config.list_profiles()
            profiles = profiles_res.get("data", []) if profiles_res.get("ok") else []

            ro_res = self._config.get_readonly_status()
            ro_data = ro_res.get("data") or {}
            read_only = bool(ro_data.get("all_readonly", ro_data.get("read_only", False))) if ro_res.get("ok") else False

            preview_res = self._config.get_preview()
            if preview_res.get("ok"):
                preview = preview_res.get("data") or {}
            else:
                preview = {
                    "video": {},
                    "gameplay": {},
                    "privacy": {},
                    "warnings": [preview_res.get("message", "Pasta Config do LoL inválida.")],
                }

            return self._ok(
                "Estado de configurações carregado.",
                {
                    "lol_path": lol_path,
                    "active_profile": active_profile,
                    "read_only": read_only,
                    "profiles": profiles,
                    "preview": preview,
                },
            )
        except Exception as exc:
            logger.exception("Erro em Bridge.get_config_state")
            return self._err(f"Erro ao carregar configurações: {exc}")

    def set_lol_path(self, path: str) -> dict[str, Any]:
        try:
            res = self._config.set_lol_config_path(path)
            if not res.get("ok"):
                return res
            return self._ok(res.get("message", "Caminho atualizado."), {"lol_path": path})
        except Exception as exc:
            logger.exception("Erro em Bridge.set_lol_path")
            return self._err(f"Erro ao salvar caminho do LoL: {exc}")

    def toggle_read_only(self) -> dict[str, Any]:
        try:
            res = self._config.toggle_readonly()
            if not res.get("ok"):
                return res
            ro_data = res.get("data") or {}
            ro_state = bool(ro_data.get("all_readonly", ro_data.get("read_only", False)))
            return self._ok(res.get("message", "Read-Only atualizado."), {"read_only": ro_state})
        except Exception as exc:
            logger.exception("Erro em Bridge.toggle_read_only")
            return self._err(f"Erro ao alternar Read-Only: {exc}")

    def save_profile(self, name: str) -> dict[str, Any]:
        try:
            res = self._config.save_profile(name)
            if not res.get("ok"):
                return res
            profiles_res = self._config.list_profiles()
            profiles = profiles_res.get("data", []) if profiles_res.get("ok") else []
            return self._ok(res.get("message", "Perfil salvo."), {"profiles": profiles})
        except Exception as exc:
            logger.exception("Erro em Bridge.save_profile")
            return self._err(f"Erro ao salvar perfil: {exc}")

    def apply_profile(self, name: str) -> dict[str, Any]:
        try:
            res = self._config.apply_profile(name)
            if not res.get("ok"):
                return res
            self._save_active_profile(name)
            return self._ok(res.get("message", "Perfil aplicado."), {"active_profile": name})
        except Exception as exc:
            logger.exception("Erro em Bridge.apply_profile")
            return self._err(f"Erro ao aplicar perfil: {exc}")

    def delete_profile(self, name: str) -> dict[str, Any]:
        try:
            res = self._config.delete_profile(name)
            if not res.get("ok"):
                return res
            profiles_res = self._config.list_profiles()
            profiles = profiles_res.get("data", []) if profiles_res.get("ok") else []
            return self._ok(res.get("message", "Perfil excluído."), {"profiles": profiles})
        except Exception as exc:
            logger.exception("Erro em Bridge.delete_profile")
            return self._err(f"Erro ao excluir perfil: {exc}")