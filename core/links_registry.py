from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from infra.logger import get_logger

logger = get_logger("links_registry")

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS_PATH = BASE_DIR / "config" / "settings.json"


class LinksRegistry:
    """Gerencia ligas, links oficiais fixados, rioters, leakers e atalhos no settings.json."""

    def __init__(self, settings_path: Path | None = None) -> None:
        self.settings_path = settings_path or DEFAULT_SETTINGS_PATH

    @staticmethod
    def _ok(message: str, data: Any = None) -> dict[str, Any]:
        return {"ok": True, "message": message, "data": data}

    @staticmethod
    def _err(message: str, data: Any = None) -> dict[str, Any]:
        return {"ok": False, "message": message, "data": data}

    def _load_settings(self) -> dict[str, Any]:
        if not self.settings_path.is_file():
            return {}
        try:
            with self.settings_path.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
                return data if isinstance(data, dict) else {}
        except Exception:
            logger.exception("Erro ao carregar settings.json em LinksRegistry")
            return {}

    def _save_settings(self, settings: dict[str, Any]) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.settings_path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(settings, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp_path, self.settings_path)

    @staticmethod
    def _validate_url(raw_url: str) -> tuple[str | None, str | None]:
        cleaned = str(raw_url or "").strip()
        if not cleaned:
            return None, "Informe uma URL válida."

        if "://" not in cleaned:
            cleaned = f"https://{cleaned}"

        parsed = urlparse(cleaned)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or "." not in parsed.netloc:
            return None, "URL inválida. Use um endereço web completo (ex: https://op.gg)."

        return cleaned, None

    @staticmethod
    def _slugify(value: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
        return slug or "link"

    def get_hub_data(self) -> dict[str, Any]:
        settings = self._load_settings()
        hub = settings.get("hub", {})
        if not isinstance(hub, dict):
            return self._err("Seção 'hub' inválida em settings.json.")

        data = {
            "selected_league": hub.get("selected_league", "cblol"),
            "leagues": hub.get("leagues", []),
            "pinned_official": hub.get("pinned_official", []),
            "rioters": hub.get("rioters", []),
            "leakers": hub.get("leakers", []),
            "quick_links": hub.get("quick_links", []),
        }
        return self._ok("Dados do Hub carregados.", data)

    def set_selected_league(self, league_id: str) -> dict[str, Any]:
        cleaned = str(league_id or "").strip()
        if not cleaned:
            return self._err("Selecione uma liga válida.")

        settings = self._load_settings()
        hub = settings.setdefault("hub", {})
        leagues = hub.get("leagues", [])
        match = next((item for item in leagues if item.get("id") == cleaned), None)
        if match is None:
            return self._err(f"Liga '{cleaned}' não encontrada.")

        hub["selected_league"] = cleaned
        try:
            self._save_settings(settings)
        except OSError as exc:
            logger.exception("Erro ao salvar liga selecionada")
            return self._err(f"Erro ao salvar liga selecionada: {exc}")

        logger.info("Liga selecionada atualizada para: %s", cleaned)
        return self._ok(f"Liga ativa: {match.get('name')}.", match)

    def add_quick_link(self, name: str, url: str) -> dict[str, Any]:
        cleaned_name = str(name or "").strip()
        if not cleaned_name:
            return self._err("O nome do atalho não pode ficar em branco.")

        normalized_url, url_error = self._validate_url(url)
        if url_error or normalized_url is None:
            return self._err(url_error or "URL inválida.")

        settings = self._load_settings()
        hub = settings.setdefault("hub", {})
        quick_links: list[dict[str, Any]] = hub.setdefault("quick_links", [])

        base_id = self._slugify(cleaned_name)
        existing_ids = {item.get("id") for item in quick_links}
        new_id = base_id
        counter = 2
        while new_id in existing_ids:
            new_id = f"{base_id}_{counter}"
            counter += 1

        new_item = {"id": new_id, "name": cleaned_name, "url": normalized_url}
        quick_links.append(new_item)

        try:
            self._save_settings(settings)
        except OSError as exc:
            logger.exception("Erro ao adicionar atalho rápido")
            return self._err(f"Erro ao salvar atalho: {exc}")

        logger.info("Atalho rápido adicionado: %s -> %s", cleaned_name, normalized_url)
        return self._ok(f"Atalho '{cleaned_name}' adicionado.", new_item)

    def remove_quick_link(self, link_id: str) -> dict[str, Any]:
        cleaned_id = str(link_id or "").strip()
        if not cleaned_id:
            return self._err("ID do atalho inválido.")

        settings = self._load_settings()
        hub = settings.setdefault("hub", {})
        quick_links: list[dict[str, Any]] = hub.get("quick_links", [])

        updated = [item for item in quick_links if item.get("id") != cleaned_id]
        if len(updated) == len(quick_links):
            return self._err("Atalho não encontrado.")

        hub["quick_links"] = updated
        try:
            self._save_settings(settings)
        except OSError as exc:
            logger.exception("Erro ao remover atalho rápido")
            return self._err(f"Erro ao remover atalho: {exc}")

        logger.info("Atalho rápido removido: %s", cleaned_id)
        return self._ok("Atalho removido com sucesso.")