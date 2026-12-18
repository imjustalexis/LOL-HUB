from __future__ import annotations

import configparser
import json
from pathlib import Path
from typing import Any

from infra.logger import get_logger

logger = get_logger("config_parser")

GAME_CFG_NAME = "game.cfg"
PERSISTED_JSON_NAME = "PersistedSettings.json"
INPUT_INI_NAME = "input.ini"

WINDOW_MODE_MAP = {
    "0": "Tela Cheia",
    "1": "Janela",
    "2": "Sem Bordas",
}

FRAME_CAP_MAP = {
    "0": "Padrão",
    "1": "Alto",
    "2": "Ilimitado",
    "3": "25 FPS",
    "4": "30 FPS",
    "5": "60 FPS",
    "6": "80/100 FPS",
    "7": "120 FPS",
    "8": "144+ FPS",
    "9": "240 FPS",
}

CHAT_VISIBILITY_MAP = {
    "0": "Somente Grupo",
    "1": "Time Aliado",
    "2": "Todos (All + Aliado)",
}


def find_config_file(config_dir: Path, expected_name: str) -> Path | None:
    """Localiza um arquivo na pasta Config ignorando diferenças de maiúsculas/minúsculas."""
    if not config_dir.exists() or not config_dir.is_dir():
        return None

    direct = config_dir / expected_name
    if direct.is_file():
        return direct

    expected_lower = expected_name.lower()
    for entry in config_dir.iterdir():
        if entry.is_file() and entry.name.lower() == expected_lower:
            return entry
    return None


def parse_game_cfg(path: Path) -> configparser.ConfigParser:
    """Lê o game.cfg preservando o case original das chaves."""
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    with path.open("r", encoding="utf-8-sig", errors="replace") as handle:
        parser.read_file(handle)
    return parser


def write_game_cfg(path: Path, parser: configparser.ConfigParser) -> None:
    """Grava o game.cfg no padrão Key=Value usado pelo LoL."""
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        parser.write(handle, space_around_delimiters=False)


def parse_persisted_settings(path: Path) -> dict[str, Any]:
    """Lê e valida a estrutura básica do PersistedSettings.json."""
    with path.open("r", encoding="utf-8-sig") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        raise ValueError("Estrutura inválida em PersistedSettings.json (esperado campo 'files').")
    return data


def write_persisted_settings(path: Path, data: dict[str, Any]) -> None:
    """Grava o PersistedSettings.json formatado."""
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=4, ensure_ascii=False)
        handle.write("\n")


def get_persisted_setting(
    data: dict[str, Any],
    file_name: str,
    section_name: str,
    setting_name: str,
) -> str | None:
    """Busca o valor de uma configuração específica dentro de PersistedSettings.json."""
    file_target = file_name.lower()
    section_target = section_name.lower()
    setting_target = setting_name.lower()

    for file_entry in data.get("files", []):
        if str(file_entry.get("name", "")).lower() != file_target:
            continue
        for section in file_entry.get("sections", []):
            if str(section.get("name", "")).lower() != section_target:
                continue
            for item in section.get("settings", []):
                if str(item.get("name", "")).lower() == setting_target:
                    value = item.get("value")
                    return None if value is None else str(value)
    return None


def set_persisted_setting(
    data: dict[str, Any],
    file_name: str,
    section_name: str,
    setting_name: str,
    value: str,
) -> None:
    """Atualiza ou cria uma configuração dentro de PersistedSettings.json."""
    files_list = data.setdefault("files", [])
    file_entry = next(
        (f for f in files_list if str(f.get("name", "")).lower() == file_name.lower()),
        None,
    )
    if file_entry is None:
        file_entry = {"name": file_name, "sections": []}
        files_list.append(file_entry)

    sections = file_entry.setdefault("sections", [])
    section_entry = next(
        (s for s in sections if str(s.get("name", "")).lower() == section_name.lower()),
        None,
    )
    if section_entry is None:
        section_entry = {"name": section_name, "settings": []}
        sections.append(section_entry)

    settings = section_entry.setdefault("settings", [])
    setting_entry = next(
        (item for item in settings if str(item.get("name", "")).lower() == setting_name.lower()),
        None,
    )
    if setting_entry is None:
        settings.append({"name": setting_name, "value": str(value)})
    else:
        setting_entry["value"] = str(value)


def _format_bool_flag(raw: str | None, true_label: str = "Ativado", false_label: str = "Desativado") -> str:
    if raw is None:
        return "Não definido"
    return true_label if str(raw).strip() == "1" else false_label


def _format_scale(raw: str | None) -> str:
    if raw is None:
        return "Não definido"
    try:
        return f"{float(raw):.2f}"
    except ValueError:
        return str(raw)


def _read_setting(
    persisted_data: dict[str, Any] | None,
    game_cfg: configparser.ConfigParser | None,
    section: str,
    key: str,
) -> str | None:
    """Prioriza PersistedSettings.json (fonte persistente do cliente) com fallback para game.cfg."""
    if persisted_data is not None:
        value = get_persisted_setting(persisted_data, "Game.cfg", section, key)
        if value is not None:
            return value
    if game_cfg is not None and game_cfg.has_option(section, key):
        return game_cfg.get(section, key)
    return None


