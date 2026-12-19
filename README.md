# LOL HUB `v1.0`

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-Puro-F7DF1E?style=flat&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat&logo=css3&logoColor=white)

Central desktop minimalista para **League of Legends** (tema preto com o dourado oficial do LoL), feita para ficar aberta no monitor secundário. Reúne gerenciador local de configurações, central de campeonatos/notícias e um mini-navegador leve sem login.

---

## O que o aplicativo faz

- **Trava Somente Leitura (1 clique):** protege `game.cfg`, `PersistedSettings.json` e `input.ini` contra alterações da nuvem da Riot e destrava automaticamente ao aplicar um perfil.
- **Perfis e Backups locais:** salva e restaura seus presets com confirmação antes de sobrescrever, incluindo **Backup Automático** de segurança.
- **Prévia das configurações:** mostra de forma legível seus dados atuais de **Vídeo**, **Gameplay** e **Privacidade**.
- **Hub de Esports e Notícias:** seletor de ligas (`CBLOL`, `LCK`, `LEC`, `LPL`, `LCS` e `LoL Esports`) com filtro de ligas visíveis, além de atalhos fixados para Notas da Atualização, Histórico de Patches, Campeões, Notícias Oficiais, Rioters no X e Leakers/PBE.
- **Atalhos Rápidos:** barra superior com sites úteis (`OP.GG`, `U.GG`, `League of Graphs`, `LoLalytics`) e botão `+ Adicionar` que sugere automaticamente o nome do site pelo link.
- **Mini-Navegador leve:** abre integrado à janela, sem barra de endereço e sem login salvo, liberando memória ao fechar. Conta com botão para **Abrir no navegador padrão** caso algum site peça login ou falhe.

---

## Como usar (Windows)

> **Em breve:** o executável pronto (`.exe`) será disponibilizado na aba **Releases** aqui do GitHub — bastará baixar e abrir, sem precisar instalar nada.

Enquanto isso, se quiser rodar direto pelo código, abra a seção abaixo.

---

<details>
<summary><strong>Para desenvolvedores (executar pelo código e estrutura)</strong></summary>

### Como executar
Requer **Python 3.11+**.

```bash
pip install -r requirements.txt
python main.py
```

### Testes do núcleo
Os testes usam uma pasta temporária e não alteram os arquivos reais do seu jogo:
```bash
python test_core.py
```

### Tecnologias
- **Python 3.11+** + **pywebview** (WebView2 nativo do Windows)
- **HTML5 + CSS3 + JavaScript puro**
- Registros locais gravados em `logs/app.log`

### Estrutura do projeto
```text
lol_hub/
├── main.py
├── test_core.py
├── requirements.txt
├── SPEC.md
├── AGENTS.md
├── config/
│   ├── settings.json
│   └── profiles/
├── core/
│   ├── config_manager.py
│   ├── config_parser.py
│   └── links_registry.py
├── infra/
│   ├── logger.py
│   └── popup_browser.py
└── ui/
    ├── bridge.py
    ├── index.html
    ├── styles.css
    └── app.js
```

</details>

---

## Próximos passos
- Executável `.exe` com atualização automática pelo GitHub.
- Integração com a API do LoL Esports para status ao vivo real, prioridade de ligas e mini-player mutado.
- Opção de idioma (português / inglês).