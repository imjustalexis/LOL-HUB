# LOL HUB `v1.0`

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat&logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-Puro-F7DF1E?style=flat&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat&logo=css3&logoColor=white)

O **LOL HUB** nasceu de um projeto pessoal: eu sentia falta de ter um painel único no segundo monitor para acompanhar o cenário competitivo de **League of Legends** sem precisar deixar dezenas de abas abertas. Feito para fãs do competitivo, ele reúne campeonatos, atualizações, notícias, Rioters e leakers em um só lugar — junto de um mini-navegador leve sem login e um gerenciador local de configurações.

---

## O que o aplicativo faz

- **Central de Esports e Ligas:** seletor rápido de campeonatos (`CBLOL`, `LCS`, `LEC`, `LCK`, `LPL` e `LoL Esports`) com filtro de ligas visíveis e indicação de transmissão ao vivo ou calendário.
- **Notícias, Notas de Atualização e Rioters:** atalhos fixados para Notas da Atualização, Histórico de Patches, Histórico de Campeões, Notícias Oficiais e perfis de Rioters no X.
- **Updates e Leakers (PBE):** seção dedicada para acompanhar novidades do PBE e vazamentos em um só lugar.
- **Atalhos Rápidos:** barra superior com sites úteis (`OP.GG`, `U.GG`, `League of Graphs`, `LoLalytics`) e botão `+ Adicionar` que sugere automaticamente o nome do site pelo endereço.
- **Mini-Navegador leve:** abre integrado à janela, sem barra de endereço e sem login salvo, liberando memória ao fechar. Conta com botão para **Abrir no navegador padrão** caso algum site peça login ou falhe.
- **Trava Somente Leitura e Backups locais:** protege `game.cfg`, `PersistedSettings.json` e `input.ini` contra alterações da nuvem da Riot com 1 clique, salva e restaura perfis com confirmação e cria **Backup Automático** com prévia legível das configurações.

---

## Como usar (Windows)

> **Em breve:** o executável pronto (`.exe`) ficará disponível na aba **Releases** aqui do GitHub — bastará baixar e abrir, sem precisar instalar nada.

Por enquanto, se quiser rodar direto pelo código, clique na seção abaixo.

---

<details>
<summary><strong>Para desenvolvedores (executar pelo código e estrutura)</strong></summary>

### Requisitos
- **Python 3.11+**

### Como executar
```bash
pip install -r requirements.txt
python main.py
```

### Testes do núcleo
Os testes rodam em uma pasta temporária e não alteram os arquivos reais do seu jogo:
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