def build_config_preview(config_dir: Path) -> dict[str, Any]:
    """Gera um preview interpretado e legível de game.cfg e PersistedSettings.json."""
    game_cfg_path = find_config_file(config_dir, GAME_CFG_NAME)
    persisted_path = find_config_file(config_dir, PERSISTED_JSON_NAME)

    if game_cfg_path is None and persisted_path is None:
        return {
            "ok": False,
            "message": f"Nenhum arquivo de configuração encontrado em: {config_dir}",
            "data": None,
        }

    game_cfg: configparser.ConfigParser | None = None
    persisted_data: dict[str, Any] | None = None
    warnings: list[str] = []

    if game_cfg_path is not None:
        try:
            game_cfg = parse_game_cfg(game_cfg_path)
        except Exception as exc:
            logger.exception("Falha ao ler %s", game_cfg_path)
            warnings.append(f"Não foi possível interpretar {game_cfg_path.name}: {exc}")
    else:
        warnings.append("Arquivo game.cfg não encontrado.")

    if persisted_path is not None:
        try:
            persisted_data = parse_persisted_settings(persisted_path)
        except Exception as exc:
            logger.exception("Falha ao ler %s", persisted_path)
            warnings.append(f"Não foi possível interpretar {persisted_path.name}: {exc}")
    else:
        warnings.append("Arquivo PersistedSettings.json não encontrado.")

    width = _read_setting(persisted_data, game_cfg, "General", "Width")
    height = _read_setting(persisted_data, game_cfg, "General", "Height")
    resolution = f"{width}x{height}" if width and height else "Não definida"

    window_raw = _read_setting(persisted_data, game_cfg, "General", "WindowMode")
    window_mode = WINDOW_MODE_MAP.get(window_raw or "", f"Desconhecido ({window_raw})" if window_raw else "Não definido")

    fps_raw = _read_setting(persisted_data, game_cfg, "Performance", "FrameCapType")
    fps_cap = FRAME_CAP_MAP.get(fps_raw or "", f"Tipo {fps_raw}" if fps_raw else "Não definido")

    vsync = _format_bool_flag(_read_setting(persisted_data, game_cfg, "General", "WaitForVerticalSync"))
    mouse_speed = _read_setting(persisted_data, game_cfg, "General", "GameMouseSpeed") or "Não definido"
    relative_colors = _format_bool_flag(_read_setting(persisted_data, game_cfg, "General", "RelativeTeamColors"))

    hud_scale = _format_scale(_read_setting(persisted_data, game_cfg, "HUD", "GlobalScale"))
    minimap_scale = _format_scale(_read_setting(persisted_data, game_cfg, "HUD", "MinimapScale"))
    chat_scale = _read_setting(persisted_data, game_cfg, "HUD", "ChatScale") or "Não definido"

    summoner_names = _format_bool_flag(
        _read_setting(persisted_data, game_cfg, "HUD", "ShowSummonerNames"),
        true_label="Visíveis",
        false_label="Ocultos",
    )
    scoreboard_names = _format_bool_flag(
        _read_setting(persisted_data, game_cfg, "HUD", "ShowSummonerNamesInScoreboard"),
        true_label="Visíveis",
        false_label="Ocultos",
    )
    allied_chat = _format_bool_flag(_read_setting(persisted_data, game_cfg, "HUD", "ShowAlliedChat"))
    all_chat = _format_bool_flag(_read_setting(persisted_data, game_cfg, "HUD", "ShowAllChannelChat"))

    chat_vis_raw = _read_setting(persisted_data, game_cfg, "HUD", "ChatChannelVisibility")
    chat_visibility = CHAT_VISIBILITY_MAP.get(
        chat_vis_raw or "",
        f"Modo {chat_vis_raw}" if chat_vis_raw else "Não definido",
    )

    preview = {
        "files_found": {
            "game_cfg": game_cfg_path.name if game_cfg_path else None,
            "persisted_settings": persisted_path.name if persisted_path else None,
        },
        "video": {
            "Resolução": resolution,
            "Modo de Tela": window_mode,
            "Limite de FPS": fps_cap,
            "V-Sync": vsync,
        },
        "gameplay": {
            "Velocidade do Mouse": mouse_speed,
            "Cores Relativas": relative_colors,
            "Escala do HUD": hud_scale,
            "Escala do Minimapa": minimap_scale,
            "Escala do Chat": chat_scale,
        },
        "privacy": {
            "Nomes em Jogo": summoner_names,
            "Nomes no Placar": scoreboard_names,
            "Chat Aliado": allied_chat,
            "Chat Todos (All)": all_chat,
            "Visibilidade Padrão do Chat": chat_visibility,
        },
        "warnings": warnings,
    }

    return {"ok": True, "message": "Preview carregado com sucesso.", "data": preview}