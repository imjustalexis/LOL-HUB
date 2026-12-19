(() => {
  "use strict";

  // =========================================================================
  // Camada Adaptadora: window.pywebview.api -> fallback para dados locais
  // =========================================================================
  const mockStore = {
    lolPath: "C:\\Riot Games\\League of Legends\\Config",
    activeProfile: "default",
    readOnly: false,
    selectedLeague: "cblol",
    leagues: [
      { id: "cblol", name: "CBLOL", title: "CBLOL — Etapa Ao Vivo", subtitle: "Transmissão oficial em português", live: false, url: "https://lolesports.com/live/cblol" },
      { id: "lck", name: "LCK", title: "LCK — League of Legends Champions Korea", subtitle: "Transmissão oficial LCK", live: false, url: "https://lolesports.com/live/lck" },
      { id: "lec", name: "LEC", title: "LEC — EMEA Championship", subtitle: "Transmissão oficial LEC", live: false, url: "https://lolesports.com/live/lec" },
      { id: "lpl", name: "LPL", title: "LPL — China Pro League", subtitle: "Transmissão oficial LPL", live: false, url: "https://lolesports.com/live/lpl" },
      { id: "lcs", name: "LCS", title: "LCS — North America", subtitle: "Transmissão oficial LCS", live: false, url: "https://lolesports.com/live/lcs" },
      { id: "intl", name: "LoL Esports", title: "LoL Esports — Central Global", subtitle: "Calendário, partidas e VODs", live: false, url: "https://lolesports.com/" }
    ],
    pinnedOfficial: [
      { title: "Notas da Atualização (Patch Atual)", subtitle: "Mudanças de campeões, itens e sistemas", url: "https://www.leagueoflegends.com/pt-br/news/tags/patch-notes/" },
      { title: "Histórico de Patches", subtitle: "Arquivo completo de atualizações", url: "https://wiki.leagueoflegends.com/en-us/Patch" },
      { title: "Histórico de Campeões & Mudanças", subtitle: "Balanceamento por campeão", url: "https://wiki.leagueoflegends.com/en-us/List_of_champions" },
      { title: "Notícias Oficiais do LoL", subtitle: "Comunicados e novidades da Riot", url: "https://www.leagueoflegends.com/pt-br/news/" }
    ],
    rioters: [
      { handle: "@LeagueOfLegends", url: "https://x.com/LeagueOfLegends" },
      { handle: "@RiotPhroxzon", url: "https://x.com/RiotPhroxzon" },
      { handle: "@CBLOL", url: "https://x.com/CBLOL" },
      { handle: "@lolesports", url: "https://x.com/lolesports" }
    ],
    leakers: [
      { handle: "@Spideraxe30", role: "PBE & Datamine", url: "https://x.com/Spideraxe30" },
      { handle: "@SkinSpotlights", role: "Skins & Previews", url: "https://x.com/SkinSpotlights" },
      { handle: "@LeagueOfLeaks", role: "Rumores & Vazamentos", url: "https://x.com/LeagueOfLeaks" }
    ],
    quickLinks: [
      { name: "OP.GG", url: "https://www.op.gg/" },
      { name: "U.GG", url: "https://u.gg/" },
      { name: "League of Graphs", url: "https://www.leagueofgraphs.com/" },
      { name: "LoLalytics", url: "https://lolalytics.com/" }
    ],
    profiles: [
      { name: "_auto_backup", is_auto_backup: true, has_game_cfg: true, has_persisted_settings: true, has_input_ini: true, created_at: "2026-12-17 20:10" }
    ],
    preview: {
      video: { "Resolução": "1920x1080", "Modo de Janela": "Sem Bordas", "Limite de FPS": "144 FPS", "V-Sync": "Desativado" },
      gameplay: { "Ataque-Movimento": "Ativado", "Indicador de Alcance": "Ativado", "Câmera": "Livre", "Sensibilidade": "50" },
      privacy: { "Ocultar Nomes": "Não", "Chat Todos": "Desativado" },
      warnings: []
    }
  };

  function hasPywebview() {
    return Boolean(window.pywebview && window.pywebview.api);
  }

  function ok(message, data = null) {
    return Promise.resolve({ ok: true, message, data });
  }

  function fail(message, data = null) {
    return Promise.resolve({ ok: false, message, data });
  }

  const api = {
    async getHubData() {
      if (hasPywebview() && typeof window.pywebview.api.get_hub_data === "function") {
        return window.pywebview.api.get_hub_data();
      }
      return ok("Dados do Hub carregados.", {
        selected_league: mockStore.selectedLeague,
        leagues: mockStore.leagues,
        pinned_official: mockStore.pinnedOfficial,
        rioters: mockStore.rioters,
        leakers: mockStore.leakers,
        quick_links: mockStore.quickLinks
      });
    },

    async selectLeague(leagueId) {
      if (hasPywebview() && typeof window.pywebview.api.select_league === "function") {
        return window.pywebview.api.select_league(leagueId);
      }
      mockStore.selectedLeague = leagueId;
      return ok(`Liga ${leagueId} selecionada.`, { selected_league: leagueId });
    },

    async addQuickLink(name, url) {
      if (hasPywebview() && typeof window.pywebview.api.add_quick_link === "function") {
        return window.pywebview.api.add_quick_link(name, url);
      }
      mockStore.quickLinks.push({ name, url });
      return ok(`Atalho "${name}" adicionado.`, { quick_links: mockStore.quickLinks });
    },

    async removeQuickLink(name) {
      if (hasPywebview() && typeof window.pywebview.api.remove_quick_link === "function") {
        return window.pywebview.api.remove_quick_link(name);
      }
      mockStore.quickLinks = mockStore.quickLinks.filter((item) => item.name !== name);
      return ok(`Atalho "${name}" removido.`, { quick_links: mockStore.quickLinks });
    },

    async openPopup(title, url) {
      if (hasPywebview() && typeof window.pywebview.api.open_popup === "function") {
        const res = await window.pywebview.api.open_popup(title, url);
        if (res && res.ok) {
          showPopupBackdrop(title);
        }
        return res;
      }
      openMockModal(title, url);
      return ok("Popup aberto (modo de teste).");
    },

    async openActivePopupExternal() {
      if (hasPywebview() && typeof window.pywebview.api.open_active_popup_external === "function") {
        return window.pywebview.api.open_active_popup_external();
      }
      return fail("Disponível apenas no aplicativo desktop.");
    },

    async isPopupOpen() {
      if (hasPywebview() && typeof window.pywebview.api.is_popup_open === "function") {
        return window.pywebview.api.is_popup_open();
      }
      return ok("Status do mini-navegador.", { open: false });
    },

    async closePopup() {
      if (hasPywebview() && typeof window.pywebview.api.close_popup === "function") {
        return window.pywebview.api.close_popup();
      }
      return ok("Mini-navegador fechado.");
    },

    async focusPopup() {
      if (hasPywebview() && typeof window.pywebview.api.sync_popup_focus === "function") {
        return window.pywebview.api.sync_popup_focus(true);
      }
      return ok("Foco atualizado.");
    },

    async openExternal(url) {
      if (hasPywebview() && typeof window.pywebview.api.open_external === "function") {
        return window.pywebview.api.open_external(url);
      }
      window.open(url, "_blank", "noopener,noreferrer");
      return ok("Aberto no navegador padrão.");
    },

    async getConfigState() {
      if (hasPywebview() && typeof window.pywebview.api.get_config_state === "function") {
        return window.pywebview.api.get_config_state();
      }
      return ok("Estado de configurações carregado.", {
        lol_path: mockStore.lolPath,
        active_profile: mockStore.activeProfile,
        read_only: mockStore.readOnly,
        profiles: mockStore.profiles,
        preview: mockStore.preview
      });
    },

    async setLolPath(path) {
      if (hasPywebview() && typeof window.pywebview.api.set_lol_path === "function") {
        return window.pywebview.api.set_lol_path(path);
      }
      mockStore.lolPath = path;
      return ok("Caminho do LoL atualizado.", { lol_path: path });
    },

    async toggleReadOnly() {
      if (hasPywebview() && typeof window.pywebview.api.toggle_read_only === "function") {
        return window.pywebview.api.toggle_read_only();
      }
      mockStore.readOnly = !mockStore.readOnly;
      return ok(`Somente Leitura ${mockStore.readOnly ? "ativado" : "desativado"}.`, { read_only: mockStore.readOnly });
    },

    async saveProfile(name) {
      if (hasPywebview() && typeof window.pywebview.api.save_profile === "function") {
        return window.pywebview.api.save_profile(name);
      }
      if (name === "_auto_backup") {
        return fail("Nome reservado pelo sistema.");
      }
      const existing = mockStore.profiles.find((p) => p.name === name);
      if (!existing) {
        mockStore.profiles.push({
          name,
          is_auto_backup: false,
          has_game_cfg: true,
          has_persisted_settings: true,
          has_input_ini: true,
          created_at: new Date().toISOString().slice(0, 16).replace("T", " ")
        });
      }
      return ok(`Perfil "${name}" salvo.`, { profiles: mockStore.profiles });
    },

    async applyProfile(name) {
      if (hasPywebview() && typeof window.pywebview.api.apply_profile === "function") {
        return window.pywebview.api.apply_profile(name);
      }
      mockStore.activeProfile = name;
      return ok(`Perfil "${name}" aplicado com sucesso.`, { active_profile: name });
    },

    async deleteProfile(name) {
      if (hasPywebview() && typeof window.pywebview.api.delete_profile === "function") {
        return window.pywebview.api.delete_profile(name);
      }
      mockStore.profiles = mockStore.profiles.filter((p) => p.name !== name || p.is_auto_backup);
      return ok(`Perfil "${name}" excluído.`, { profiles: mockStore.profiles });
    }
  };

  // =========================================================================
  // Estado da Interface & Trava contra duplo clique
  // =========================================================================
  const state = {
    busy: false,
    pendingApplyProfile: null,
    modalUrl: "",
    hub: null,
    config: null
  };

  async function withBusy(fn) {
    if (state.busy) return;
    state.busy = true;
    setInteractiveDisabled(true);
    try {
      await fn();
    } finally {
      state.busy = false;
      setInteractiveDisabled(false);
    }
  }

  function setInteractiveDisabled(disabled) {
    document.querySelectorAll("[data-action], #btn-confirm-add-link, #btn-save-path, #btn-save-profile, #btn-confirm-apply").forEach((el) => {
      el.disabled = disabled;
    });
  }

  // =========================================================================
  // Controle de Zoom (mínimo 110%, padrão 140%, máximo 140%, de 10 em 10%)
  // =========================================================================
  const ZOOM_STORAGE_KEY = "lol_hub_zoom";
  const ZOOM_DEFAULT = 1.40;
  const ZOOM_MIN = 1.10;
  const ZOOM_MAX = 1.40;
  const ZOOM_STEP = 0.10;
  let currentZoom = ZOOM_DEFAULT;
  let zoomBubbleTimer = null;

  function applyZoom(value, showBubble = true) {
    const rounded = Math.round(value * 10) / 10;
    const clamped = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, rounded));
    currentZoom = clamped;

    const shell = document.querySelector(".app-shell") || document.body;
    shell.style.zoom = currentZoom;

    const bubble = document.getElementById("zoom-bubble");
    if (bubble) {
      bubble.textContent = `${Math.round(currentZoom * 100)}%`;
      if (showBubble) {
        bubble.hidden = false;
        if (zoomBubbleTimer) {
          clearTimeout(zoomBubbleTimer);
        }
        zoomBubbleTimer = setTimeout(() => {
          bubble.hidden = true;
          zoomBubbleTimer = null;
        }, 1400);
      }
    }

    try {
      localStorage.setItem(ZOOM_STORAGE_KEY, String(currentZoom));
    } catch (_err) {
      // Ignora erro de armazenamento local se indisponível
    }
  }

  function initZoom() {
    let saved = null;
    try {
      saved = localStorage.getItem(ZOOM_STORAGE_KEY);
    } catch (_err) {
      saved = null;
    }
    const parsed = saved !== null ? parseFloat(saved) : ZOOM_DEFAULT;
    applyZoom(Number.isFinite(parsed) ? parsed : ZOOM_DEFAULT, false);
  }

  // =========================================================================
  // Filtro de Ligas Visíveis
  // =========================================================================
  const LEAGUE_FILTER_STORAGE_KEY = "lol_hub_visible_leagues";

  function getVisibleLeagueIds(leagues) {
    const allIds = leagues.map((l) => l.id);
    try {
      const raw = localStorage.getItem(LEAGUE_FILTER_STORAGE_KEY);
      if (!raw) return allIds;
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) {
        const valid = parsed.filter((id) => allIds.includes(id));
        return valid.length > 0 ? valid : allIds;
      }
    } catch (_err) {
      // Ignora erro de armazenamento local
    }
    return allIds;
  }

  function saveVisibleLeagueIds(ids) {
    try {
      localStorage.setItem(LEAGUE_FILTER_STORAGE_KEY, JSON.stringify(ids));
    } catch (_err) {
      // Ignora erro de armazenamento local
    }
  }

  function extractSiteNameFromUrl(rawUrl) {
    const trimmed = String(rawUrl || "").trim();
    if (!trimmed) return "";
    const withProtocol = /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
    try {
      const hostname = new URL(withProtocol).hostname.replace(/^www\./i, "");
      if (!hostname) return "";
      const parts = hostname.split(".");
      if (parts.length === 2 && parts[0].length <= 2 && parts[1].length <= 3) {
        return hostname.toUpperCase();
      }
      const main = parts[0] || hostname;
      return main.charAt(0).toUpperCase() + main.slice(1);
    } catch (_err) {
      return "";
    }
  }

  function openAddLinkModal() {
    const modal = document.getElementById("add-link-modal");
    const urlInput = document.getElementById("modal-link-url");
    const nameInput = document.getElementById("modal-link-name");
    if (!modal || !urlInput || !nameInput) return;
    urlInput.value = "";
    nameInput.value = "";
    modal.hidden = false;
    urlInput.focus();
  }

  function closeAddLinkModal() {
    const modal = document.getElementById("add-link-modal");
    if (modal) modal.hidden = true;
  }

  // =========================================================================
  // Avisos & Janela de Teste
  // =========================================================================
  function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    if (!container) return;
    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3200);
  }

  function openMockModal(title, url) {
    state.modalUrl = url;
    document.getElementById("popup-modal-title").textContent = title;
    document.getElementById("popup-modal-url").textContent = url;
    document.getElementById("popup-modal").hidden = false;
  }

  function closeMockModal() {
    document.getElementById("popup-modal").hidden = true;
    state.modalUrl = "";
  }

  // =========================================================================
  // Renderização: HUB
  // =========================================================================
  function renderHub() {
    if (!state.hub) return;
    const { selected_league, leagues, pinned_official, rioters, leakers, quick_links } = state.hub;

    // Bloco 1: Ligas
    const visibleIds = getVisibleLeagueIds(leagues);
    const visibleLeagues = leagues.filter((lg) => visibleIds.includes(lg.id));
    let activeLeagueId = selected_league;
    if (visibleLeagues.length > 0 && !visibleLeagues.some((lg) => lg.id === activeLeagueId)) {
      activeLeagueId = visibleLeagues[0].id;
      state.hub.selected_league = activeLeagueId;
    }

    const pillsEl = document.getElementById("league-pills");
    pillsEl.innerHTML = "";
    visibleLeagues.forEach((lg) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `league-pill${lg.id === activeLeagueId ? " active" : ""}`;
      btn.textContent = lg.name;
      btn.addEventListener("click", () => withBusy(async () => {
        const res = await api.selectLeague(lg.id);
        if (res.ok) {
          state.hub.selected_league = lg.id;
          renderHub();
        } else {
          showToast(res.message, "error");
        }
      }));
      pillsEl.appendChild(btn);
    });

    const popoverEl = document.getElementById("league-filter-popover");
    if (popoverEl) {
      popoverEl.innerHTML = "";
      leagues.forEach((lg) => {
        const label = document.createElement("label");
        label.className = "league-filter-option";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.checked = visibleIds.includes(lg.id);
        checkbox.addEventListener("change", () => {
          const currentIds = getVisibleLeagueIds(leagues);
          let nextIds;
          if (checkbox.checked) {
            nextIds = currentIds.includes(lg.id) ? currentIds : [...currentIds, lg.id];
          } else {
            nextIds = currentIds.filter((id) => id !== lg.id);
            if (nextIds.length === 0) {
              checkbox.checked = true;
              showToast("Mantenha pelo menos uma liga visível.", "error");
              return;
            }
          }
          saveVisibleLeagueIds(nextIds);
          renderHub();
        });
        const span = document.createElement("span");
        span.textContent = lg.name;
        label.appendChild(checkbox);
        label.appendChild(span);
        popoverEl.appendChild(label);
      });
    }

    const featured = visibleLeagues.find((l) => l.id === activeLeagueId) || visibleLeagues[0] || leagues[0];
    const featuredEl = document.getElementById("league-featured");
    if (featured) {
      const isLive = Boolean(featured.live);
      featuredEl.innerHTML = `
        <div class="league-featured-info">
          <span class="live-badge ${isLive ? "" : "is-offline"}">
            ${isLive ? "● AO VIVO" : "○ OFFLINE / CALENDÁRIO"}
          </span>
          <div class="league-featured-title">${escapeHtml(featured.title)}</div>
          ${isLive ? `<div class="league-featured-sub">${escapeHtml(featured.subtitle)}</div>` : ``}
        </div>
        <button type="button" class="btn btn-primary" id="btn-open-stream">${isLive ? "Abrir Transmissão" : "Ver Calendário / VODs"}</button>
      `;
      document.getElementById("btn-open-stream").addEventListener("click", () => {
        withBusy(() => api.openPopup(featured.title, featured.url));
      });
    }

    // Bloco 2: Fixados Oficiais
    const pinnedEl = document.getElementById("pinned-official-list");
    pinnedEl.innerHTML = "";
    pinned_official.forEach((item) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "pinned-card";
      card.innerHTML = `
        <div class="pinned-top">
          <span class="pin-badge">
            <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 17v5"></path>
              <path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"></path>
            </svg>
            PIN
          </span>
        </div>
        <div class="card-title">${escapeHtml(item.title)}</div>
        <div class="card-sub">${escapeHtml(item.subtitle)}</div>
      `;
      card.addEventListener("click", () => withBusy(() => api.openPopup(item.title, item.url)));
      pinnedEl.appendChild(card);
    });

    // Rioters no X
    const riotersEl = document.getElementById("rioters-list");
    riotersEl.innerHTML = "";
    rioters.forEach((r) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "rioter-chip";
      chip.textContent = r.handle;
      chip.addEventListener("click", () => withBusy(() => api.openPopup(r.handle, r.url)));
      riotersEl.appendChild(chip);
    });

    // Bloco 3: Leakers
    const leakersEl = document.getElementById("leakers-list");
    leakersEl.innerHTML = "";
    leakers.forEach((lk) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = "leaker-card";
      card.innerHTML = `
        <div class="card-title">${escapeHtml(lk.handle)}</div>
        <div class="card-sub">${escapeHtml(lk.role)}</div>
      `;
      card.addEventListener("click", () => withBusy(() => api.openPopup(lk.handle, lk.url)));
      leakersEl.appendChild(card);
    });

    // Bloco 4: Atalhos Rápidos
    const linksEl = document.getElementById("quick-links-grid");
    linksEl.innerHTML = "";
    quick_links.forEach((link) => {
      const wrapper = document.createElement("div");
      wrapper.className = "quick-link-item";

      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "quick-link-open";
      openBtn.textContent = link.name;
      openBtn.addEventListener("click", () => withBusy(() => api.openPopup(link.name, link.url)));

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "quick-link-remove";
      removeBtn.title = `Remover ${link.name}`;
      removeBtn.textContent = "×";
      removeBtn.addEventListener("click", () => withBusy(async () => {
        const res = await api.removeQuickLink(link.name);
        if (res.ok) {
          state.hub.quick_links = res.data.quick_links;
          renderHub();
          showToast(res.message, "success");
        } else {
          showToast(res.message, "error");
        }
      }));

      wrapper.appendChild(openBtn);
      wrapper.appendChild(removeBtn);
      linksEl.appendChild(wrapper);
    });

    const addBtn = document.createElement("button");
    addBtn.type = "button";
    addBtn.className = "btn-add-quick-link";
    addBtn.textContent = "+ Adicionar";
    addBtn.addEventListener("click", openAddLinkModal);
    linksEl.appendChild(addBtn);
  }

  // =========================================================================
  // Renderização: CONFIGS & Barra de Status
  // =========================================================================
  function renderConfigs() {
    if (!state.config) return;
    const { lol_path, active_profile, read_only, profiles, preview } = state.config;

    const pathStatusEl = document.getElementById("header-path-status");
    if (pathStatusEl) {
      pathStatusEl.textContent = lol_path || "Caminho não definido";
    }
    document.getElementById("lol-path-input").value = lol_path || "";
    const activeLabel = active_profile === "_auto_backup" ? "Backup Automático" : (active_profile || "nenhum");
    document.getElementById("dock-active-profile").textContent = activeLabel;

    syncToggleUI("dock-btn-readonly", "cfg-btn-readonly", read_only);

    // Perfis
    const profilesEl = document.getElementById("profiles-list");
    profilesEl.innerHTML = "";
    profiles.forEach((p) => {
      const row = document.createElement("div");
      row.className = "profile-row";

      const badges = [];
      if (p.has_game_cfg) badges.push(`<span class="badge badge-accent">game.cfg</span>`);
      if (p.has_persisted_settings) badges.push(`<span class="badge badge-accent">PersistedSettings.json</span>`);
      if (p.has_input_ini) badges.push('<span class="badge badge-accent">input.ini</span>');
      if (p.is_auto_backup) badges.push(`<span class="badge">AUTO BACKUP</span>`);

      const displayName = p.name === "_auto_backup" ? "Backup Automático" : p.name;

      row.innerHTML = `
        <div class="profile-meta">
          <div class="profile-name-row">
            <span class="profile-name">${escapeHtml(displayName)}</span>
            ${badges.join("")}
          </div>
          <span class="profile-date">Criado em: ${escapeHtml(p.created_at || "-")}</span>
        </div>
        <div class="profile-actions">
          <button type="button" class="btn btn-primary btn-apply-profile">Aplicar</button>
          ${p.is_auto_backup ? "" : `<button type="button" class="btn btn-danger btn-delete-profile">Excluir</button>`}
        </div>
      `;

      row.querySelector(".btn-apply-profile").addEventListener("click", () => {
        state.pendingApplyProfile = p.name;
        document.getElementById("profile-confirm-text").textContent =
          `Sobrescrever configurações atuais do LoL com o perfil "${displayName}"?`;
        document.getElementById("profile-confirm-box").hidden = false;
      });

      const delBtn = row.querySelector(".btn-delete-profile");
      if (delBtn) {
        delBtn.addEventListener("click", () => withBusy(async () => {
          const res = await api.deleteProfile(p.name);
          if (res.ok) {
            state.config.profiles = res.data.profiles;
            renderConfigs();
            showToast(res.message, "success");
          } else {
            showToast(res.message, "error");
          }
        }));
      }

      profilesEl.appendChild(row);
    });

    // Preview
    renderPreviewGroup("preview-video", preview.video);
    renderPreviewGroup("preview-gameplay", preview.gameplay);
    renderPreviewGroup("preview-privacy", preview.privacy);

    const warningsEl = document.getElementById("preview-warnings");
    if (preview.warnings && preview.warnings.length > 0) {
      warningsEl.hidden = false;
      warningsEl.innerHTML = preview.warnings.map((w) => `<div>• ${escapeHtml(w)}</div>`).join("");
    } else {
      warningsEl.hidden = true;
      warningsEl.innerHTML = "";
    }
  }

  function syncToggleUI(dockId, cfgId, isOn) {
    const dockBtn = document.getElementById(dockId);
    const cfgBtn = document.getElementById(cfgId);
    const label = isOn ? "LIGADO" : "DESLIGADO";

    if (dockBtn) {
      dockBtn.classList.toggle("is-on", isOn);
      dockBtn.setAttribute("aria-pressed", String(isOn));
      const stateEl = dockBtn.querySelector(".toggle-state");
      if (stateEl) stateEl.textContent = label;
    }

    if (cfgBtn) {
      cfgBtn.classList.toggle("is-on", isOn);
      cfgBtn.setAttribute("aria-pressed", String(isOn));
      const switchEl = cfgBtn.querySelector(".switch-state");
      if (switchEl) switchEl.textContent = label;
    }
  }

  function renderPreviewGroup(elementId, obj) {
    const el = document.getElementById(elementId);
    el.innerHTML = "";
    const entries = Object.entries(obj || {});
    if (entries.length === 0) {
      el.innerHTML = `<div class="preview-row"><dt>Status</dt><dd>Sem dados</dd></div>`;
      return;
    }
    entries.forEach(([k, v]) => {
      const row = document.createElement("div");
      row.className = "preview-row";
      row.innerHTML = `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(String(v))}</dd>`;
      el.appendChild(row);
    });
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  // =========================================================================
  // Eventos & Inicialização
  // =========================================================================
  function bindEvents() {
    // Abas
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        document.querySelectorAll(".tab-btn").forEach((b) => {
          const active = b.dataset.tab === target;
          b.classList.toggle("active", active);
          b.setAttribute("aria-selected", String(active));
        });
        document.getElementById("tab-hub").hidden = target !== "hub";
        document.getElementById("tab-configs").hidden = target !== "configs";
      });
    });

    // Toggles compartilhados (Dock + Configs)
    document.querySelectorAll('[data-action="toggle-readonly"]').forEach((btn) => {
      btn.addEventListener("click", () => withBusy(async () => {
        const res = await api.toggleReadOnly();
        if (res.ok) {
          state.config.read_only = res.data.read_only;
          renderConfigs();
          showToast(res.message, "success");
        } else {
          showToast(res.message, "error");
        }
      }));
    });

    // Filtro de Ligas
    const btnToggleLeagueFilter = document.getElementById("btn-toggle-league-filter");
    const leagueFilterPopover = document.getElementById("league-filter-popover");
    if (btnToggleLeagueFilter && leagueFilterPopover) {
      btnToggleLeagueFilter.addEventListener("click", (e) => {
        e.stopPropagation();
        leagueFilterPopover.hidden = !leagueFilterPopover.hidden;
      });
      document.addEventListener("click", (e) => {
        if (!leagueFilterPopover.hidden && !leagueFilterPopover.contains(e.target) && e.target !== btnToggleLeagueFilter) {
          leagueFilterPopover.hidden = true;
        }
      });
    }

    // Controle de Zoom (protegido caso os botões não existam no HTML)
    const btnZoomIn = document.getElementById("btn-zoom-in");
    const btnZoomOut = document.getElementById("btn-zoom-out");
    if (btnZoomIn) {
      btnZoomIn.addEventListener("click", () => {
        applyZoom(currentZoom + ZOOM_STEP);
      });
    }
    if (btnZoomOut) {
      btnZoomOut.addEventListener("click", () => {
        applyZoom(currentZoom - ZOOM_STEP);
      });
    }
    document.addEventListener("keydown", (e) => {
      if (!e.ctrlKey && !e.metaKey) return;
      if (e.key === "+" || e.key === "=") {
        e.preventDefault();
        applyZoom(currentZoom + ZOOM_STEP);
      } else if (e.key === "-") {
        e.preventDefault();
        applyZoom(currentZoom - ZOOM_STEP);
      } else if (e.key === "0") {
        e.preventDefault();
        applyZoom(ZOOM_DEFAULT);
      }
    });

    // Modal de Atalho Rápido
    const modalUrlInput = document.getElementById("modal-link-url");
    const modalNameInput = document.getElementById("modal-link-name");
    if (modalUrlInput && modalNameInput) {
      modalUrlInput.addEventListener("input", () => {
        if (!modalNameInput.value.trim()) {
          const detected = extractSiteNameFromUrl(modalUrlInput.value);
          if (detected) {
            modalNameInput.value = detected;
          }
        }
      });
    }

    document.getElementById("add-link-modal-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const name = modalNameInput.value.trim();
      const url = modalUrlInput.value.trim();

      if (!name || !url) {
        showToast("Preencha o nome e a URL do atalho.", "warning");
        return;
      }
      if (!/^https?:\/\/.+/i.test(url)) {
        showToast("Informe uma URL válida começando com http:// ou https://.", "warning");
        return;
      }

      withBusy(async () => {
        const res = await api.addQuickLink(name, url);
        if (res.ok) {
          state.hub.quick_links = res.data.quick_links;
          closeAddLinkModal();
          renderHub();
          showToast(res.message, "success");
        } else {
          showToast(res.message, "error");
        }
      });
    });

    document.getElementById("btn-cancel-add-link").addEventListener("click", closeAddLinkModal);
    document.getElementById("add-link-modal").addEventListener("click", (e) => {
      if (e.target.id === "add-link-modal") closeAddLinkModal();
    });

    // Salvar Caminho do LoL
    document.getElementById("lol-path-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const path = document.getElementById("lol-path-input").value.trim();
      if (!path) {
        showToast("Informe o caminho da pasta Config do LoL.", "warning");
        return;
      }
      withBusy(async () => {
        const res = await api.setLolPath(path);
        if (res.ok) {
          state.config.lol_path = res.data.lol_path;
          await refreshConfigState();
          showToast(res.message, "success");
        } else {
          showToast(res.message, "error");
        }
      });
    });

    // Salvar Perfil
    document.getElementById("profile-save-form").addEventListener("submit", (e) => {
      e.preventDefault();
      const input = document.getElementById("profile-name-input");
      const name = input.value.trim();
      if (!name) {
        showToast("Digite um nome para o perfil.", "warning");
        return;
      }
      withBusy(async () => {
        const res = await api.saveProfile(name);
        if (res.ok) {
          state.config.profiles = res.data.profiles;
          input.value = "";
          renderConfigs();
          showToast(res.message, "success");
        } else {
          showToast(res.message, "error");
        }
      });
    });

    // Confirmação inline de aplicar perfil
    document.getElementById("btn-confirm-apply").addEventListener("click", () => {
      if (!state.pendingApplyProfile) return;
      const targetProfile = state.pendingApplyProfile;
      withBusy(async () => {
        const res = await api.applyProfile(targetProfile);
        document.getElementById("profile-confirm-box").hidden = true;
        state.pendingApplyProfile = null;
        if (res.ok) {
          state.config.active_profile = res.data.active_profile;
          await refreshConfigState();
          showToast(res.message, "success");
        } else {
          showToast(res.message, "error");
        }
      });
    });

    document.getElementById("btn-cancel-apply").addEventListener("click", () => {
      state.pendingApplyProfile = null;
      document.getElementById("profile-confirm-box").hidden = true;
    });

    // Janela de teste
    document.getElementById("btn-close-modal").addEventListener("click", closeMockModal);
    document.getElementById("btn-open-external").addEventListener("click", () => {
      if (state.modalUrl) api.openExternal(state.modalUrl);
    });
    document.getElementById("popup-modal").addEventListener("click", (e) => {
      if (e.target.id === "popup-modal") closeMockModal();
    });

    // Fundo do Mini-Navegador Desktop
    document.getElementById("popup-stage").addEventListener("click", () => {
      api.focusPopup();
    });
    window.addEventListener("focus", () => {
      const backdrop = document.getElementById("popup-backdrop");
      if (hasPywebview() && backdrop && !backdrop.hidden) {
        api.focusPopup();
      }
    });
    document.getElementById("btn-open-active-external").addEventListener("click", async () => {
      const res = await api.openActivePopupExternal();
      if (res && res.ok) {
        hidePopupBackdrop();
      } else if (res && res.message) {
        showToast(res.message, "error");
      }
    });
    document.getElementById("btn-close-active-popup").addEventListener("click", async () => {
      await api.closePopup();
      hidePopupBackdrop();
    });
  }

  let popupWatchTimer = null;

  function hidePopupBackdrop() {
    if (popupWatchTimer !== null) {
      clearInterval(popupWatchTimer);
      popupWatchTimer = null;
    }
    const backdrop = document.getElementById("popup-backdrop");
    if (backdrop) backdrop.hidden = true;
  }

  function showPopupBackdrop(title) {
    const backdrop = document.getElementById("popup-backdrop");
    if (!backdrop) return;
    const titleEl = document.getElementById("popup-active-title");
    if (titleEl) {
      titleEl.textContent = title || "Mini-navegador";
    }
    backdrop.hidden = false;
    if (popupWatchTimer !== null) {
      clearInterval(popupWatchTimer);
    }
    popupWatchTimer = setInterval(async () => {
      try {
        const res = await api.isPopupOpen();
        if (!res || !res.data || !res.data.open) {
          hidePopupBackdrop();
        }
      } catch (_err) {
        hidePopupBackdrop();
      }
    }, 250);
  }

  async function refreshConfigState() {
    const cfgRes = await api.getConfigState();
    if (cfgRes.ok) {
      state.config = cfgRes.data;
      renderConfigs();
    }
  }

  async function loadInitialData() {
    const [hubRes, cfgRes] = await Promise.all([api.getHubData(), api.getConfigState()]);
    if (hubRes.ok) {
      state.hub = hubRes.data;
      renderHub();
    } else {
      showToast(hubRes.message || "Erro ao carregar Hub.", "error");
    }

    if (cfgRes.ok) {
      state.config = cfgRes.data;
      renderConfigs();
      if (state.config?.preview?.warnings?.length > 0) {
        showToast(state.config.preview.warnings[0], "warning");
      }
    } else {
      showToast(cfgRes.message || "Erro ao carregar Configs.", "error");
    }
  }

  async function init() {
    initZoom();
    bindEvents();
    await loadInitialData();
  }

  document.addEventListener("DOMContentLoaded", init);
  window.addEventListener("pywebviewready", loadInitialData);
})();