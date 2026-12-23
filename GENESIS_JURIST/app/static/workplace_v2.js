/* Генезис юриста — Рабочие модули кабинета */
(function () {
  'use strict';

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const DRAFT_KEY = 'gigalegal_stage02_draft';

  let activeTab = 'parser';
  let overlayEl = null;

  async function api(url, opts) {
    const res = await fetch(url, opts);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  function ensureButton() {
    const bar = document.querySelector('.topbar-right');
    if (!bar || document.getElementById('btnStage02Hub')) return;
    const btn = document.createElement('button');
    btn.id = 'btnStage02Hub';
    btn.className = 'btn btn-sm btn-accent-outline';
    btn.textContent = 'Кабинет v2';
    btn.title = 'Живые модули этапа 02 (W01–W15, W24–W26)';
    btn.addEventListener('click', openHub);
    bar.insertBefore(btn, bar.firstChild);
  }

  function openHub(tab) {
    if (typeof tab === 'string') activeTab = tab;
    if (!overlayEl) {
      overlayEl = document.createElement('div');
      overlayEl.id = 'stage02Modal';
      overlayEl.className = 'modal-backdrop';
      overlayEl.innerHTML = `
        <div class="modal-box" style="width:min(1080px,96vw);max-height:90vh;display:flex;flex-direction:column;">
          <div class="modal-head">
            <span>Рабочий кабинет — Живые модули Stage 02 (W01–W15, W24–W26) · <span class="sim-pill warn">Синтетический корпус</span></span>
            <button class="btn btn-xs btn-ghost" id="btnCloseS02">×</button>
          </div>
          <div class="subtabs" id="s02Tabs" style="padding:0 12px;border-bottom:1px solid var(--border);flex-wrap:wrap;"></div>
          <div class="modal-body" id="s02Body" style="overflow:auto;flex:1;padding:14px;"></div>
        </div>
      `;
      document.body.appendChild(overlayEl);
      overlayEl.querySelector('#btnCloseS02').addEventListener('click', () => overlayEl.classList.add('hidden'));
      overlayEl.addEventListener('click', (e) => { if (e.target === overlayEl) overlayEl.classList.add('hidden'); });
    }
    overlayEl.classList.remove('hidden');
    renderHub();
  }

  const TABS = [
    ['parser', 'Парсер (W02)'],
    ['legal', 'База и Diff (W03/W25/W26)'],
    ['research', 'Исследователь (W04)'],
    ['news', 'Новости и Фактчек (W06/W07)'],
    ['monitor', 'Мониторинг (W08)'],
    ['tools', 'Кальк., Буфер, Справ. (W09/W11/W24)'],
    ['graphs', 'Графы (W10)'],
    ['docs', 'Документы и Находки (W12–W15)'],
  ];

  async function renderHub() {
    const tabsEl = document.getElementById('s02Tabs');
    const bodyEl = document.getElementById('s02Body');
    tabsEl.innerHTML = TABS.map(([id, label]) =>
      `<button class="subtab ${activeTab === id ? 'active' : ''}" data-s02-tab="${id}">${esc(label)}</button>`
    ).join('');
    tabsEl.querySelectorAll('[data-s02-tab]').forEach(b => b.addEventListener('click', () => {
      activeTab = b.dataset.s02Tab;
      renderHub();
    }));

    bodyEl.innerHTML = '<div class="muted">Загрузка данных из SQLite...</div>';
    try {
      if (activeTab === 'parser') await renderParser(bodyEl);
      else if (activeTab === 'legal') await renderLegal(bodyEl);
      else if (activeTab === 'research') await renderResearch(bodyEl);
      else if (activeTab === 'news') await renderNews(bodyEl);
      else if (activeTab === 'monitor') await renderMonitor(bodyEl);
      else if (activeTab === 'tools') await renderTools(bodyEl);
      else if (activeTab === 'graphs') await renderGraphs(bodyEl);
      else if (activeTab === 'docs') await renderDocs(bodyEl);
    } catch (err) {
      bodyEl.innerHTML = `<div class="sim-pill err">Ошибка загрузки: ${esc(err.message)}</div>`;
    }
  }

  async function renderParser(el) {
    const savedDraft = localStorage.getItem(DRAFT_KEY) || 'Управляющая организация отказалась заключить договор управления МКД без решения ОСС.';
    const data = await api('/api/v1/workplace/parser');
    el.innerHTML = `
      <div style="margin-bottom:10px;">
        <label style="font-size:12px;font-weight:500;">Текст ситуации (черновик сохраняется локально автоматически):</label>
        <textarea id="s02ParseInput" class="input" style="width:100%;min-height:70px;margin-top:4px;">${esc(savedDraft)}</textarea>
        <div style="margin-top:6px;display:flex;gap:8px;align-items:center;">
          <button class="btn btn-sm btn-accent" id="s02RunParse">Разобрать (10 уровней)</button>
          <span class="sim-pill warn">mode=partial · пишет case.parsed</span>
        </div>
      </div>
      <div id="s02ParseResult"></div>
      <h4 style="margin:12px 0 6px;">История разборов (${data.items.length})</h4>
      <table class="tbl"><thead><tr><th>ID</th><th>Кейс</th><th>Пробелы</th><th>Дата</th></tr></thead>
      <tbody>${data.items.slice(0, 6).map(i => `<tr><td class="mono">${esc(i.parse_id)}</td><td class="mono">${esc(i.case_id || '—')}</td><td>${esc((i.gaps || []).join('; '))}</td><td class="mono">${esc(i.created_at)}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">Пока пусто</td></tr>'}</tbody></table>
    `;
    const inp = el.querySelector('#s02ParseInput');
    inp.addEventListener('input', () => localStorage.setItem(DRAFT_KEY, inp.value));
    el.querySelector('#s02RunParse').addEventListener('click', async () => {
      const res = await api('/api/v1/workplace/parser', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ case_id: 'DEMO-101', input_text: inp.value })
      });
      el.querySelector('#s02ParseResult').innerHTML = `
        <div class="panel" style="margin-top:8px;"><div class="panel-head"><span class="panel-title">${esc(res.parse_id)} (10 уровней)</span></div>
        <div class="panel-body tight"><table class="tbl"><tbody>
          ${res.levels.map(l => `<tr><td class="mono">${l.n}</td><td><strong>${esc(l.title)}</strong></td><td>${esc(l.value)}</td></tr>`).join('')}
        </tbody></table></div></div>
      `;
    });
  }

  async function renderLegal(el) {
    const data = await api('/api/v1/legal/documents');
    el.innerHTML = `
      <div style="display:flex;gap:6px;margin-bottom:10px;align-items:center;flex-wrap:wrap;">
        <input id="s02LegalQ" class="input" placeholder="Поиск по синтетическому корпусу..." style="flex:1;min-width:180px;" />
        <select id="s02LegalCat" class="select" style="width:160px;">
          <option value="all">Все категории</option><option value="norm">Нормы</option>
          <option value="practice">Практика</option><option value="clarification">Разъяснения</option><option value="author">Авторский корпус</option>
        </select>
        <button class="btn btn-sm" id="s02LegalSearch">Найти</button>
      </div>
      <table class="tbl"><thead><tr><th>ID</th><th>Ссылка</th><th>Название</th><th>Редакция</th><th>Действия</th></tr></thead>
      <tbody id="s02LegalRows">${data.documents.map(d => `<tr><td class="mono">${esc(d.doc_id)}</td><td class="mono">${esc(d.ref_code)}</td><td>${esc(d.title)}</td><td class="mono">${esc(d.edition_date)}</td><td><button class="btn btn-xs" data-diff-doc="${esc(d.doc_id)}">Diff редакций</button></td></tr>`).join('')}</tbody></table>
      <pre id="s02DiffOut" style="margin-top:10px;padding:10px;background:var(--bg);border:1px solid var(--border);border-radius:4px;display:none;"></pre>
    `;
    el.querySelector('#s02LegalSearch').addEventListener('click', async () => {
      const q = el.querySelector('#s02LegalQ').value.trim();
      const cat = el.querySelector('#s02LegalCat').value;
      const r = await api(`/api/v1/legal/documents?category=${encodeURIComponent(cat)}&q=${encodeURIComponent(q)}`);
      el.querySelector('#s02LegalRows').innerHTML = r.documents.map(d => `<tr><td class="mono">${esc(d.doc_id)}</td><td class="mono">${esc(d.ref_code)}</td><td>${esc(d.title)}</td><td class="mono">${esc(d.edition_date)}</td><td><button class="btn btn-xs" data-diff-doc="${esc(d.doc_id)}">Diff редакций</button></td></tr>`).join('');
      bindDiffs(el);
    });
    bindDiffs(el);
  }

  function bindDiffs(el) {
    el.querySelectorAll('[data-diff-doc]').forEach(b => b.addEventListener('click', async () => {
      const d = await api(`/api/v1/legal/diff/${encodeURIComponent(b.dataset.diffDoc)}`);
      const pre = el.querySelector('#s02DiffOut');
      pre.style.display = 'block';
      pre.textContent = `[${d.doc_id} · ${d.ref_code} · synthetic=${d.synthetic_flag}]\n${d.diff_text}`;
    }));
  }

  async function renderResearch(el) {
    const data = await api('/api/v1/legal/research');
    el.innerHTML = `
      <div style="display:flex;gap:6px;margin-bottom:10px;">
        <input id="s02ResProb" class="input" placeholder="Проблема для исследования..." style="flex:1;" />
        <button class="btn btn-sm btn-accent" id="s02AddRes">Создать задачу</button>
      </div>
      <table class="tbl"><thead><tr><th>ID</th><th>Источник</th><th>Проблема</th><th>Статус</th></tr></thead>
      <tbody>${data.tasks.map(t => `<tr><td class="mono">${esc(t.task_id)}</td><td class="mono">${esc(t.source_type)}</td><td>${esc(t.problem)}</td><td><span class="sim-pill ok">${esc(t.status)}</span></td></tr>`).join('') || '<tr><td colspan="4" class="muted">Задач пока нет</td></tr>'}</tbody></table>
    `;
    el.querySelector('#s02AddRes').addEventListener('click', async () => {
      const p = el.querySelector('#s02ResProb').value.trim();
      if (!p) return;
      await api('/api/v1/legal/research', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ problem: p, case_id: 'DEMO-101' }) });
      renderResearch(el);
    });
  }

  async function renderNews(el) {
    const [news, fcs] = await Promise.all([api('/api/v1/information/news'), api('/api/v1/information/factcheck')]);
    el.innerHTML = `
      <div style="margin-bottom:8px;"><span class="sim-pill warn">Фактчекер: mode=mock · дедупликация новостей по content_hash</span></div>
      <table class="tbl"><thead><tr><th>ID</th><th>Кластер</th><th>Заголовок</th><th>Статус</th><th></th></tr></thead>
      <tbody>${news.articles.map(a => `<tr><td class="mono">${esc(a.article_id)}</td><td class="mono">${esc(a.cluster_key)}</td><td>${esc(a.title)}</td><td class="mono">${esc(a.status)}</td><td><button class="btn btn-xs" data-fc-id="${esc(a.article_id)}" data-fc-title="${esc(a.claim_to_check || a.title)}">Фактчек</button></td></tr>`).join('')}</tbody></table>
      <h4 style="margin:12px 0 6px;">Отчёты фактчекинга (${fcs.reports.length})</h4>
      <table class="tbl"><thead><tr><th>ID</th><th>Вердикт</th><th>Режим</th><th>Заключение</th></tr></thead>
      <tbody>${fcs.reports.slice(0, 5).map(r => `<tr><td class="mono">${esc(r.factcheck_id)}</td><td class="mono">${esc(r.verdict)}</td><td><span class="sim-pill warn">${esc(r.mode)}</span></td><td style="font-size:12px;">${esc(r.conclusion)}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">Нет отчётов</td></tr>'}</tbody></table>
    `;
    el.querySelectorAll('[data-fc-id]').forEach(b => b.addEventListener('click', async () => {
      await api('/api/v1/information/factcheck', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ article_id: b.dataset.fcId, material_title: b.dataset.fcTitle, claims: [b.dataset.fcTitle] })
      });
      renderNews(el);
    }));
  }

  async function renderMonitor(el) {
    const data = await api('/api/v1/monitor/changes');
    el.innerHTML = `
      <div style="display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap;">
        <input id="s02LawTitle" class="input" value="Проект поправок к ПП РФ № 92 (демо)" style="flex:1;min-width:220px;" />
        <input id="s02LawDate" class="input mono" value="2027-01-01" style="width:120px;" />
        <button class="btn btn-sm btn-accent" id="s02AddLaw">Зарегистрировать изменение → Задача</button>
      </div>
      <table class="tbl"><thead><tr><th>ID</th><th>Изменение</th><th>Дата</th><th>Исслед. задача</th></tr></thead>
      <tbody>${data.changes.map(c => `<tr><td class="mono">${esc(c.change_id)}</td><td>${esc(c.title)}</td><td class="mono">${esc(c.effective_date)}</td><td class="mono">${esc(c.research_task_id || '—')}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">Изменений пока нет</td></tr>'}</tbody></table>
    `;
    el.querySelector('#s02AddLaw').addEventListener('click', async () => {
      await api('/api/v1/monitor/changes', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: el.querySelector('#s02LawTitle').value,
          effective_date: el.querySelector('#s02LawDate').value,
          linked_case_ids: ['DEMO-102'], linked_position_ids: ['POS-001'], linked_skill_ids: ['expert-civil-zhkh']
        })
      });
      renderMonitor(el);
    });
  }

  async function renderTools(el) {
    const [dirs, hist] = await Promise.all([api('/api/v1/tools/directories'), api('/api/v1/tools/calculate/history')]);
    el.innerHTML = `
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
        <div class="panel"><div class="panel-head"><span class="panel-title">Буфер очистки (W11)</span></div>
          <div class="panel-body">
            <textarea id="s02BufIn" class="input" style="width:100%;min-height:60px;">Договор   управления\nпере-\nнос  ст. 162 ЖК РФ</textarea>
            <button class="btn btn-sm btn-accent" id="s02BufRun" style="margin-top:6px;">Нормализовать + diff</button>
            <pre id="s02BufOut" style="margin-top:8px;font-size:11.5px;background:var(--bg);padding:6px;border:1px solid var(--border);"></pre>
          </div>
        </div>
        <div class="panel"><div class="panel-head"><span class="panel-title">Калькулятор сроков / ОСС / СОИ (W09)</span></div>
          <div class="panel-body">
            <select id="s02CalcType" class="select">
              <option value="deadline_calendar">Календарный срок (real)</option>
              <option value="deadline_working">Рабочие дни (partial)</option>
              <option value="deadline_procedural">Процессуальный срок (mock)</option>
              <option value="oss_quorum">Кворум ОСС (real)</option>
              <option value="zhkh_soi">КР на СОИ (mock)</option>
            </select>
            <button class="btn btn-sm btn-accent" id="s02CalcRun" style="margin-top:6px;">Рассчитать демо-пример</button>
            <pre id="s02CalcOut" style="margin-top:8px;font-size:11.5px;background:var(--bg);padding:6px;border:1px solid var(--border);"></pre>
          </div>
        </div>
      </div>
      <h4 style="margin:12px 0 6px;">Справочники (W24)</h4>
      <table class="tbl"><thead><tr><th>Тип</th><th>Код</th><th>Значение</th><th>С даты</th></tr></thead>
      <tbody>${dirs.entries.map(e => `<tr><td class="mono">${esc(e.directory_type)}</td><td class="mono">${esc(e.code)}</td><td>${esc(e.value)}</td><td class="mono">${esc(e.effective_from)}</td></tr>`).join('')}</tbody></table>
      <div class="muted" style="margin-top:8px;font-size:11.5px;">Сохранено расчётов в истории: ${hist.runs.length}</div>
    `;
    el.querySelector('#s02BufRun').addEventListener('click', async () => {
      const r = await api('/api/v1/tools/buffer', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ original_text: el.querySelector('#s02BufIn').value, profile_name: 'legal_requisites' }) });
      el.querySelector('#s02BufOut').textContent = `Очищено:\n${r.cleaned_text}\n\nDiff:\n${r.diff_text}`;
    });
    el.querySelector('#s02CalcRun').addEventListener('click', async () => {
      const ct = el.querySelector('#s02CalcType').value;
      const r = await api('/api/v1/tools/calculate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ calc_type: ct, case_id: 'DEMO-101', params: {} }) });
      el.querySelector('#s02CalcOut').textContent = `[mode=${r.mode} · v${r.algorithm_version}]\n${r.explanation}\n${JSON.stringify(r.result, null, 2)}`;
    });
  }

  async function renderGraphs(el) {
    const data = await api('/api/v1/graphs');
    el.innerHTML = `
      <div style="display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap;">
        <select id="s02GraphType" class="select" style="width:200px;">
          <option value="all">Все 5 графов</option>
          ${data.available_types.map(t => `<option value="${t}">${t}</option>`).join('')}
        </select>
        <input id="s02GraphQ" class="input" placeholder="Фильтр по узлу или источнику..." style="flex:1;" />
        <button class="btn btn-sm" id="s02GraphGo">Применить</button>
      </div>
      <table class="tbl"><thead><tr><th>Граф</th><th>От</th><th>Связь</th><th>К</th><th>Время</th><th>Источник</th></tr></thead>
      <tbody id="s02GraphRows">${data.edges.map(e => `<tr><td class="mono">${esc(e.graph_type)}</td><td class="mono">${esc(e.from_node)}</td><td>${esc(e.relation_label)}</td><td class="mono">${esc(e.to_node)}</td><td class="mono">${esc(e.time_tag || '—')}</td><td class="mono">${esc(e.source_ref || '—')}</td></tr>`).join('')}</tbody></table>
    `;
    el.querySelector('#s02GraphGo').addEventListener('click', async () => {
      const gt = el.querySelector('#s02GraphType').value;
      const q = el.querySelector('#s02GraphQ').value.trim();
      const r = await api(`/api/v1/graphs?graph_type=${encodeURIComponent(gt)}&q=${encodeURIComponent(q)}`);
      el.querySelector('#s02GraphRows').innerHTML = r.edges.map(e => `<tr><td class="mono">${esc(e.graph_type)}</td><td class="mono">${esc(e.from_node)}</td><td>${esc(e.relation_label)}</td><td class="mono">${esc(e.to_node)}</td><td class="mono">${esc(e.time_tag || '—')}</td><td class="mono">${esc(e.source_ref || '—')}</td></tr>`).join('') || '<tr><td colspan="6" class="muted">Нет связей</td></tr>';
    });
  }

  async function renderDocs(el) {
    const [docs, fnds] = await Promise.all([api('/api/v1/authoring/documents'), api('/api/v1/authoring/findings')]);
    el.innerHTML = `
      <h4>Документы и библиотека (W12–W14)</h4>
      <table class="tbl"><thead><tr><th>ID</th><th>Тип</th><th>Название</th><th>Версия</th><th>Автор</th><th>Доступ Собирателя</th></tr></thead>
      <tbody>${docs.documents.map(d => `<tr><td class="mono">${esc(d.doc_id)}</td><td class="mono">${esc(d.doc_kind)}</td><td>${esc(d.title)}</td><td class="mono">v${d.version_no}</td><td>${esc(d.author)}</td><td>${d.collector_allowed ? '<span class="sim-pill ok">RO разрешён</span>' : '<span class="sim-pill warn">Закрыто</span>'}</td></tr>`).join('')}</tbody></table>
      <h4 style="margin:14px 0 6px;">Находки (W15)</h4>
      <table class="tbl"><thead><tr><th>ID</th><th>Название</th><th>Происхождение</th><th>Дата</th></tr></thead>
      <tbody>${fnds.findings.map(f => `<tr><td class="mono">${esc(f.finding_id)}</td><td>${esc(f.title)}</td><td class="mono">${esc(f.provenance)}</td><td class="mono">${esc(f.created_at)}</td></tr>`).join('')}</tbody></table>
    `;
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ensureButton);
  } else {
    ensureButton();
  }
})();
