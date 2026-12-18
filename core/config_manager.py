from __future__ import annotations

import json
import os
import re
import shutil
import stat
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from core.config_parser import (
    GAME_CFG_NAME,
    INPUT_INI_NAME,
    PERSISTED_JSON_NAME,
    build_config_preview,
    find_config_file,
    get_persisted_setting,
    parse_game_cfg,
    parse_persisted_settings,
    set_persisted_setting,
    write_game_cfg,
    write_persisted_settings,
)
from infra.logger import get_logger

logger = get_logger("config_manager")

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS_PATH = BASE_DIR / "config" / "settings.json"
DEFAULT_PROFILES_DIR = BASE_DIR / "config" / "profiles"

AUTO_BACKUP_PROFILE = "_auto_backup"
INVALID_PROFILE_CHARS = re.compile(r'[<>:"/\\|?*]')


class ConfigManager:
    """Gerencia perfis locais, Read-Only e preview do LoL."""

    def __init__(
        self,
        settings_path: Path | None = None,
        profiles_dir: Path | None = None,
    ) -> None:
        self.settings_path = settings_path or DEFAULT_SETTINGS_PATH
        self.profiles_dir = profiles_dir or DEFAULT_PROFILES_DIR
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Helpers internos de settings e resposta
    # ------------------------------------------------------------------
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
            logger.exception("Falha ao ler settings.json em %s", self.settings_path)
            return {}

    def _save_settings(self, settings: dict[str, Any]) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.settings_path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8", newline="\n") as handle:
            json.dump(settings, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp_path, self.settings_path)

    def get_lol_config_path(self) -> Path:
        settings = self._load_settings()
        raw_path = str(settings.get("lol_config_path", "")).strip()
        return Path(raw_path) if raw_path else Path()

    def set_lol_config_path(self, new_path: str) -> dict[str, Any]:
        cleaned = str(new_path or "").strip()
        if not cleaned:
            return self._err("Informe um caminho válido para a pasta Config do League of Legends.")

        target = Path(cleaned)
        validation = self.validate_config_dir(target)
        if not validation["ok"]:
            return validation

        settings = self._load_settings()
        settings["lol_config_path"] = str(target)
        try:
            self._save_settings(settings)
        except Exception as exc:
            logger.exception("Erro ao salvar caminho do LoL em settings.json")
            return self._err(f"Não foi possível salvar o caminho: {exc}")

        logger.info("Caminho da pasta Config atualizado para: %s", target)
        return self._ok("Caminho da pasta Config salvo com sucesso.", validation["data"])

    def validate_config_dir(self, config_dir: Path | None = None) -> dict[str, Any]:
        target = config_dir or self.get_lol_config_path()
        if not str(target) or not target.exists() or not target.is_dir():
            return self._err(
                f"Pasta Config do LoL não encontrada: '{target}'. Redefina o caminho nas configurações."
            )

        game_cfg = find_config_file(target, GAME_CFG_NAME)
        persisted = find_config_file(target, PERSISTED_JSON_NAME)

        if game_cfg is None and persisted is None:
            return self._err(
                f"A pasta '{target}' não contém game.cfg nem PersistedSettings.json."
            )

        return self._ok(
            "Pasta Config válida.",
            {
                "path": str(target),
                "has_game_cfg": game_cfg is not None,
                "has_persisted_settings": persisted is not None,
            },
        )

    def _resolve_target_files(self) -> tuple[Path | None, list[Path], str | None]:
        config_dir = self.get_lol_config_path()
        validation = self.validate_config_dir(config_dir)
        if not validation["ok"]:
            return None, [], validation["message"]

        files: list[Path] = []
        for expected in (GAME_CFG_NAME, PERSISTED_JSON_NAME, INPUT_INI_NAME):
            found = find_config_file(config_dir, expected)
            if found is not None:
                files.append(found)
        return config_dir, files, None

    # ------------------------------------------------------------------
    # Read-Only
    # ------------------------------------------------------------------
    @staticmethod
    def _is_file_readonly(path: Path) -> bool:
        mode = path.stat().st_mode
        return not bool(mode & stat.S_IWRITE)

    @staticmethod
    def _set_file_readonly(path: Path, readonly: bool) -> None:
        current_mode = path.stat().st_mode
        if readonly:
            os.chmod(path, current_mode & ~stat.S_IWRITE)
        else:
            os.chmod(path, current_mode | stat.S_IWRITE)

    @contextmanager
    def _temporary_writable(self, files: list[Path]) -> Iterator[dict[Path, bool]]:
        """Remove temporariamente Read-Only para escrita e restaura o estado ao final."""
        previous_states: dict[Path, bool] = {}
        try:
            for file_path in files:
                if file_path.exists():
                    was_ro = self._is_file_readonly(file_path)
                    previous_states[file_path] = was_ro
                    if was_ro:
                        self._set_file_readonly(file_path, False)
            yield previous_states
        finally:
            for file_path, was_ro in previous_states.items():
                if file_path.exists() and was_ro:
                    try:
                        self._set_file_readonly(file_path, True)
                    except OSError:
                        logger.exception("Falha ao restaurar Read-Only em %s", file_path)

    def get_readonly_status(self) -> dict[str, Any]:
        config_dir, files, error = self._resolve_target_files()
        if error:
            return self._err(error)

        details = {f.name: self._is_file_readonly(f) for f in files}
        all_readonly = bool(details) and all(details.values())
        any_readonly = any(details.values())

        return self._ok(
            "Status Read-Only obtido.",
            {
                "config_dir": str(config_dir),
                "all_readonly": all_readonly,
                "any_readonly": any_readonly,
                "files": details,
            },
        )

    def set_readonly(self, enabled: bool) -> dict[str, Any]:
        _, files, error = self._resolve_target_files()
        if error:
            return self._err(error)

        try:
            for file_path in files:
                self._set_file_readonly(file_path, enabled)
        except PermissionError as exc:
            logger.exception("Sem permissão para alterar Read-Only")
            return self._err(f"Permissão negada ao alterar Somente Leitura (feche o jogo se estiver aberto): {exc}")
        except OSError as exc:
            logger.exception("Erro de sistema ao alterar Read-Only")
            return self._err(f"Erro ao alterar Somente Leitura: {exc}")

        state_label = "ativado" if enabled else "desativado"
        logger.info("Atributo Read-Only %s para: %s", state_label, [f.name for f in files])
        status = self.get_readonly_status()
        return self._ok(f"Somente Leitura {state_label}.", status.get("data"))

    def toggle_readonly(self) -> dict[str, Any]:
        current = self.get_readonly_status()
        if not current["ok"]:
            return current
        target_state = not current["data"]["all_readonly"]
        return self.set_readonly(target_state)

    # ------------------------------------------------------------------
    # Preview
    # ------------------------------------------------------------------
    def get_preview(self) -> dict[str, Any]:
        config_dir = self.get_lol_config_path()
        validation = self.validate_config_dir(config_dir)
        if not validation["ok"]:
            return validation
        return build_config_preview(config_dir)

    # ------------------------------------------------------------------
    # Perfis / Backups
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_profile_name(name: str, allow_internal: bool = False) -> tuple[str | None, str | None]:
        cleaned = str(name or "").strip()
        if not cleaned:
            return None, "O nome do perfil não pode ficar em branco."
        if cleaned in {".", ".."} or ".." in cleaned:
            return None, "Nome de perfil inválido."
        if not allow_internal and cleaned.startswith("_"):
            return None, "Nomes começando com '_' são reservados para backups internos."
        if INVALID_PROFILE_CHARS.search(cleaned):
            return None, 'O nome do perfil não pode conter caracteres especiais (\\ / : * ? " < > |).'
        if len(cleaned) > 50:
            return None, "O nome do perfil deve ter no máximo 50 caracteres."
        return cleaned, None

    def _ensure_safety_backup(self, files: list[Path]) -> None:
        """Cria um backup automático antes da primeira alteração destrutiva nos arquivos reais."""
        backup_dir = self.profiles_dir / AUTO_BACKUP_PROFILE
        if backup_dir.exists() and any(backup_dir.iterdir()):
            return
        backup_dir.mkdir(parents=True, exist_ok=True)
        for src in files:
            shutil.copyfile(src, backup_dir / src.name)
        meta = {"created_at": datetime.now().isoformat(timespec="seconds"), "auto": True}
        with (backup_dir / "meta.json").open("w", encoding="utf-8") as handle:
            json.dump(meta, handle, indent=2)
        logger.info("Backup automático de segurança criado em %s", backup_dir)

    def list_profiles(self) -> dict[str, Any]:
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        profiles: list[dict[str, Any]] = []

        for entry in sorted(self.profiles_dir.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_dir():
                continue
            has_game_cfg = find_config_file(entry, GAME_CFG_NAME) is not None
            has_persisted = find_config_file(entry, PERSISTED_JSON_NAME) is not None
            has_input_ini = find_config_file(entry, INPUT_INI_NAME) is not None
            if not (has_game_cfg or has_persisted or has_input_ini):
                continue

            meta_path = entry / "meta.json"
            created_at = None
            if meta_path.is_file():
                try:
                    created_at = json.loads(meta_path.read_text(encoding="utf-8")).get("created_at")
                except Exception:
                    created_at = None

            profiles.append(
                {
                    "name": entry.name,
                    "is_auto_backup": entry.name == AUTO_BACKUP_PROFILE,
                    "has_game_cfg": has_game_cfg,
                    "has_persisted_settings": has_persisted,
                    "has_input_ini": has_input_ini,
                    "created_at": created_at,
                }
            )

        return self._ok("Perfis listados.", profiles)

    def save_profile(self, name: str, overwrite: bool = True) -> dict[str, Any]:
        cleaned, name_error = self._validate_profile_name(name)
        if name_error or cleaned is None:
            return self._err(name_error or "Nome de perfil inválido.")

        _, files, path_error = self._resolve_target_files()
        if path_error:
            return self._err(path_error)

        profile_dir = self.profiles_dir / cleaned
        if profile_dir.exists() and not overwrite:
            return self._err(f"Já existe um perfil chamado '{cleaned}'.")

        try:
            profile_dir.mkdir(parents=True, exist_ok=True)
            copied: list[str] = []
            for src in files:
                dest = profile_dir / src.name
                shutil.copyfile(src, dest)
                copied.append(src.name)

            meta = {
                "name": cleaned,
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "files": copied,
            }
            (profile_dir / "meta.json").write_text(
                json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            logger.exception("Erro ao salvar perfil '%s'", cleaned)
            return self._err(f"Erro ao salvar perfil '{cleaned}': {exc}")

        logger.info("Perfil '%s' salvo com arquivos: %s", cleaned, copied)
        return self._ok(f"Perfil '{cleaned}' salvo com sucesso.", meta)

    def apply_profile(self, name: str) -> dict[str, Any]:
        cleaned, name_error = self._validate_profile_name(name, allow_internal=True)
        if name_error or cleaned is None:
            return self._err(name_error or "Nome de perfil inválido.")

        profile_dir = self.profiles_dir / cleaned
        if not profile_dir.is_dir():
            return self._err(f"Perfil '{cleaned}' não encontrado.")

        config_dir, current_files, path_error = self._resolve_target_files()
        if path_error or config_dir is None:
            return self._err(path_error or "Pasta Config inválida.")

        profile_files: list[Path] = []
        for expected in (GAME_CFG_NAME, PERSISTED_JSON_NAME, INPUT_INI_NAME):
            found = find_config_file(profile_dir, expected)
            if found is not None:
                profile_files.append(found)

        if not profile_files:
            return self._err(f"O perfil '{cleaned}' não possui arquivos de configuração válidos.")

        try:
            self._ensure_safety_backup(current_files)

            targets_to_unlock: list[Path] = []
            copy_pairs: list[tuple[Path, Path]] = []
            for src in profile_files:
                existing = find_config_file(config_dir, src.name)
                dest = existing if existing is not None else (config_dir / src.name)
                targets_to_unlock.append(dest)
                copy_pairs.append((src, dest))

            with self._temporary_writable(targets_to_unlock) as prev_ro:
                for src, dest in copy_pairs:
                    shutil.copyfile(src, dest)

            applied_names = [dest.name for _, dest in copy_pairs]
            readonly_restored = any(prev_ro.values())
        except PermissionError as exc:
            logger.exception("Permissão negada ao aplicar perfil '%s'", cleaned)
            return self._err(f"Permissão negada ao aplicar '{cleaned}' (feche o LoL se estiver aberto): {exc}")
        except OSError as exc:
            logger.exception("Erro ao aplicar perfil '%s'", cleaned)
            return self._err(f"Erro ao aplicar perfil '{cleaned}': {exc}")

        logger.info("Perfil '%s' aplicado em %s (arquivos: %s)", cleaned, config_dir, applied_names)
        return self._ok(
            f"Perfil '{cleaned}' aplicado com sucesso.",
            {
                "profile": cleaned,
                "files_applied": applied_names,
                "readonly_preserved": readonly_restored,
            },
        )

    def delete_profile(self, name: str) -> dict[str, Any]:
        cleaned, name_error = self._validate_profile_name(name)
        if name_error or cleaned is None:
            return self._err(name_error or "Nome de perfil inválido.")

        profile_dir = self.profiles_dir / cleaned
        if not profile_dir.is_dir():
            return self._err(f"Perfil '{cleaned}' não existe.")

        try:
            shutil.rmtree(profile_dir)
        except OSError as exc:
            logger.exception("Erro ao remover perfil '%s'", cleaned)
            return self._err(f"Erro ao excluir perfil '{cleaned}': {exc}")

        logger.info("Perfil '%s' removido.", cleaned)
        return self._ok(f"Perfil '{cleaned}' removido.")