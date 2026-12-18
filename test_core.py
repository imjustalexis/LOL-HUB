from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from core.config_manager import ConfigManager
from core.links_registry import LinksRegistry
from infra.logger import DEFAULT_LOG_PATH, setup_logger

SAMPLE_GAME_CFG = """[General]
Width=1920
Height=1080
WindowMode=2
WaitForVerticalSync=0
GameMouseSpeed=10
RelativeTeamColors=0

[Performance]
FrameCapType=7
ShadowsEnabled=1

[HUD]
GlobalScale=0.8000
MinimapScale=1.2500
ChatScale=100
ShowSummonerNames=1
ShowSummonerNamesInScoreboard=1
ShowAlliedChat=1
ShowAllChannelChat=1
ChatChannelVisibility=2
"""

SAMPLE_PERSISTED = {
    "files": [
        {
            "name": "Game.cfg",
            "sections": [
                {
                    "name": "HUD",
                    "settings": [
                        {"name": "ShowSummonerNames", "value": "1"},
                        {"name": "ShowSummonerNamesInScoreboard", "value": "1"},
                        {"name": "ShowAlliedChat", "value": "1"},
                        {"name": "ShowAllChannelChat", "value": "1"},
                        {"name": "ChatChannelVisibility", "value": "2"},
                    ],
                }
            ],
        }
    ]
}


def run_tests() -> None:
    setup_logger()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        mock_lol_config = tmp_path / "LoL" / "Config"
        mock_profiles = tmp_path / "profiles"
        mock_settings = tmp_path / "settings.json"

        mock_lol_config.mkdir(parents=True)
        shutil.copyfile(Path("config/settings.json"), mock_settings)

        (mock_lol_config / "game.cfg").write_text(SAMPLE_GAME_CFG, encoding="utf-8")
        (mock_lol_config / "PersistedSettings.json").write_text(
            json.dumps(SAMPLE_PERSISTED, indent=4),
            encoding="utf-8",
        )
        (mock_lol_config / "input.ini").write_text("[Quickbinds]\n", encoding="utf-8")

        manager = ConfigManager(settings_path=mock_settings, profiles_dir=mock_profiles)
        registry = LinksRegistry(settings_path=mock_settings)

        print("1. Definindo caminho da pasta Config mock...")
        res = manager.set_lol_config_path(str(mock_lol_config))
        assert res["ok"], res

        print("2. Lendo preview interpretado...")
        preview = manager.get_preview()
        assert preview["ok"], preview
        print("   Video:", preview["data"]["video"])
        print("   Privacy antes:", preview["data"]["privacy"])

        print("3. Validando entrada vazia ao salvar perfil...")
        empty_profile = manager.save_profile("   ")
        assert not empty_profile["ok"], "Perfil vazio deveria falhar"

        print("4. Salvando perfil 'default'...")
        saved = manager.save_profile("default")
        assert saved["ok"], saved

        print("5. Ativando Read-Only...")
        ro_on = manager.set_readonly(True)
        assert ro_on["ok"] and ro_on["data"]["all_readonly"], ro_on
        ro_filenames = [Path(f["path"]).name for f in ro_on["data"]["files"]]
        assert "input.ini" in ro_filenames, ro_on

        print("6. Aplicando perfil 'default' (e verificando backup automático)...")
        applied = manager.apply_profile("default")
        assert applied["ok"], applied
        profiles = manager.list_profiles()
        profile_names = [p["name"] for p in profiles["data"]]
        assert "_auto_backup" in profile_names and "default" in profile_names
        default_profile = next(p for p in profiles["data"] if p["name"] == "default")
        assert default_profile["has_input_ini"] is True, default_profile

        ro_after = manager.get_readonly_status()
        assert ro_after["data"]["all_readonly"], "Read-Only deveria ter sido preservado!"

        print("7. Desativando Read-Only...")
        ro_off = manager.set_readonly(False)
        assert ro_off["ok"] and not ro_off["data"]["all_readonly"]

        print("10. Testando LinksRegistry...")
        hub = registry.get_hub_data()
        assert hub["ok"] and len(hub["data"]["leagues"]) >= 5
        assert not registry.add_quick_link("", "https://op.gg")["ok"]
        added = registry.add_quick_link("DeepLoL", "deeplol.gg")
        assert added["ok"], added
        removed = registry.remove_quick_link(added["data"]["id"])
        assert removed["ok"], removed

    print("\n✅ TODOS OS TESTES DA FATIA 1 PASSARAM!")
    print(f"📄 Logs gravados em: {DEFAULT_LOG_PATH}")


if __name__ == "__main__":
    run_tests()