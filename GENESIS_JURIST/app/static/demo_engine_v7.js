/* Генезис юриста — Главный экран демонстрации и механизм экскурсий */
(function () {
  'use strict';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));

  /* Семь содержательных направлений, связанных со всеми сценариями D01–D12 */
  const DIRECTIONS = [
    {
      num: '01',
      id: 'dir-01',
      title: 'Становление профессионального знания',
      desc: 'Как из разрешённого архива, авторских статей и уточняющей беседы складывается первая подтверждённая версия опыта.',
      scenarioIds: ['D01', 'D06'],
    },
    {
      num: '02',
      id: 'dir-02',
      title: 'Как мыслит юрист',
      desc: 'От разбора ситуации по десяти уровням и правовой базы к точному расчёту, правовым графам и проверенному ответу.',
      scenarioIds: ['D02', 'D09', 'D10'],
    },
    {
      num: '03',
      id: 'dir-03',
      title: 'Развитие правовых позиций',
      desc: 'Как фиксируются изменения норм и собственных взглядов, разделяются две шкалы времени и сохраняется преемственность.',
      scenarioIds: ['D04', 'D08'],
    },
    {
      num: '04',
      id: 'dir-04',
      title: 'Исследовательский диалог',
      desc: 'Проверка новостных утверждений, обсуждение сложных дел с разных точек зрения и формулирование принципов.',
      scenarioIds: ['D03', 'D05'],
    },
    {
      num: '05',
      id: 'dir-05',
      title: 'Формализация профессионального метода',
      desc: 'Превращение подтверждённых позиций в понятную инструкцию, сравнение редакций, испытание и учёт обратной связи.',
      scenarioIds: ['D07'],
    },
    {
      num: '06',
      id: 'dir-06',
      title: 'Взаимное развитие юриста и ИИ',
      desc: 'Появление нового практического материала уточняет позицию и обогащает систему без утраты прежней логики.',
      scenarioIds: ['D12'],
    },
    {
      num: '07',
      id: 'dir-07',
      title: 'Передача профессионального опыта',
      desc: 'Публикация проверенных экспертных пакетов во внешние системы при строгом закрытии черновиков и личных заметок.',
      scenarioIds: ['D11'],
    },
  ];

  const FULL_TOUR_SEQUENCE = DIRECTIONS.flatMap(d => d.scenarioIds);

  const S = {
    scenarios: [],
    archMap: null,
    homeEl: null,
    hubEl: null,
    // Состояние экскурсии
    active: false,
    suspended: false,
    runId: null,
    scenario: null,
    stepIdx: 0,
    queue: [],        // массив scenario_id для составного маршрута (подробная экскурсия / направление)
    queuePos: 0,
    tourLabel: 'Краткая экскурсия',
    autoTimer: null,
    paused: false,
    lastEventId: null,
    lastError: null,
    lastActionResult: null,
    activeTab: 'scenarios',
    edgeFilter: '',
  };

  async function api(url, opts) {
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.detail || `Ошибка HTTP ${res.status}`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  function badge(text, kind) {
    const cls = kind === 'ok' ? 'ok' : (kind === 'warn' ? 'warn' : (kind === 'err' ? 'err' : ''));
    return `<span class="status-tag ${cls}">${esc(text)}</span>`;
  }

  function findDirectionForScenario(scenarioId) {
    return DIRECTIONS.find(d => d.scenarioIds.includes(scenarioId)) || null;
  }

  function formatMoney(v) {
    const n = Number(v);
    if (!Number.isFinite(n)) return String(v ?? '—');
    return n.toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' ₽';
  }

  function formatActionResult(step, execResp) {
    const res = execResp?.action_result || {};
    if (res.action === 'run_calc' && res.result) {
      const r = res.result;
      return `Расчёт выполнен точно (без языковой модели): проценты по ст. 395 ГК РФ — ${formatMoney(r.interest_395)}, договорная неустойка — ${formatMoney(r.contract_penalty)}.`;
    }
    if (res.check === 'case_exists') {
      return res.ok ? `Консультация найдена в рабочей базе: «${res.data?.title || 'Договор управления МКД'}».` : 'Учебная консультация не найдена.';
    }
    if (res.check === 'shift_exists') {
      return res.ok ? `Зафиксированное изменение позиции подтверждено: «${res.data?.title || 'Переход позиции'}».` : 'Объект изменения не найден.';
    }
    if (res.check === 'position_exists') {
      return res.ok ? `Связанная правовая позиция найдена: «${res.data?.title || 'Позиция эксперта'}».` : 'Позиция не найдена.';
    }
    if (res.check === 'profile_snapshot_count') {
      return `В системе сохранено снимков профессионального опыта: ${res.count ?? 0}.`;
    }
    if (res.check === 'profile_versions_count') {
      return `Сохранено последовательных версий элементов опыта: ${res.count ?? 0}.`;
    }
    if (res.check === 'collector_sources_count') {
      return `Подключено источников в режиме чтения: ${res.count ?? 0}.`;
    }
    if (res.check === 'collector_research_count') {
      return `Открытых исследовательских материалов и разборов: ${res.count ?? 0}.`;
    }
    if (res.check === 'skill_release_count') {
      return `Сформировано редакций профессиональной инструкции: ${res.count ?? 0}.`;
    }
    if (res.check === 'published_packages') {
      const list = (res.packages || []).map(p => `${p.package_id} (${p.version})`).join(', ');
      return `Опубликованных экспертных пакетов для внешней передачи: ${(res.packages || []).length}${list ? ` — ${list}` : ''}. Черновики скрыты.`;
    }
    if (res.check === 'external_logs_count') {
      return `Записей в журнале внешних обращений: ${res.count ?? 0}.`;
    }
    return step.expected_state || 'Шаг выполнен и отражён в рабочем разделе.';
  }

  /* -----------------------------------------------------------------------
   * Навигация по реальной рабочей среде
   * ----------------------------------------------------------------------- */
  function navigateRealCabinet(screen, tab) {
    const navBtn = document.querySelector(`.sidebar .nav-item[data-screen="${screen}"]`);
    if (navBtn) navBtn.click();
    if (tab) {
      setTimeout(() => {
        const tabBtn = document.querySelector(
          `[data-tab="${tab}"], [data-ctab="${tab}"], [data-col-tab="${tab}"], [data-disc-tab="${tab}"], [data-skill-tab="${tab}"], [data-plat-tab="${tab}"], [data-atab="${tab}"]`
        );
        if (tabBtn) tabBtn.click();
      }, 60);
    }
  }

  /* -----------------------------------------------------------------------
   * Главный экран демонстрации («Генезис юриста»)
   * ----------------------------------------------------------------------- */
  function ensureHomeScreen() {
    if (S.homeEl) return S.homeEl;
    S.homeEl = document.getElementById('demoHome');
    if (!S.homeEl) {
      S.homeEl = document.createElement('section');
      S.homeEl.id = 'demoHome';
      S.homeEl.className = 'demo-home';
      document.body.appendChild(S.homeEl);
    }
    return S.homeEl;
  }

  async function openHome() {
    const el = ensureHomeScreen();
    if (S.active && !S.suspended) suspendToWorkspace();
    el.classList.remove('hidden');
    if (!S.scenarios.length) {
      try { await loadScenarios(); } catch (_) {}
    }
    renderHome();
  }

  function closeHome(targetScreen) {
    if (S.homeEl) S.homeEl.classList.add('hidden');
    if (targetScreen) navigateRealCabinet(targetScreen);
  }

  function renderHome() {
    const el = ensureHomeScreen();
    const byId = Object.fromEntries(S.scenarios.map(sc => [sc.scenario_id, sc]));
    const fullStepsCount = FULL_TOUR_SEQUENCE.reduce((acc, id) => acc + (byId[id]?.step_count || 0), 0);
    const briefStepsCount = byId.OVERVIEW?.step_count || 10;

    el.innerHTML = `
      <div class="demo-home-inner">
        <div class="demo-home-top">
          <div class="demo-home-mark-row">
            <span class="demo-home-dot"></span>
            <span>Исследовательская демонстрация · Синтетические данные</span>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <button class="btn btn-sm" id="homeBtnWorkspaceTop">Рабочая среда юриста</button>
            <button class="btn btn-sm btn-ghost" id="homeBtnArchTop">Архитектура</button>
          </div>
        </div>

        <div class="demo-home-hero">
          <h1 class="demo-home-title">Генезис юриста</h1>
          <p class="demo-home-subtitle">Архитектура формирования, развития и воспроизводства профессионального мышления</p>
          <div class="demo-home-actions">
            <button class="demo-btn-primary" id="homeBtnStartTour">Начать экскурсию</button>
            <button class="demo-btn-secondary" id="homeBtnChooseDir">Выбрать направление исследования</button>
            <button class="demo-btn-secondary" id="homeBtnWorkspace">Открыть рабочую среду юриста</button>
            <button class="demo-btn-secondary" id="homeBtnArch">Изучить архитектуру системы</button>
          </div>
        </div>

        <div class="demo-formats">
          <div class="demo-format-cell">
            <div class="demo-format-kicker">5–7 минут · ${briefStepsCount} шагов</div>
            <h2 class="demo-format-title">Краткая экскурсия</h2>
            <div class="demo-format-desc">Последовательное раскрытие всей концепции от ежедневной работы юриста до передачи проверенного опыта.</div>
            <div class="demo-format-actions">
              <button class="btn btn-sm btn-accent" data-tour-format="brief" data-mode="manual">Вручную</button>
              <button class="btn btn-sm" data-tour-format="brief" data-mode="auto">Автоматически</button>
            </div>
          </div>
          <div class="demo-format-cell">
            <div class="demo-format-kicker">15–20 минут · ${fullStepsCount} шагов</div>
            <h2 class="demo-format-title">Подробная экскурсия</h2>
            <div class="demo-format-desc">Последовательный проход по всем семи направлениям с показом основных механизмов и инструментов кабинета.</div>
            <div class="demo-format-actions">
              <button class="btn btn-sm btn-accent" data-tour-format="full" data-mode="manual">Вручную</button>
              <button class="btn btn-sm" data-tour-format="full" data-mode="auto">Автоматически</button>
            </div>
          </div>
          <div class="demo-format-cell">
            <div class="demo-format-kicker">Свободный маршрут</div>
            <h2 class="demo-format-title">Выборочное исследование</h2>
            <div class="demo-format-desc">Запуск любого из семи направлений целиком или отдельного демонстрационного сценария.</div>
            <div class="demo-format-actions">
              <button class="btn btn-sm" id="homeBtnScrollDirs">К списку направлений ↓</button>
            </div>
          </div>
        </div>

        <div id="homeDirectionsAnchor">
          <div class="demo-section-head">
            <h2 class="demo-section-title">Семь направлений исследования</h2>
            <div class="demo-section-sub">Каждое направление связано с действующими разделами рабочей среды и учебными сценариями</div>
          </div>
          <div class="direction-list">
            ${DIRECTIONS.map(dir => {
              const scList = dir.scenarioIds.map(id => byId[id]).filter(Boolean);
              const totalSteps = scList.reduce((acc, sc) => acc + (sc.step_count || 0), 0);
              return `
                <div class="direction-row" data-direction-id="${esc(dir.id)}">
                  <div class="direction-num">${esc(dir.num)}</div>
                  <div>
                    <div class="direction-title">${esc(dir.title)}</div>
                    <div class="direction-desc">${esc(dir.desc)}</div>
                  </div>
                  <div class="direction-scenarios">
                    ${scList.map(sc => `
                      <button class="scenario-chip ${sc.is_mock ? 'is-mock' : ''}" data-start-sc="${esc(sc.scenario_id)}" data-mode="manual" title="${esc(sc.description)}${sc.is_mock ? ' (включает имитационный сценарий)' : ''}">
                        ${esc(sc.title)}${sc.is_mock ? ' · имитация' : ''}
                      </button>
                    `).join('')}
                  </div>
                  <div class="direction-actions">
                    <span class="muted" style="font-size:11.5px;align-self:center;margin-right:4px;">${totalSteps} шаг.</span>
                    <button class="btn btn-xs btn-accent" data-start-dir="${esc(dir.id)}" data-mode="manual">Открыть</button>
                    <button class="btn btn-xs" data-start-dir="${esc(dir.id)}" data-mode="auto">Авто</button>
                  </div>
                </div>
              `;
            }).join('')}
          </div>
        </div>

        <div class="demo-home-footer">
          <div>В демонстрации используются только синтетические данные. Имитационные исследовательские сценарии отмечены отдельно и не подменяют реальные внешние запросы.</div>
          <div style="display:flex;gap:8px;align-items:center;">
            <button class="btn btn-xs" id="homeBtnReset">Восстановить исходное состояние</button>
          </div>
        </div>
      </div>
    `;

    el.querySelector('#homeBtnStartTour').addEventListener('click', () => startBriefTour('manual'));
    el.querySelector('#homeBtnChooseDir').addEventListener('click', () => {
      el.querySelector('#homeDirectionsAnchor')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    el.querySelector('#homeBtnScrollDirs').addEventListener('click', () => {
      el.querySelector('#homeDirectionsAnchor')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    el.querySelector('#homeBtnWorkspace').addEventListener('click', () => closeHome('consultations'));
    el.querySelector('#homeBtnWorkspaceTop').addEventListener('click', () => closeHome('consultations'));
    el.querySelector('#homeBtnArch').addEventListener('click', () => closeHome('architecture'));
    el.querySelector('#homeBtnArchTop').addEventListener('click', () => closeHome('architecture'));
    el.querySelector('#homeBtnReset').addEventListener('click', () => handleReset());

    el.querySelectorAll('[data-tour-format]').forEach(btn => {
      btn.addEventListener('click', () => {
        const mode = btn.dataset.mode || 'manual';
        if (btn.dataset.tourFormat === 'full') startFullTour(mode);
        else startBriefTour(mode);
      });
    });
    el.querySelectorAll('[data-start-dir]').forEach(btn => {
      btn.addEventListener('click', () => startDirection(btn.dataset.startDir, btn.dataset.mode || 'manual'));
    });
    el.querySelectorAll('[data-start-sc]').forEach(btn => {
      btn.addEventListener('click', () => startScenario(btn.dataset.startSc, btn.dataset.mode || 'manual'));
    });
  }

  /* -----------------------------------------------------------------------
   * Панель экскурсии и умное позиционирование без перекрытия
   * ----------------------------------------------------------------------- */
  function ensureSpotlightEnhancements() {
    const card = document.getElementById('tourCard');
    if (!card || card.dataset.genesisBound === '1') return;
    card.dataset.genesisBound = '1';

    const body = card.querySelector('.tour-card-body');
    const extras = document.createElement('div');
    extras.id = 'tourGenesisExtras';
    extras.style.cssText = 'margin-top:8px;font-size:12px;display:flex;flex-direction:column;gap:6px;';
    extras.innerHTML = `
      <div class="tour-result-box" id="tourResultBox">
        <div class="tour-result-label">Результат шага</div>
        <div id="tourResultText">Выполняется…</div>
      </div>
      <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;justify-content:space-between;">
        <span id="tourNatureBadge"></span>
        <select class="select" id="tourStepJump" style="width:auto;min-width:170px;max-width:240px;padding:1px 5px;font-size:11.5px;" title="Перейти к шагу"></select>
      </div>
      <div id="tourErrorBox" class="hidden" style="padding:7px 9px;border-radius:4px;background:var(--err-bg);color:var(--err);border:1px solid var(--err-border);font-size:11.5px;"></div>
      <details style="font-size:11px;color:var(--text-secondary);">
        <summary style="cursor:pointer;user-select:none;">Диагностические сведения</summary>
        <div id="tourDiagLine" class="mono" style="margin-top:4px;word-break:break-word;"></div>
      </details>
    `;
    if (body) body.appendChild(extras);

    const foot = card.querySelector('.tour-card-foot');
    if (foot && !document.getElementById('btnTourToWorkspace')) {
      const rightGroup = foot.lastElementChild;
      const toWsBtn = document.createElement('button');
      toWsBtn.className = 'btn btn-xs';
      toWsBtn.id = 'btnTourToWorkspace';
      toWsBtn.textContent = 'В кабинет';
      toWsBtn.title = 'Свернуть экскурсию и свободно поработать в кабинете с возможностью возврата';
      toWsBtn.addEventListener('click', () => suspendToWorkspace());
      rightGroup.insertBefore(toWsBtn, rightGroup.firstChild);

      const resetBtn = document.createElement('button');
      resetBtn.className = 'btn btn-xs btn-ghost';
      resetBtn.id = 'btnTourReset';
      resetBtn.textContent = 'Сброс';
      resetBtn.title = 'Восстановить исходное демонстрационное состояние';
      resetBtn.addEventListener('click', () => handleReset());
      rightGroup.appendChild(resetBtn);
    }

    // Перехват нажатий на кнопки экскурсии в фазе capture
    const bindIntercept = (id, fn) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.addEventListener('click', (e) => {
        if (!S.active) return;
        e.preventDefault();
        e.stopImmediatePropagation();
        fn();
      }, true);
    };

    bindIntercept('btnTourClose', () => exitTour('exited'));
    bindIntercept('btnTourPrev', () => prevStep());
    bindIntercept('btnTourNext', () => nextStep());
    bindIntercept('btnTourRestart', () => restartCurrentTour());
    bindIntercept('btnTourAuto', () => toggleAuto());

    const scenSel = document.getElementById('tourScenarioSelect');
    if (scenSel) {
      scenSel.addEventListener('change', (e) => {
        if (!S.active) return;
        e.stopImmediatePropagation();
        const val = e.target.value;
        if (val === '__HOME__') { openHome(); return; }
        if (val === '__FULL__') { startFullTour('manual'); return; }
        startScenario(val, 'manual');
      }, true);
    }

    const stepSel = document.getElementById('tourStepJump');
    if (stepSel) {
      stepSel.addEventListener('change', (e) => {
        if (!S.active) return;
        goToStep(Number(e.target.value));
      });
    }

    // Баннер возврата из рабочей среды
    const retBtn = document.getElementById('btnTourReturn');
    if (retBtn) retBtn.addEventListener('click', () => resumeFromWorkspace());
    const retDismiss = document.getElementById('btnTourReturnDismiss');
    if (retDismiss) retDismiss.addEventListener('click', () => exitTour('exited'));
  }

  function updateReturnBanner() {
    const banner = document.getElementById('tourReturnBanner');
    const label = document.getElementById('tourReturnLabel');
    if (!banner || !label) return;
    if (S.active && S.suspended && S.scenario) {
      const st = S.scenario.steps[S.stepIdx];
      label.textContent = `Экскурсия приостановлена · ${st ? st.title : S.scenario.title}`;
      banner.classList.remove('hidden');
    } else {
      banner.classList.add('hidden');
    }
  }

  function suspendToWorkspace() {
    if (!S.active) return;
    stopAutoTimer();
    S.paused = true;
    S.suspended = true;
    document.getElementById('tourDimmer')?.classList.add('hidden');
    document.getElementById('tourRing')?.classList.add('hidden');
    document.getElementById('tourCard')?.classList.add('hidden');
    if (S.runId) {
      api(`/api/v1/demo-engine/runs/${encodeURIComponent(S.runId)}/state`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'paused', current_step_order: S.stepIdx + 1 }),
      }).catch(() => {});
    }
    updateReturnBanner();
  }

  async function resumeFromWorkspace() {
    if (!S.active || !S.scenario) return;
    S.suspended = false;
    closeHome();
    updateReturnBanner();
    await goToStep(S.stepIdx, false);
  }

  function stopAutoTimer() {
    if (S.autoTimer) {
      clearTimeout(S.autoTimer);
      S.autoTimer = null;
    }
    const btn = document.getElementById('btnTourAuto');
    if (btn) btn.textContent = 'Автопоказ';
  }

  async function toggleAuto() {
    if (!S.active || !S.scenario) return;
    if (S.autoTimer) {
      stopAutoTimer();
      S.paused = true;
      if (S.runId) {
        await api(`/api/v1/demo-engine/runs/${encodeURIComponent(S.runId)}/state`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ status: 'paused', current_step_order: S.stepIdx + 1 }),
        }).catch(() => {});
      }
      return;
    }
    S.paused = false;
    const btn = document.getElementById('btnTourAuto');
    if (btn) btn.textContent = 'Пауза';
    if (S.runId) {
      await api(`/api/v1/demo-engine/runs/${encodeURIComponent(S.runId)}/state`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'running', current_step_order: S.stepIdx + 1 }),
      }).catch(() => {});
    }
    scheduleNextAuto();
  }

  function scheduleNextAuto() {
    stopAutoTimer();
    if (!S.active || S.paused || S.suspended || !S.scenario) return;
    const btn = document.getElementById('btnTourAuto');
    if (btn) btn.textContent = 'Пауза';
    const step = S.scenario.steps[S.stepIdx];
    const delay = Math.max(2200, Number(step?.duration_ms || 4500));
    S.autoTimer = setTimeout(() => {
      if (!S.active || S.paused || S.suspended) return;
      nextStep(true);
    }, delay);
  }

  async function loadScenarios() {
    const data = await api('/api/v1/demo-engine/scenarios');
    S.scenarios = data.scenarios || [];
    return S.scenarios;
  }

  async function startBriefTour(mode = 'manual') {
    S.queue = ['OVERVIEW'];
    S.queuePos = 0;
    S.tourLabel = 'Краткая экскурсия';
    await startScenarioInternal('OVERVIEW', mode);
  }

  async function startFullTour(mode = 'manual') {
    S.queue = [...FULL_TOUR_SEQUENCE];
    S.queuePos = 0;
    S.tourLabel = 'Подробная экскурсия';
    await startScenarioInternal(S.queue[0], mode);
  }

  async function startDirection(dirId, mode = 'manual') {
    const dir = DIRECTIONS.find(d => d.id === dirId);
    if (!dir) return;
    S.queue = [...dir.scenarioIds];
    S.queuePos = 0;
    S.tourLabel = `${dir.num}. ${dir.title}`;
    await startScenarioInternal(S.queue[0], mode);
  }

  async function startScenario(scenarioId, mode = 'manual') {
    if (!S.scenarios.length) await loadScenarios();
    const sc = S.scenarios.find(x => x.scenario_id === scenarioId);
    S.queue = [scenarioId];
    S.queuePos = 0;
    S.tourLabel = sc ? sc.title : 'Выборочное исследование';
    await startScenarioInternal(scenarioId, mode);
  }

  async function restartCurrentTour() {
    if (S.queue.length > 0) {
      S.queuePos = 0;
      await startScenarioInternal(S.queue[0], 'manual');
    } else if (S.scenario) {
      await startScenarioInternal(S.scenario.scenario_id, 'manual');
    }
  }

  async function startScenarioInternal(scenarioId, mode = 'manual', initialStepIdx = 0) {
    stopAutoTimer();
    ensureSpotlightEnhancements();
    closeHome();
    if (S.hubEl) S.hubEl.classList.add('hidden');
    if (!S.scenarios.length) await loadScenarios();

    const resp = await api('/api/v1/demo-engine/runs/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario_id: scenarioId, mode }),
    });

    S.active = true;
    S.suspended = false;
    S.runId = resp.run.run_id;
    S.scenario = resp.scenario;
    S.stepIdx = initialStepIdx;
    S.paused = mode !== 'auto';
    S.lastError = null;
    S.lastEventId = null;
    S.lastActionResult = null;
    updateReturnBanner();

    const scenSel = document.getElementById('tourScenarioSelect');
    if (scenSel) {
      scenSel.innerHTML = [
        `<option value="OVERVIEW" ${scenarioId === 'OVERVIEW' ? 'selected' : ''}>Краткая экскурсия</option>`,
        `<option value="__FULL__">Подробная экскурсия (7 напр.)</option>`,
        ...S.scenarios.filter(sc => sc.scenario_id !== 'OVERVIEW').map(sc =>
          `<option value="${esc(sc.scenario_id)}" ${sc.scenario_id === scenarioId ? 'selected' : ''}>${esc(sc.title)}</option>`
        ),
        `<option value="__HOME__">← Главный экран</option>`,
      ].join('');
    }

    const stepSel = document.getElementById('tourStepJump');
    if (stepSel) {
      stepSel.innerHTML = S.scenario.steps.map((st, idx) =>
        `<option value="${idx}">${idx + 1}. ${esc(st.title)}</option>`
      ).join('');
    }

    await goToStep(initialStepIdx, mode === 'auto');
  }

  async function nextStep(fromAuto = false) {
    if (!S.active || !S.scenario) return;
    if (S.stepIdx < S.scenario.steps.length - 1) {
      await goToStep(S.stepIdx + 1, fromAuto || !S.paused);
      return;
    }
    if (S.queuePos < S.queue.length - 1) {
      await api(`/api/v1/demo-engine/runs/${encodeURIComponent(S.runId)}/state`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: 'completed', current_step_order: S.scenario.steps.length }),
      }).catch(() => {});
      S.queuePos += 1;
      await startScenarioInternal(S.queue[S.queuePos], fromAuto || !S.paused ? 'auto' : 'manual', 0);
      return;
    }
    await exitTour('completed');
  }

  async function prevStep() {
    if (!S.active || !S.scenario) return;
    if (S.stepIdx > 0) {
      await goToStep(S.stepIdx - 1, false);
      return;
    }
    if (S.queuePos > 0) {
      S.queuePos -= 1;
      const prevId = S.queue[S.queuePos];
      const prevDetail = await api(`/api/v1/demo-engine/scenarios/${encodeURIComponent(prevId)}`).catch(() => null);
      const lastIdx = prevDetail?.steps?.length ? prevDetail.steps.length - 1 : 0;
      await startScenarioInternal(prevId, 'manual', lastIdx);
    }
  }

  async function goToStep(idx, continueAuto = false) {
    if (!S.active || !S.scenario) return;
    stopAutoTimer();
    const steps = S.scenario.steps || [];
    if (!steps.length) return;
    S.stepIdx = Math.max(0, Math.min(steps.length - 1, idx));
    const step = steps[S.stepIdx];

    navigateRealCabinet(step.screen, step.tab);

    // Ожидаем отрисовку нужного раздела и вкладки
    await new Promise(r => setTimeout(r, 170));

    const target = step.target_id ? document.querySelector(step.target_id) : null;
    const targetFound = Boolean(target);

    let execResp = null;
    try {
      execResp = await api(`/api/v1/demo-engine/runs/${encodeURIComponent(S.runId)}/step`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          step_id: step.step_id,
          target_found: targetFound,
          error_detail: targetFound ? null : `Элемент интерфейса не найден: ${step.target_id}`,
        }),
      });
      S.lastEventId = execResp.event_id || null;
      S.lastActionResult = execResp.action_result || null;
      S.lastError = targetFound ? null : (execResp.error_detail || 'Элемент интерфейса не найден');
    } catch (err) {
      S.lastError = err.message;
    }

    renderSpotlight(step, target, execResp);
    if (continueAuto && targetFound && !S.paused && !S.suspended) {
      scheduleNextAuto();
    }
  }

  /* Расчёт площади пересечения двух прямоугольников */
  function overlapArea(a, b) {
    const x = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
    const y = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
    return x * y;
  }

  function placeCardWithoutOverlap(card, targetRect) {
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const cw = Math.min(390, vw - 24);
    const ch = card.offsetHeight || 300;
    const margin = 18;
    const topSafe = 54;

    const candidates = [
      { left: vw - cw - margin, top: vh - ch - margin },       // правый низ
      { left: margin, top: vh - ch - margin },                 // левый низ
      { left: vw - cw - margin, top: topSafe },                // правый верх
      { left: margin, top: topSafe },                          // левый верх
      { left: Math.round((vw - cw) / 2), top: vh - ch - margin },
    ];

    if (!targetRect) {
      return candidates[0];
    }

    let best = candidates[0];
    let bestScore = Infinity;

    for (const pos of candidates) {
      const box = {
        left: pos.left,
        top: pos.top,
        right: pos.left + cw,
        bottom: pos.top + ch,
      };
      const ov = overlapArea(box, targetRect);
      // Лёгкое предпочтение правому нижнему углу, если пересечения нет
      const pref = candidates.indexOf(pos) * 10;
      const score = ov * 100 + pref;
      if (score < bestScore) {
        bestScore = score;
        best = pos;
      }
    }

    return {
      left: Math.max(12, Math.min(vw - cw - 12, best.left)),
      top: Math.max(topSafe, Math.min(vh - ch - 12, best.top)),
    };
  }

  function renderSpotlight(step, target, execResp) {
    const dimmer = document.getElementById('tourDimmer');
    const ring = document.getElementById('tourRing');
    const card = document.getElementById('tourCard');
    if (!dimmer || !ring || !card) return;

    dimmer.classList.remove('hidden');
    card.classList.remove('hidden');

    const total = S.scenario.steps.length;
    const dir = findDirectionForScenario(S.scenario.scenario_id);
    const routeTag = S.queue.length > 1
      ? `${S.tourLabel} · Сценарий ${S.queuePos + 1} из ${S.queue.length}`
      : (dir ? `${dir.num}. ${dir.title}` : S.tourLabel);

    document.getElementById('tourScenarioLabel').textContent = routeTag;
    document.getElementById('tourStepMeta').textContent = `Шаг ${S.stepIdx + 1} из ${total}`;
    document.getElementById('tourStepTitle').textContent = step.title;
    document.getElementById('tourStepText').textContent = step.explanation;
    document.getElementById('tourProgressBar').style.width = `${((S.stepIdx + 1) / total) * 100}%`;

    const isVeryFirst = S.stepIdx === 0 && S.queuePos === 0;
    const isVeryLast = S.stepIdx === total - 1 && S.queuePos >= S.queue.length - 1;
    document.getElementById('btnTourPrev').disabled = isVeryFirst;
    document.getElementById('btnTourNext').textContent = isVeryLast ? 'Завершить' : 'Далее →';

    const stepSel = document.getElementById('tourStepJump');
    if (stepSel) stepSel.value = String(S.stepIdx);

    const natureBadge = document.getElementById('tourNatureBadge');
    if (natureBadge) {
      natureBadge.innerHTML = step.is_mock
        ? badge('Имитационный сценарий', 'warn')
        : badge('Действующая функция', 'ok');
    }

    const resText = document.getElementById('tourResultText');
    if (resText) resText.textContent = formatActionResult(step, execResp);

    const diag = document.getElementById('tourDiagLine');
    if (diag) {
      diag.textContent = `Шаг: ${step.step_id} · Элемент: ${step.target_id} · Сценарий: ${S.scenario.scenario_id}`;
    }

    const errBox = document.getElementById('tourErrorBox');
    if (errBox) {
      if (S.lastError) {
        errBox.textContent = `Внимание: ${S.lastError}`;
        errBox.classList.remove('hidden');
      } else {
        errBox.textContent = '';
        errBox.classList.add('hidden');
      }
    }

    if (target) {
      const r = target.getBoundingClientRect();
      ring.classList.remove('hidden');
      ring.style.left = Math.max(4, r.left - 3) + 'px';
      ring.style.top = Math.max(4, r.top - 3) + 'px';
      ring.style.width = Math.min(window.innerWidth - 8, r.width + 6) + 'px';
      ring.style.height = Math.min(window.innerHeight - 8, r.height + 6) + 'px';

      const pos = placeCardWithoutOverlap(card, r);
      card.style.left = pos.left + 'px';
      card.style.top = pos.top + 'px';
    } else {
      ring.classList.add('hidden');
      const pos = placeCardWithoutOverlap(card, null);
      card.style.left = pos.left + 'px';
      card.style.top = pos.top + 'px';
    }
  }

  async function exitTour(status = 'exited') {
    stopAutoTimer();
    const runId = S.runId;
    S.active = false;
    S.suspended = false;
    S.paused = false;
    S.queue = [];
    S.queuePos = 0;
    updateReturnBanner();
    if (runId) {
      await api(`/api/v1/demo-engine/runs/${encodeURIComponent(runId)}/state`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status, current_step_order: S.stepIdx + 1 }),
      }).catch(() => {});
    }
    document.getElementById('tourDimmer')?.classList.add('hidden');
    document.getElementById('tourRing')?.classList.add('hidden');
    document.getElementById('tourCard')?.classList.add('hidden');
  }

  async function handleReset() {
    try {
      await api('/api/v1/demo-engine/reset', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({}),
      });
      await loadScenarios();
      if (S.homeEl && !S.homeEl.classList.contains('hidden')) renderHome();
      if (S.hubEl && !S.hubEl.classList.contains('hidden')) renderHub();
      showToastLocal('Исходное демонстрационное состояние восстановлено.');
    } catch (err) {
      showToastLocal(`Не удалось восстановить состояние: ${err.message}`);
    }
  }

  function showToastLocal(msg) {
    const wrap = document.getElementById('toastWrap');
    if (!wrap) return;
    const t = document.createElement('div');
    t.className = 'toast';
    t.textContent = msg;
    wrap.appendChild(t);
    setTimeout(() => t.remove(), 3400);
  }

  /* -----------------------------------------------------------------------
   * Диагностический центр прогонов (доступен из Настроек)
   * ----------------------------------------------------------------------- */
  function openHub(tab) {
    if (typeof tab === 'string') S.activeTab = tab;
    if (!S.hubEl) {
      S.hubEl = document.createElement('div');
      S.hubEl.id = 'stage07Modal';
      S.hubEl.className = 'modal-backdrop';
      S.hubEl.innerHTML = `
        <div class="modal-box" style="width:min(1160px,96vw);max-height:90vh;display:flex;flex-direction:column;">
          <div class="modal-head">
            <span>Диагностика демонстрационных сценариев</span>
            <div style="display:flex;gap:6px;align-items:center;">
              <button class="btn btn-xs" id="btnS07Reset">Восстановить исходное состояние</button>
              <button class="btn btn-xs btn-ghost" id="btnCloseS07">×</button>
            </div>
          </div>
          <div class="subtabs" id="s07Tabs" style="padding:0 12px;border-bottom:1px solid var(--border);flex-wrap:wrap;"></div>
          <div class="modal-body" id="s07Body" style="overflow:auto;flex:1;padding:14px;"></div>
        </div>
      `;
      document.body.appendChild(S.hubEl);
      S.hubEl.querySelector('#btnCloseS07').addEventListener('click', () => S.hubEl.classList.add('hidden'));
      S.hubEl.querySelector('#btnS07Reset').addEventListener('click', () => handleReset());
      S.hubEl.addEventListener('click', (e) => { if (e.target === S.hubEl) S.hubEl.classList.add('hidden'); });
    }
    S.hubEl.classList.remove('hidden');
    renderHub();
  }

  const TABS = [
    ['scenarios', 'Все сценарии'],
    ['runs', 'Журнал прогонов'],
    ['archmap', 'Реестр связей системы'],
  ];

  async function renderHub() {
    const tabsEl = S.hubEl.querySelector('#s07Tabs');
    tabsEl.innerHTML = TABS.map(([id, label]) =>
      `<button class="subtab ${S.activeTab === id ? 'active' : ''}" data-s07-tab="${id}">${esc(label)}</button>`
    ).join('');
    tabsEl.querySelectorAll('[data-s07-tab]').forEach(b =>
      b.addEventListener('click', () => { S.activeTab = b.dataset.s07Tab; renderHub(); })
    );

    const body = S.hubEl.querySelector('#s07Body');
    body.innerHTML = '<div class="muted">Загрузка…</div>';

    try {
      if (S.activeTab === 'scenarios') {
        await loadScenarios();
        body.innerHTML = `
          <div style="margin-bottom:10px;font-size:12.5px;color:var(--text-secondary);">
            Всего сценариев: <strong>${S.scenarios.length}</strong>. Каждый связан с одним из семи направлений на главном экране.
          </div>
          <table class="tbl">
            <thead><tr><th>Сценарий</th><th>Шагов</th><th>Тип</th><th>Действия</th></tr></thead>
            <tbody>
              ${S.scenarios.map(sc => `
                <tr>
                  <td><strong>${esc(sc.title)}</strong><div class="muted" style="font-size:11.5px;">${esc(sc.description)}</div></td>
                  <td class="mono">${sc.step_count}</td>
                  <td>${sc.is_mock ? badge('Имитация', 'warn') : badge('Действующий', 'ok')}</td>
                  <td style="white-space:nowrap;">
                    <button class="btn btn-xs btn-accent" data-start-sc="${esc(sc.scenario_id)}" data-mode="manual">Запустить</button>
                    <button class="btn btn-xs" data-start-sc="${esc(sc.scenario_id)}" data-mode="auto">Авто</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        `;
        body.querySelectorAll('[data-start-sc]').forEach(btn => {
          btn.addEventListener('click', () => startScenario(btn.dataset.startSc, btn.dataset.mode));
        });
      } else if (S.activeTab === 'runs') {
        const data = await api('/api/v1/demo-engine/runs?limit=20');
        const runs = data.runs || [];
        body.innerHTML = runs.length ? runs.map(r => `
          <div class="panel">
            <div class="panel-head">
              <div><strong class="mono">${esc(r.run_id)}</strong> · ${esc(r.scenario_id)} · ${r.mode === 'auto' ? 'Автоматический' : 'Ручной'}</div>
              <div>${badge(r.status === 'completed' ? 'Завершён' : (r.status === 'error' ? 'Ошибка' : (r.status === 'paused' ? 'Пауза' : 'Активен')), r.status === 'completed' ? 'ok' : (r.status === 'error' ? 'err' : 'warn'))}</div>
            </div>
            <div class="panel-body tight">
              <table class="tbl">
                <thead><tr><th>#</th><th>Шаг</th><th>Статус</th><th>Событие</th></tr></thead>
                <tbody>
                  ${(r.steps_log || []).map(l => `
                    <tr>
                      <td>${l.step_order}</td>
                      <td class="mono">${esc(l.step_id)}</td>
                      <td>${badge(l.status === 'ok' ? 'Выполнен' : 'Ошибка цели', l.status === 'ok' ? 'ok' : 'err')}</td>
                      <td class="mono">${esc(l.emitted_event_type || '—')}</td>
                    </tr>
                  `).join('') || '<tr><td colspan="4" class="muted">Нет выполненных шагов</td></tr>'}
                </tbody>
              </table>
            </div>
          </div>
        `).join('') : '<div class="muted">Прогонов пока нет.</div>';
      } else {
        if (!S.archMap) S.archMap = await api('/api/v1/demo-engine/architecture-map');
        const map = S.archMap;
        const edges = (map.edges || []).filter(e => {
          if (!S.edgeFilter) return true;
          const q = S.edgeFilter.toLowerCase();
          return (e.direction + ' ' + e.contract + ' ' + e.event + ' ' + e.limitation).toLowerCase().includes(q);
        });
        body.innerHTML = `
          <div style="margin-bottom:10px;font-size:12px;color:var(--text-secondary);">
            Модулей в системе: <strong>${map.total_nodes}</strong> · Связей: <strong>${map.total_edges}</strong>
          </div>
          <div style="margin-bottom:8px;">
            <input class="input" id="s07EdgeFilter" value="${esc(S.edgeFilter)}" placeholder="Фильтр связей…" style="max-width:260px;" />
          </div>
          <div style="max-height:360px;overflow:auto;border:1px solid var(--border);border-radius:4px;">
            <table class="tbl">
              <thead><tr><th>Направление</th><th>Контракт</th><th>Событие</th><th>Ограничение</th></tr></thead>
              <tbody>
                ${edges.slice(0, 100).map(e => `
                  <tr>
                    <td class="mono">${esc(e.direction)}</td>
                    <td>${esc(e.contract)}</td>
                    <td class="mono">${esc(e.event)}</td>
                    <td>${esc(e.limitation)}</td>
                  </tr>
                `).join('')}
              </tbody>
            </table>
          </div>
        `;
        const fIn = body.querySelector('#s07EdgeFilter');
        if (fIn) {
          fIn.addEventListener('input', (e) => { S.edgeFilter = e.target.value; renderHub(); });
        }
      }
    } catch (err) {
      body.innerHTML = `<div style="color:var(--err);">Ошибка загрузки: ${esc(err.message)}</div>`;
    }
  }

  /* -----------------------------------------------------------------------
   * Привязка кнопок верхней панели
   * ----------------------------------------------------------------------- */
  function bindGlobalButtons() {
    const homeBtn = document.getElementById('btnDemoHome');
    if (homeBtn) homeBtn.addEventListener('click', () => openHome());

    const brandBtn = document.getElementById('btnBrandHome');
    if (brandBtn) {
      brandBtn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        openHome();
      }, true);
    }

    const tourBtn = document.getElementById('btnStartTour');
    if (tourBtn) {
      tourBtn.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopImmediatePropagation();
        if (S.active && S.suspended) resumeFromWorkspace();
        else startBriefTour('manual');
      }, true);
    }
  }

  /* Публичный интерфейс демонстрационного двигателя */
  window.GenesisDemoEngine = {
    directions: DIRECTIONS,
    openHome,
    closeHome,
    openHub,
    startBriefTour,
    startFullTour,
    startDirection,
    startScenario,
    goToStep,
    nextStep,
    prevStep,
    suspendToWorkspace,
    resumeFromWorkspace,
    exitTour,
    reset: handleReset,
    getState: () => ({
      active: S.active,
      suspended: S.suspended,
      runId: S.runId,
      scenarioId: S.scenario?.scenario_id || null,
      stepIdx: S.stepIdx,
      queue: [...S.queue],
      queuePos: S.queuePos,
      lastError: S.lastError,
      paused: S.paused,
    }),
  };

  function init() {
    ensureSpotlightEnhancements();
    bindGlobalButtons();
    window.addEventListener('resize', () => {
      if (!S.active || S.suspended || !S.scenario) return;
      const step = S.scenario.steps[S.stepIdx];
      const target = step?.target_id ? document.querySelector(step.target_id) : null;
      const card = document.getElementById('tourCard');
      if (card) {
        const pos = placeCardWithoutOverlap(card, target ? target.getBoundingClientRect() : null);
        card.style.left = pos.left + 'px';
        card.style.top = pos.top + 'px';
      }
    });
    // По умолчанию открываем главный экран демонстрации «Генезис юриста»
    openHome();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
