# LOL HUB

Central desktop minimalista para League of Legends que reúne gerenciador de configurações locais com *quick toggles* e um mini-browser popup leve (sem login) para consultas rápidas.

## Funcionalidades (v1.0)

### Config Manager (100% local)
- **Perfis de backup:** salva e aplica backups nomeados de `game.cfg` e `PersistedSettings.json` com 1 clique.
- **Suporte a Read-Only:** alterna o atributo *Somente Leitura* e lida automaticamente com ele ao aplicar perfis.
- **Preview legível:** lê e interpreta as configurações atuais da pasta `Config/` do jogo.
- **Quick Toggles:** acesso rápido às configurações mais alteradas (ex: Modo Streamer).

### Mini-Browser Popup (sob demanda)
- Janela limpa via **WebView2** (`pywebview`), sem barra de endereço e sem login, que libera memória ao fechar.
- Consulta rápida de: Patch Notes, histórico de patches, histórico de campeão, notícias, perfis de leakers no X/Twitter e campeonatos ao vivo com seletor de região (LTA/CBLOL, LCK, LEC, LPL).
- Botão de fallback para **abrir no navegador padrão** caso alguma página exija login ou falhe.

### Atalhos Rápidos
- Links configuráveis para sites úteis de LoL (OP.GG, U.GG, League of Graphs, etc.).

## Stack
- **Python 3.11+**
- **CustomTkinter** — interface principal dark/all-black
- **pywebview** — mini-browser popup usando WebView2 nativo do Windows
- **stdlib** (`json`, `configparser`, `pathlib`, `shutil`, `logging`)

## Estrutura do Projeto

```text
lol_hub/
├── main.py
├── SPEC.md
├── config/
│   ├── settings.json         # Caminho da pasta do LoL, links e regiões
│   └── profiles/             # Backups nomeados
├── core/
│   ├── config_manager.py     # Backup, apply, read-only e quick toggles
│   ├── config_parser.py      # Leitura e preview interpretado
│   └── links_registry.py     # Sites, leakers e streams por região
├── infra/
│   ├── logger.py             # Logs locais
│   └── popup_browser.py      # Wrapper do pywebview sob demanda
├── ui/
│   ├── app.py                # Janela principal
│   ├── tab_configs.py        # Perfis, preview e quick toggles
│   └── tab_hub.py            # Atalhos, patches, leakers e regiões
└── logs/
    └── app.log